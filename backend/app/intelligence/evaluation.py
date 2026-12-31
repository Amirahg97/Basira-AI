"""Small, explicit regression benchmark; not part of embedding training."""
from backend.app.intelligence.knowledge import retrieve
from backend.app.intelligence.semantic import hybrid_retrieve

# Multiple intents and languages, paraphrases not copied as entire training rows.
CASES = (
    ("رفوف المحل فاضية", "inventory-action"),
    ("وش أسوي إذا بضاعتي قربت تخلص", "inventory-action"),
    ("الطرود طولت وما وصلت", "orders-delay"),
    ("كيف أقلل إعادة السلع للبائع بعد الشراء؟", "returns-action"),
    ("أبي أرفع قيمة سلة المشتريات", "sales-action"),
    ("كيف أعرف احتياج الفترة المقبلة؟", "forecast-limits"),
    ("القفزات المفاجئة في الأرقام تحتاج مراجعة؟", "anomaly-limits"),
    ("كيف أحافظ على سرية معلومات الأشخاص؟", "privacy-guidance"),
    ("أفرق بين إجمالي الفواتير والدخل الصافي كيف؟", "sales-definition"),
    ("What happens when the warehouse shelves are empty?", "inventory-action"),
    ("How can I manage parcels that are overdue?", "orders-delay"),
    ("What should I do when buyers send items back?", "returns-action"),
    ("How can I grow the basket size?", "sales-action"),
    ("What is the difference between turnover and net receipts?", "sales-definition"),
    ("How should I estimate the upcoming volume?", "forecast-limits"),
    ("How do I investigate an abnormal jump?", "anomaly-limits"),
    ("How can I keep personal details confidential?", "privacy-guidance"),
    ("تحليل المبيعات", "sales-definition"),
    ("كيف أتابع الطلبات المتأخرة؟", "orders-delay"),
    ("هل يمكن التنبؤ بالطلب؟", "forecast-limits"),
)
UNKNOWN = (
    "ما لون السماء؟", "أبي وصفة طبخ", "ما عاصمة اليابان؟",
    "How far away is the moon?", "اشرح لي الفعل المضارع",
    "What is the weather today?", "كم عمر الجبل؟", "hello world",
)


def evaluate():
    report = {}
    for name, search in (("lexical", retrieve), ("hybrid", hybrid_retrieve)):
        hits = 0
        reciprocal = 0.0
        misses = []
        for question, expected in CASES:
            retrieved = [doc["id"] for doc in search(question)[:3]]
            if expected in retrieved:
                hits += 1
                reciprocal += 1 / (retrieved.index(expected) + 1)
            else:
                misses.append({"question": question, "expected": expected, "retrieved": retrieved})
        false_accepts = [q for q in UNKNOWN if search(q)]
        report[name] = {"hit_at_3": hits, "total": len(CASES),
                        "recall_at_3_pct": round(100 * hits / len(CASES), 2),
                        "mrr_at_3": round(reciprocal / len(CASES), 4),
                        "abstentions": len(UNKNOWN) - len(false_accepts),
                        "unknown_total": len(UNKNOWN), "misses": misses,
                        "false_accepts": false_accepts}
    return report
