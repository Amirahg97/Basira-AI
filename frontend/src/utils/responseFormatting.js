import { BRAND_NAME } from "../branding";

const isRecord = (value) =>
  value !== null && typeof value === "object" && !Array.isArray(value);

export function toDisplayText(value) {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }

  try {
    return JSON.stringify(value);
  } catch {
    return "—";
  }
}

export function normalizeMessageResponse(result) {
  const payload = isRecord(result) ? result : {};
  const data = isRecord(payload.data) ? payload.data : {};
  const hasPresentationFields = [
    "title",
    "summary",
    "details",
    "recommendations",
    "category",
    "risk_level",
  ].some((key) => key in data);

  if (hasPresentationFields) {
    return {
      title: toDisplayText(data.title || "نتيجة التحليل").replaceAll(
        "StorePilot AI",
        BRAND_NAME,
      ),
      category:
        typeof data.category === "string" ? data.category : "summary",
      risk_level:
        typeof data.risk_level === "string" ? data.risk_level : null,
      summary: toDisplayText(data.summary || payload.message).replaceAll(
        "StorePilot AI",
        BRAND_NAME,
      ),
      details: isRecord(data.details) ? data.details : {},
      recommendations: Array.isArray(data.recommendations)
        ? data.recommendations
        : [],
    };
  }

  const structuredDetails = {};

  for (const key of ["metrics", "health", "risks", "opportunities"]) {
    if (data[key] !== null && data[key] !== undefined) {
      structuredDetails[key] = data[key];
    }
  }

  return {
    title: "ملخص أداء المتجر",
    category: "summary",
    risk_level: null,
    summary: toDisplayText(payload.message || "لا توجد نتائج متاحة."),
    details: structuredDetails,
    recommendations: [],
  };
}

export function safeDashboardData(value) {
  return isRecord(value) ? value : {};
}

const LABELS = {
  metrics: "المؤشرات",
  health: "صحة المتجر",
  risks: "المخاطر",
  opportunities: "الفرص",
  health_score: "درجة الصحة",
  health_status: "حالة المتجر",
  reasons: "الأسباب",
  score_components: "تفاصيل احتساب الدرجة",
  delayed_penalty: "أثر الطلبات المتأخرة",
  open_orders_penalty: "أثر الطلبات المفتوحة",
  cancellation_penalty: "أثر الإلغاءات",
  sales_concentration_penalty: "أثر تركّز المبيعات",
  no_completion_penalty: "أثر غياب الطلبات المكتملة",
  total_orders: "إجمالي الطلبات",
  total_sales: "إجمالي المبيعات",
  completion_rate: "معدل الإكمال",
  title: "العنوان",
  observation: "الملاحظة",
  supporting_metric: "الدليل من البيانات",
  business_impact: "الأثر المتوقع",
  recommended_action: "الإجراء المقترح",
  priority: "الأولوية",
  category: "الفئة",
};

export function displayLabel(value) {
  return LABELS[value] || String(value).replaceAll("_", " ");
}

const PRIORITY_LABELS = {
  critical: "حرجة",
  high: "مرتفعة",
  medium: "متوسطة",
  moderate: "متوسطة",
  low: "منخفضة",
};

export function formatPriority(value) {
  const displayValue = toDisplayText(value);
  return PRIORITY_LABELS[displayValue.trim().toLowerCase()] || displayValue;
}

export function formatStructuredValue(value, key = "") {
  const normalizedKey = String(key).trim().toLowerCase();

  if (typeof value !== "number") {
    return normalizedKey === "priority"
      ? formatPriority(value)
      : toDisplayText(value);
  }

  const formatted = new Intl.NumberFormat("en-US", {
    maximumFractionDigits: 2,
  }).format(value);

  if (
    normalizedKey.includes("sales") ||
    normalizedKey.includes("revenue") ||
    normalizedKey.includes("order_value")
  ) {
    return `${formatted} ريال`;
  }
  if (
    normalizedKey.includes("percentage") ||
    normalizedKey.endsWith("_rate")
  ) {
    return `${formatted}%`;
  }
  return formatted;
}

export function hasDisplayValue(value) {
  if (value === null || value === undefined || value === "") return false;
  if (Array.isArray(value)) return value.some(hasDisplayValue);
  if (isRecord(value)) return Object.values(value).some(hasDisplayValue);
  return true;
}

function normalizeText(value) {
  return String(value || "")
    .trim()
    .toLocaleLowerCase()
    .replace(/[أإآ]/g, "ا")
    .replace(/ى/g, "ي")
    .replace(/[،,؛;:.!?؟]+/g, " ")
    .replace(/\s+/g, " ");
}

export function deduplicateStrings(values, against = []) {
  const seen = against.map(normalizeText);
  return (Array.isArray(values) ? values : []).filter((value) => {
    if (typeof value !== "string" || !value.trim()) return false;
    const normalized = normalizeText(value);
    if (seen.includes(normalized)) return false;
    seen.push(normalized);
    return true;
  });
}

export function collectStrings(value) {
  if (typeof value === "string") return [value];
  if (Array.isArray(value)) return value.flatMap(collectStrings);
  if (isRecord(value)) return Object.values(value).flatMap(collectStrings);
  return [];
}

export { isRecord };
