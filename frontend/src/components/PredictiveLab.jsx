import { useState } from "react";
import { Area, CartesianGrid, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { getDemoPredictiveOverview } from "../services/api";
import "./PredictiveLab.css";
import DecisionCenter from "./DecisionCenter";

const number = new Intl.NumberFormat("en-SA", { maximumFractionDigits: 1 });
const money = new Intl.NumberFormat("en-SA", { maximumFractionDigits: 0 });
const models = { ridge: "Ridge Regression", seasonal_naive: "Seasonal Naive" };
const risks = { high: "مرتفع", medium: "متوسط", low: "منخفض" };
const alertLabels = { returns: "ارتفاع المرتجعات", sales_high: "ارتفاع غير معتاد في المبيعات", sales_low: "انخفاض غير معتاد في المبيعات" };

function ForecastChart({ data }) {
  const rows = [
    ...data.recent,
    ...data.daily.map((day) => ({ ...day, interval: [day.lower, day.upper] })),
  ];
  return (
    <div className="predict-chart">
      <div className="predict-legend">
        <span><i className="legend-actual" /> المبيعات السابقة</span>
        <span><i className="legend-predicted" /> التوقع</span>
        <span><i className="legend-interval" /> نطاق التوقع ({data.interval_target_pct}% مستهدف)</span>
      </div>
      <div className="predict-chart-canvas" dir="ltr" role="img" aria-label="رسم المبيعات السابقة والتوقع خلال 14 يومًا مع نطاق عدم اليقين">
        <ResponsiveContainer width="100%" height={280}>
          <ComposedChart data={rows} margin={{ top: 12, right: 18, bottom: 8, left: 0 }}>
            <CartesianGrid stroke="#e9dfd1" strokeDasharray="3 4" vertical={false} />
            <XAxis dataKey="date" tickFormatter={(value) => value.slice(5)} tick={{ fontSize: 11, fill: "#697983" }} minTickGap={18} />
            <YAxis tickFormatter={(value) => `${Math.round(value / 1000)}k`} tick={{ fontSize: 11, fill: "#697983" }} width={38} />
            <Tooltip formatter={(value, name) => [Array.isArray(value) ? value.map((n) => money.format(n)).join(" – ") : money.format(value), name]} />
            <Area type="monotone" dataKey="interval" name="نطاق التوقع" stroke="none" fill="#bcdde4" fillOpacity={0.7} isAnimationActive={false} />
            <Line type="monotone" dataKey="actual" name="المبيعات السابقة" stroke="#547f70" strokeWidth={2.4} dot={false} isAnimationActive={false} />
            <Line type="monotone" dataKey="forecast" name="التوقع" stroke="#397f98" strokeWidth={2.6} strokeDasharray="5 4" dot={false} isAnimationActive={false} />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export default function PredictiveLab() {
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    if (loading) return;
    setLoading(true);
    setError("");
    try {
      setResult(await getDemoPredictiveOverview());
    } catch {
      setError("تعذر تحميل النماذج التنبؤية. يمكنك إعادة المحاولة.");
    } finally {
      setLoading(false);
    }
  }

  const forecast = result?.forecast;
  const alerts = result?.anomalies;
  return (
    <section id="predictive-workspace" className="predict-lab" aria-labelledby="predict-heading">
      <div className="predict-header">
        <div>
          <p className="predict-eyebrow">بصيرة 2.0 · التحليل التنبؤي</p>
          <h2 id="predict-heading">مركز التحليل والقرار الاستباقي</h2>
          <p>توقع المبيعات، تحديد مخاطر المخزون ومراجعة التنبيهات، ثم إعداد خطة قرار مرتبطة بالأدلة.</p>
        </div>
        {!result && <button className="predict-action" onClick={load} disabled={loading}>{loading ? "جارٍ تشغيل النماذج…" : "عرض التوقعات"}</button>}
      </div>
      <p className="predict-notice">تجربة تعليمية على سجل اصطناعي مستقل؛ لا تتنبأ بمتجرك الحقيقي ولا تنفذ عمليات شراء تلقائية.</p>
      {error && <p role="alert" className="predict-error">{error}</p>}
      {result && (
        <div className="predict-content" aria-live="polite">
          <div className="predict-dataset">
            <span><strong>{number.format(result.dataset.days)}</strong> يومًا</span>
            <span><strong>{number.format(result.dataset.rows)}</strong> سجل صنف يومي</span>
            <span><strong>{result.dataset.sku_count}</strong> أصناف</span>
            <span dir="ltr">{result.dataset.start} — {result.dataset.end}</span>
          </div>
          <div className="predict-metrics">
            <article>
              <span>إجمالي المبيعات المتوقعة · {forecast.horizon_days} يومًا</span>
              <strong>{money.format(forecast.projected_total)} <small>ر.س</small></strong>
              <p>إجمالي افتراضي قبل الخصومات والتكاليف، لا صافي الربح</p>
            </article>
            <article>
              <span>خطأ التنبؤ WAPE</span>
              <strong>{number.format(forecast.test_metrics.wape_pct)}%</strong>
              <p>مقابل {number.format(forecast.baseline_test_metrics.wape_pct)}% لخط الأساس الموسمي</p>
            </article>
            <article>
              <span>أصناف ذات خطر مرتفع</span>
              <strong>{result.inventory.products.filter((p) => p.risk === "high").length}</strong>
              <p>احتمال عدم كفاية المخزون خلال مهلة التوريد</p>
            </article>
          </div>
          <DecisionCenter plan={result.action_plan} />
          <div className="predict-panel" id="predict-forecast">
            <div className="predict-panel-heading"><h3>توقع المبيعات اليومية</h3><span dir="ltr">{models[forecast.model] || forecast.model}</span></div>
            <ForecastChart data={forecast} />
            <div className="predict-eval">
              <p>متوسط الخطأ المطلق (MAE): <strong>{money.format(forecast.test_metrics.mae)} ر.س</strong> يوميًا</p>
              <p>تغطية نطاق التوقع في الاختبار: <strong>{number.format(forecast.interval_test_coverage_pct)}%</strong></p>
            </div>
            <details className="predict-details">
              <summary>منهجية التقييم والفترات الزمنية</summary>
              <div className="predict-splits">
                {Object.entries(result.split).map(([key, period]) => (
                  <div key={key}><strong>{{ train: "التدريب", validation: "اختيار النموذج", calibration: "معايرة النطاق", test: "اختبار مستقل" }[key]}</strong>
                    <span dir="ltr">{period.start} — {period.end}</span><span>{period.days} يومًا</span></div>
                ))}
              </div>
              <p>اختير النموذج على فترة التحقق فقط، وعُيّر النطاق على فترة منفصلة. التغطية تجريبية وليست ضمانًا للأداء المستقبلي.</p>
            </details>
            <details className="predict-details">
              <summary>تفاصيل التوقع اليومي</summary>
              <div className="predict-table-scroll"><table>
                <thead><tr><th>التاريخ</th><th>التوقع (ر.س)</th><th>الحد الأدنى</th><th>الحد الأعلى</th></tr></thead>
                <tbody>{forecast.daily.map((day) => <tr key={day.date}><td dir="ltr">{day.date}</td><td>{money.format(day.forecast)}</td><td>{money.format(day.lower)}</td><td>{money.format(day.upper)}</td></tr>)}</tbody>
              </table></div>
            </details>
          </div>
          <div className="predict-panel" id="predict-stock">
            <div className="predict-panel-heading"><h3>أولويات إعادة طلب المخزون</h3><span>{number.format(result.inventory.scenarios)} سيناريو محاكاة</span></div>
            <p className="predict-panel-caption">تقدير احتمال أن يتجاوز الطلب المخزون المتاح قبل وصول توريد جديد، دون احتساب توريدات قائمة أو تكاليف.</p>
            <div className="predict-table-scroll"><table className="predict-inventory">
              <thead><tr><th>الصنف</th><th>المتاح</th><th>مهلة التوريد</th><th>الخطر التقديري</th><th>وحدات إضافية مقترحة</th></tr></thead>
              <tbody>{result.inventory.products.map((product) => (
                <tr key={product.sku}>
                  <td><strong>{product.name}</strong></td>
                  <td>{product.stock}</td><td>{product.lead_days} أيام</td>
                  <td><span className={`predict-risk risk-${product.risk}`}>{risks[product.risk]} · {number.format(product.stockout_probability_pct)}%</span></td>
                  <td>{product.suggested_reorder_units}</td>
                </tr>
              ))}</tbody>
            </table></div>
          </div>
          <div className="predict-panel" id="predict-anomalies">
            <div className="predict-panel-heading"><h3>تنبيهات الأنماط غير الطبيعية</h3><span dir="ltr">Isolation Forest</span></div>
            <p className="predict-panel-caption">اختبار على إشارات اصطناعية معلّمة؛ التنبيه للمراجعة البشرية وليس دليل احتيال.</p>
            <div className="predict-anomaly-metrics">
              <div><span>Precision</span><strong>{number.format(alerts.test_metrics.precision_pct)}%</strong></div>
              <div><span>Recall</span><strong>{number.format(alerts.test_metrics.recall_pct)}%</strong></div>
              <div><span>F1</span><strong>{number.format(alerts.test_metrics.f1_pct)}%</strong></div>
              <div><span>حالات مكتشفة</span><strong>{alerts.test_metrics.tp}/{alerts.test_metrics.injected_events}</strong></div>
            </div>
            {alerts.alerts.length ? (
              <ul className="predict-alerts">{alerts.alerts.map((alert) => (
                <li key={alert.date}><div><strong>{alertLabels[alert.signal]}</strong><small>{alert.signal === "returns" ? `نسبة المرتجعات: ${number.format(alert.return_rate_pct)}%` : `قيمة مسجلة: ${money.format(alert.observed_sales)} ر.س`}</small></div><time dateTime={alert.date} dir="ltr">{alert.date}</time></li>
              ))}</ul>
            ) : <p>لا توجد إشارات في فترة الاختبار.</p>}
          </div>
        </div>
      )}
    </section>
  );
}
