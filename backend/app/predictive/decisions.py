"""Deterministic, evidence-linked recommendations for the synthetic forecast only.

No network calls, account data, automated purchase orders, or LLM-generated
financial claims. Priority is an explicit planning policy, not a learned score.
"""
from collections import defaultdict

POLICY_VERSION = "decision-policy-v1"
PRIORITY_ORDER = {"high": 0, "medium": 1, "routine": 2}

SIGNALS = {
    "returns": ("راجعي أسباب المرتجعات", "خدمة العملاء والجودة",
                ["راجعي أسباب المرتجعات وسجلات المنتجات في التواريخ المشار إليها.",
                 "تحققي من سياسة الاسترجاع ووصف المنتجات، ودوّني السبب المؤكد قبل التصحيح."]),
    "sales_high": ("تحققي من الارتفاع غير المعتاد في المبيعات", "عمليات المتجر",
                   ["قارني المبيعات المسجلة بالفواتير والعروض خلال التواريخ المشار إليها.",
                    "تحققي من التكرار أو تغيير الأسعار قبل تعديل خطة الطلب."]),
    "sales_low": ("راجعي الانخفاض غير المعتاد في المبيعات", "عمليات المتجر",
                  ["راجعي توفر الأصناف وحالة الدفع والقنوات في التواريخ المشار إليها.",
                   "تحققي من جودة تسجيل المبيعات قبل اتخاذ قرار تسويقي."]),
}


