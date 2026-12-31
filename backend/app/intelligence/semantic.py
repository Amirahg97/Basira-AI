"""Small offline bilingual latent-semantic embeddings for curated retail guidance."""
import hashlib
import json
from functools import lru_cache

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion

from backend.app.intelligence.knowledge import DOCUMENTS, normalize, retrieve

DIMENSION = 8
VERSION = "retail-lsa-v1"
# Original domain training phrases. They are separate from the evaluation queries.
# Each anchor includes Arabic and English terms, providing cross-language alignment.
ALIASES = {
    "sales-definition": ("إجمالي الفواتير الإيرادات المحققة الدخل الصافي حساب الدخل",
                         "gross turnover net receipts recorded invoice value accounting"),
    "sales-action": ("رفع الإيرادات جذب المشترين تحسين التحويل زيادة سلة المشتريات تنمية النشاط",
                     "grow turnover improve conversion basket size commercial performance"),
    "orders-delay": ("تأخر وصول الشحنة انتظار طويل طرود لم تصل تعطل التسليم",
                     "late parcels delivery backlog dispatch overdue fulfillment"),
    "returns-action": ("إرجاع السلعة إعادة السلعة للبائع استبدال البضاعة أسباب إعادة الشراء التعويض",
                       "send items back product refund exchange after purchase dissatisfied buyer"),
    "inventory-action": ("بضاعة مستودع رفوف فارغة صنف خلص تخلص السلع قرب الانتهاء شراء دفعة جديدة",
                          "warehouse shelves empty goods running out reorder buffer supplier replenishment"),
    "forecast-limits": ("تقدير احتياج الفترة المقبلة استشراف الطلب القادم تخطيط مستقبلي سلاسل زمنية",
                         "estimate upcoming volume anticipated future quantities time-series modeling"),
    "anomaly-limits": ("قفزات مفاجئة قيم غريبة تغير مفاجئ نمط غير معتاد ارتفاع استثنائي",
                       "unexpected spike unusual pattern abnormal jump suspicious deviation"),
    "privacy-guidance": ("سرية معلومات شخصية بيانات حساسة كشف الهوية هويات الأشخاص رقم الهاتف",
                          "confidential personally identifiable information personal details identity protection"),
}
# Fingerprint prevents mixing different corpus/model revisions in the vector store.
MODEL_ID = VERSION + "-" + hashlib.sha256(
    json.dumps([DOCUMENTS, ALIASES, DIMENSION, VERSION], ensure_ascii=False,
               sort_keys=True).encode()
).hexdigest()[:16]


def passages():
    return [{
        "topic": topic, "id": doc_id, "title": title, "text": excerpt,
        "source": "Basira retail knowledge base · v1",
        "source_uri": "backend/app/intelligence/knowledge.py",
        "sha256": hashlib.sha256(json.dumps((topic, doc_id, title, excerpt, keywords),
                                            ensure_ascii=False).encode()).hexdigest(),
        "profile": normalize(" ".join((title, excerpt, keywords, *ALIASES[doc_id]))),
    } for topic, doc_id, title, excerpt, keywords in DOCUMENTS]


@lru_cache(maxsize=1)
def index():
    docs = passages()
    corpus = []
    for doc in docs:
        ar, en = ALIASES[doc["id"]]
        # Separate bilingual anchor observations retain cross-language conceptual
        # relationships in the latent space; no user queries enter training.
        corpus.extend([doc["profile"], normalize(doc["title"] + " " + ar + " " + en),
                       normalize(doc["text"] + " " + ar + " " + en)])
    vectorizer = FeatureUnion([
        ("words", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), token_pattern=r"(?u)\b\w\w+\b",
                                 sublinear_tf=True)),
        ("chars", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
    ], transformer_weights={"words": 1.0, "chars": .55})
    matrix = vectorizer.fit_transform(corpus)
    model = TruncatedSVD(n_components=DIMENSION, random_state=42)
    model.fit(matrix)
    vectors = model.transform(vectorizer.transform([doc["profile"] for doc in docs]))
    vectors /= np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-12)
    vectors = vectors.astype(np.float32)
    vectors.setflags(write=False)
    return vectorizer, model, vectors


def embed_query(question):
    vectorizer, model, _ = index()
    features = vectorizer.transform([normalize(question)])
    latent = model.transform(features)[0]
    strength = float(np.linalg.norm(latent))
    divisor = float(np.sqrt(features.multiply(features).sum()))
    if strength < 1e-10 or divisor < 1e-10:
        return np.zeros(DIMENSION, dtype=np.float32), 0.0
    return (latent / strength).astype(np.float32), min(1.0, strength / divisor)


def local_candidates(vector):
    _, _, vectors = index()
    return sorted([{"id": doc["id"], "sha256": doc["sha256"],
                    "score": float(score)} for doc, score in zip(passages(), vectors @ vector)],
                  key=lambda c: (-c["score"], c["id"]))


def semantic_candidates(question):
    """Unfiltered vector ranks, used for evaluation and the bounded hybrid."""
    vector, strength = embed_query(question)
    return local_candidates(vector), strength


def hybrid_retrieve(question, candidates=None):
    """Combine lexical anchors and latent similarity, with conservative abstention."""
    lexical = retrieve(question)
    vector, strength = embed_query(question)
    if candidates is None:
        candidates = local_candidates(vector)
    by_id = {doc["id"]: doc for doc in passages()}
    scores = {entry["id"]: entry["score"] for entry in candidates}
    lexical_ids = {doc["id"] for doc in lexical}
    if lexical:
        # Keep lexical evidence and use similarity to resolve tied lexical ranks.
        # Don't add unrelated topics merely because of weak shared vocabulary.
        docs = sorted(lexical, key=lambda doc: (-doc["score"], -scores.get(doc["id"], 0), doc["id"]))
        top = candidates[0] if candidates else None
        if (top and top["id"] not in lexical_ids and strength >= .10 and top["score"] >= .82
                and by_id[top["id"]]["topic"] in {doc["topic"] for doc in lexical}):
            doc = by_id[top["id"]]
            docs.insert(0, {**{k: doc[k] for k in ("id", "topic", "title", "text", "source")},
                            "score": 0, "matched_terms": [doc["topic"]]})
    else:
        top = candidates[0] if candidates else None
        if not top or strength < .10 or top["score"] < .67:
            return []
        topic = by_id[top["id"]]["topic"]
        other = next((c["score"] for c in candidates if by_id[c["id"]]["topic"] != topic), -1)
        if top["score"] - other < .09:
            return []
        docs = []
        for candidate in candidates:
            if by_id[candidate["id"]]["topic"] == topic and candidate["score"] >= max(.67, top["score"] - .12):
                doc = by_id[candidate["id"]]
                docs.append({k: doc[k] for k in ("id", "topic", "title", "text", "source")})
                # Provider receives approved vocabulary only, not raw question terms.
                docs[-1].update(score=0, matched_terms=[topic])
    output = []
    for doc in docs[:4]:
        provenance = by_id[doc["id"]]
        output.append({**doc, "source_uri": provenance["source_uri"], "sha256": provenance["sha256"],
                       "retrieval_score": round(scores.get(doc["id"], 0.0), 4),
                       "match": "lexical+semantic" if doc["id"] in lexical_ids else "semantic"})
    return output
