"""Original, versioned retail guidance. No customer records or external content."""
import re
import unicodedata

# Each excerpt is an intentionally bounded piece of the Basira knowledge base.
DOCUMENTS = (
    ("sales", "sales-definition", "قراءة المبيعات",
     "إجمالي قيم الطلبات المسجلة لا يساوي الإيراد الصافي. افصلي الطلبات الملغاة والمرتجعة، ثم قارني المبيعات المكتملة بعد التسويات والتكاليف قبل اتخاذ قرار مالي.",
     "مبيعات صافي إيراد ايراد إجمالي قيمة طلبات متوسط أرباح sales revenue total profit average"),
    ("sales", "sales-action", "تحسين المبيعات",
     "قارني الفترات المتساوية، وراجعي متوسط قيمة الطلب والتحويل قبل زيادة الإنفاق التسويقي. اختبري تغييرًا واحدًا وسجلي نتيجته.",
     "مبيعات نمو أداء تحسين مبيعات زيادة تسويق sales growth performance marketing"),
    ("orders", "orders-delay", "إدارة الطلبات المتأخرة",
     "راجعي الطلبات المتأخرة بحسب مدة التأخير، وحددي سبب التعطل ومسؤول المتابعة، ثم تواصلي مع العميل وحددي موعد تحديث. تابعي نسبة التأخير دوريًا.",
     "طلبات تأخير تأخر متاخرة متأخرة شحن توصيل تنفيذ الطلبات delayed delay shipping fulfillment orders"),
    ("returns", "returns-action", "تقليل المرتجعات",
     "صنفي أسباب المرتجعات حسب المنتج والسبب، وافحصي الوصف والجودة والتغليف. لا تفسري زيادة المرتجعات قبل مقارنة عددها بحجم الطلبات في الفترة نفسها.",
     "مرتجعات مرتجع استرجاع استرداد إلغاء ملغاة refunds returns returned cancellations"),
    ("inventory", "inventory-action", "المخزون وإعادة الطلب",
     "ابدئي بحصر الأصناف النافدة وقليلة المخزون. لحساب نقطة إعادة الطلب، اجمعي الطلب المتوقع خلال مهلة التوريد مع مخزون الأمان. تحتاج هذه الخطوة إلى مبيعات يومية لكل صنف ومهل توريد.",
     "مخزون نفاد نافد كمية كميات منتج منتجات إعادة توريد stock inventory stockout replenishment product products"),
    ("forecast", "forecast-limits", "متطلبات التنبؤ بالطلب",
     "تحتاج توقعات الطلب إلى سجل زمني منتظم وكافٍ، مع تواريخ المبيعات لكل صنف. اختبري النموذج على فترات لاحقة لم تُستخدم في التدريب، وقارنيه بخط أساس. لا تستنتجي موعد نفاد المخزون من إجمالي مبيعات غير مؤرخ.",
     "تنبؤ توقع متوقع مستقبل طلب مستقبلي غدا القادم قادم توقعات forecast forecasting demand tomorrow next future prediction predict"),
    ("anomaly", "anomaly-limits", "متطلبات اكتشاف الشذوذ",
     "قارني القيم بخط أساس زمني مناسب يأخذ الموسمية وحجم الطلبات في الاعتبار. ارتفاع قيمة واحدة ليس دليلًا على الاحتيال، ويجب مراجعة التنبيه بشريًا.",
     "شذوذ شاذ غير طبيعي احتيال انحراف anomaly anomalies unusual fraud outlier"),
    ("privacy", "privacy-guidance", "خصوصية البيانات",
     "استخدمي البيانات المجمعة عند تقديم توصيات إدارية. لا تشاركي أسماء العملاء أو بيانات التواصل أو مفاتيح الوصول، وراجعي الصلاحيات قبل نقل البيانات إلى خدمة خارجية.",
     "خصوصية بيانات عملاء صلاحيات مشاركة حماية privacy customer customers access data"),
)

_DIACRITICS = re.compile(r"[\u064b-\u065f\u0670\u0640]")
_TRANSLATION = str.maketrans("أإآٱىةؤئ", "اااايهوي")


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    return _DIACRITICS.sub("", value).translate(_TRANSLATION)


def tokens(value: str) -> set[str]:
    words = re.findall(r"[^\W_]+", normalize(value), flags=re.UNICODE)
    result = set(words)
    for word in words:
        # Allow common Arabic definite-article and conjunction prefixes.
        for prefix in ("وال", "بال", "لل", "ال"):
            if word.startswith(prefix) and len(word) > len(prefix) + 2:
                result.add(word[len(prefix):])
    return result


def retrieve(question: str) -> list[dict]:
    query = tokens(question)
    matches = []
    for topic, doc_id, title, excerpt, keywords in DOCUMENTS:
        matched = query & tokens(keywords)
        if matched:
            matches.append({
                "id": doc_id, "topic": topic, "title": title, "text": excerpt,
                "source": "Basira retail knowledge base · v1",
                "score": len(matched), "matched_terms": sorted(matched),
            })
    return sorted(matches, key=lambda doc: (-doc["score"], doc["id"]))[:4]