def build_action_plan(overview):
    """Derive a stable planning queue from the same overview shown in the UI."""
    if not overview["dataset"]["synthetic"]:
        raise ValueError("Action plan is limited to synthetic data")
    forecast = overview["forecast"]
    items = []

    for product in overview["inventory"]["products"]:
        if product["risk"] == "low":
            continue
        priority = product["risk"]
        items.append({
            "id": "inventory:" + product["sku"], "category": "inventory", "priority": priority,
            "title": "راجعي خطة توريد " + product["name"],
            "owner": "مسؤول المخزون", "review_window": "قبل اعتماد خطة التوريد" if priority == "high" else "خلال مراجعة الخطة القادمة",
            "evidence": {
                "kind": "inventory", "sku": product["sku"], "name": product["name"],
                "stock": product["stock"], "lead_days": product["lead_days"],
                "risk_pct": product["stockout_probability_pct"],
                "expected_lead_demand": product["expected_lead_demand"],
                "gap_units": product["suggested_reorder_units"],
                "scenarios": overview["inventory"]["scenarios"],
            },
            "steps": [
                "تحققي من رصيد المخزون الفعلي والتوريدات قيد الوصول والطلب المحجوز.",
                "راجعي إمكانية التعجيل بالتوريد أو تغطية الفجوة؛ اعتمدي الكمية بعد مراجعة التكلفة والحد الأدنى للطلب."
            ],
            "limitation": "الفجوة محسوبة من تقدير المئين التسعين للطلب خلال مهلة التوريد، وليست أمر شراء أو احتمالًا معايرًا على متجر حقيقي.",
        })

    grouped = defaultdict(list)
    for alert in overview["anomalies"]["alerts"]:
        if alert["signal"] in SIGNALS:
            grouped[alert["signal"]].append(alert)
    for signal, alerts in grouped.items():
        title, owner, steps = SIGNALS[signal]
        ordered = sorted(alerts, key=lambda alert: alert["date"], reverse=True)
        items.append({
            "id": "anomaly:" + signal, "category": "anomaly", "priority": "medium",
            "title": title, "owner": owner, "review_window": "قبل تفسير نتائج الفترة التاريخية",
            "evidence": {"kind": "anomaly", "signal": signal, "count": len(ordered),
                         "alerts": [{"date": alert["date"], "observed_sales": alert["observed_sales"],
                                     "return_rate_pct": alert["return_rate_pct"]} for alert in ordered]},
            "steps": steps.copy(),
            "limitation": "إشارة من اختبار تاريخي اصطناعي؛ لا تثبت وجود احتيال أو سبب محدد.",
        })

    recent = forecast["recent"]
    daily = forecast["daily"]
    comparable = bool(recent) and len(recent) == forecast["horizon_days"] == len(daily)
    previous_total = sum(row["actual"] for row in recent) if comparable else None
    delta = (round(100 * (forecast["projected_total"] - previous_total) / previous_total, 2)
             if previous_total is not None and previous_total > 0 else None)
    current_wape = forecast["test_metrics"]["wape_pct"]
    baseline_wape = forecast["baseline_test_metrics"]["wape_pct"]
    coverage = forecast["interval_test_coverage_pct"]
    target = forecast["interval_target_pct"]
    # Require both observed baseline improvement and measured interval coverage
    # before highlighting a directional change. Not a production SLA.
    quality_ok = (current_wape is not None and baseline_wape is not None
                  and current_wape < baseline_wape and coverage >= target)
    if not quality_ok:
        title = "راجعي جودة التوقع قبل استخدامه في التخطيط"
        priority = "medium"
        steps = ["قارني خطأ النموذج بخط الأساس وراجعي تغطية نطاق التوقع في الاختبار.",
                 "استخدمي النطاق للمراجعة البشرية فقط، وأعيدي تقييم النموذج قبل تغيير الخطة."]
    elif delta is not None and delta >= 10:
        title = "استعدي لاحتمال زيادة الطلب خلال أفق التوقع"
        priority = "medium"
        steps = ["قارني التوقع اليومي ونطاقه مع توفر الأصناف وقدرة التنفيذ.",
                 "راجعي خطة التوريد والتشغيل دون زيادة الإنفاق أو اعتماد مشتريات من التوقع وحده."]
    elif delta is not None and delta <= -10:
        title = "راجعي خطة التشغيل مع انخفاض المبيعات المتوقع"
        priority = "medium"
        steps = ["راجعي أيام الانخفاض المتوقعة والنطاق المحيط بها، ومواعيد التوريد.",
                 "تحققي من الطلب الفعلي قبل تخفيض المخزون أو تغيير الحملات."]
    else:
        title = "راجعي خطة الطلب والمبيعات للفترة المقبلة"
        priority = "routine"
        steps = ["راجعي التوقع اليومي ونطاق عدم اليقين قبل إعداد خطة التشغيل.",
                 "قارني التوقع بالطلب الفعلي عند توفر بيانات جديدة وأعيدي التقييم."]
    items.append({
        "id": "forecast:planning", "category": "forecast", "priority": priority,
        "title": title, "owner": "مسؤول التخطيط", "review_window": "قبل بدء أفق التوقع",
        "evidence": {
            "kind": "forecast", "horizon_days": forecast["horizon_days"],
            "start": daily[0]["date"], "end": daily[-1]["date"],
            "projected_total": forecast["projected_total"], "previous_total": previous_total,
            "change_pct": delta, "wape_pct": current_wape, "baseline_wape_pct": baseline_wape,
            "interval_test_coverage_pct": coverage, "interval_target_pct": target,
            "quality_ok": quality_ok,
        },
        "steps": steps,
        "limitation": "إجمالي افتراضي قبل الخصومات والتكاليف. المقارنة بفترة اصطناعية سابقة مماثلة، والتغير المتوقع ليس نموًا محققًا.",
    })
    items.sort(key=lambda item: (PRIORITY_ORDER[item["priority"]],
                0 if item["category"] == "inventory" else 1 if item["category"] == "anomaly" else 2,
                -item["evidence"]["risk_pct"] if item["category"] == "inventory" else 0,
                item["id"]))
    return {"policy_version": POLICY_VERSION, "as_of": overview["dataset"]["end"],
            "dataset_id": overview["dataset"]["id"], "synthetic": True,
            "items": items}
