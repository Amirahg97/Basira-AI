import { useState } from "react";
import { AlertTriangle, Check, ClipboardList, Package, TrendingUp } from "lucide-react";
import "./DecisionCenter.css";

const count = new Intl.NumberFormat("en-SA", { maximumFractionDigits: 1 });
const money = new Intl.NumberFormat("en-SA", { maximumFractionDigits: 0 });
const priorities = { high: "أولوية عالية", medium: "أولوية متوسطة", routine: "متابعة دورية" };
const categories = {
  inventory: { label: "المخزون", Icon: Package, target: "#predict-stock" },
  anomaly: { label: "مراجعة التنبيهات", Icon: AlertTriangle, target: "#predict-anomalies" },
  forecast: { label: "التخطيط", Icon: TrendingUp, target: "#predict-forecast" },
};

function Evidence({ evidence }) {
  if (evidence.kind === "inventory") return (
    <dl className="decision-evidence">
      <div><dt>خطر تقديري قبل التوريد</dt><dd>{count.format(evidence.risk_pct)}%</dd></div>
      <div><dt>مهلة التوريد</dt><dd>{evidence.lead_days} أيام</dd></div>
      <div><dt>المخزون المتاح</dt><dd>{count.format(evidence.stock)} وحدة</dd></div>
      <div><dt>الطلب المتوقع خلال المهلة</dt><dd>{count.format(evidence.expected_lead_demand)} وحدة</dd></div>
      <div><dt>فجوة محاكاة مقترحة</dt><dd>{count.format(evidence.gap_units)} وحدة</dd></div>
      <div><dt>سيناريوهات المحاكاة</dt><dd>{evidence.scenarios == null ? "—" : count.format(evidence.scenarios)}</dd></div>
    </dl>
  );
  if (evidence.kind === "anomaly") return (
    <div className="decision-anomaly-evidence">
      <strong>{evidence.count} {evidence.count === 1 ? "إشارة تاريخية" : "إشارات تاريخية"}</strong>
      <ul>
        {evidence.alerts.map((alert) => (
          <li key={alert.date}>
            <time dir="ltr" dateTime={alert.date}>{alert.date}</time>
            <span>{evidence.signal === "returns"
              ? `مرتجعات ${count.format(alert.return_rate_pct)}%`
              : `مبيعات مسجلة ${money.format(alert.observed_sales)} ر.س`}</span>
          </li>
        ))}
      </ul>
    </div>
  );
  const percent = (n) => n === null || n === undefined ? "غير متاح" : `${count.format(n)}%`;
  return (
    <dl className="decision-evidence">
      <div><dt>إجمالي التوقع ({evidence.horizon_days} يومًا)</dt><dd>{money.format(evidence.projected_total)} ر.س</dd></div>
      <div><dt>مقارنة بفترة سابقة</dt><dd dir="ltr">{evidence.change_pct === null ? "—" : `${evidence.change_pct > 0 ? "+" : ""}${count.format(evidence.change_pct)}%`}</dd></div>
      <div><dt>خطأ النموذج WAPE</dt><dd>{percent(evidence.wape_pct)}</dd></div>
      <div><dt>خطأ خط الأساس WAPE</dt><dd>{percent(evidence.baseline_wape_pct)}</dd></div>
      <div><dt>تغطية النطاق في الاختبار</dt><dd>{percent(evidence.interval_test_coverage_pct)}</dd></div>
    </dl>
  );
}

export default function DecisionCenter({ plan }) {
  const [priority, setPriority] = useState("all");
  const [category, setCategory] = useState("all");
  const [reviewed, setReviewed] = useState({});
  const [hideReviewed, setHideReviewed] = useState(false);
  if (!plan) return null;

  const complete = plan.items.filter((item) => reviewed[item.id]).length;
  const urgent = plan.items.filter((item) => item.priority === "high" && !reviewed[item.id]).length;
  const visible = plan.items.filter((item) =>
    (priority === "all" || item.priority === priority) &&
    (category === "all" || item.category === category) &&
    (!hideReviewed || !reviewed[item.id]));
  const review = (id) => setReviewed((current) => ({ ...current, [id]: !current[id] }));

  return (
    <section id="decision-center" className="decision-center" aria-labelledby="decision-title">
      <header className="decision-header">
        <div className="decision-heading">
          <span className="decision-heading-icon"><ClipboardList size={23} aria-hidden="true" /></span>
          <div>
            <h3 id="decision-title">خطة القرار التنفيذية</h3>
            <p>توصيات مرتبة بحسب الأولوية، مع أدلة من النماذج وإجراءات للمراجعة البشرية.</p>
          </div>
        </div>
        <div className="decision-source">
          <span>مرجع المحاكاة</span>
          <time dir="ltr" dateTime={plan.as_of}>{plan.as_of}</time>
        </div>
      </header>
      <div className="decision-summary" aria-live="polite">
        <div><span>توصيات للمراجعة</span><strong>{plan.items.length - complete}</strong></div>
        <div className="decision-urgent"><span>أولوية عالية متبقية</span><strong>{urgent}</strong></div>
        <div><span>تمت مراجعتها</span><strong>{complete}<small> من {plan.items.length}</small></strong></div>
        <div className="decision-progress">
          <label htmlFor="decision-progress">تقدم المراجعة</label>
          <progress id="decision-progress" max={Math.max(plan.items.length, 1)} value={complete}>{complete}</progress>
        </div>
      </div>
      <div className="decision-controls">
        <label className="decision-filter">الأولوية
          <select value={priority} onChange={(e) => setPriority(e.target.value)}>
            <option value="all">جميع الأولويات</option>
            {Object.entries(priorities).map(([key, value]) => <option key={key} value={key}>{value}</option>)}
          </select>
        </label>
        <label className="decision-filter">المجال
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="all">جميع المجالات</option>
            {Object.entries(categories).map(([key, value]) => <option key={key} value={key}>{value.label}</option>)}
          </select>
        </label>
        <label className="decision-checkbox">
          <input type="checkbox" checked={hideReviewed} onChange={(e) => setHideReviewed(e.target.checked)} />
          إخفاء ما تمت مراجعته
        </label>
        <span className="decision-count" aria-live="polite">{visible.length} من {plan.items.length} توصيات</span>
      </div>
      {visible.length ? <div className="decision-grid">
        {visible.map((item) => {
          const { label, Icon, target } = categories[item.category];
          const done = Boolean(reviewed[item.id]);
          return (
            <article className={`decision-card decision-${item.priority}${done ? " decision-reviewed" : ""}`} key={item.id}>
              <div className="decision-card-meta">
                <span className="decision-category"><Icon size={17} aria-hidden="true" /> {label}</span>
                <span className={`decision-priority priority-${item.priority}`}>{priorities[item.priority]}</span>
              </div>
              <h4>{item.title}</h4>
              <Evidence evidence={item.evidence} />
              <details className="decision-steps">
                <summary>الإجراء المقترح وحدوده</summary>
                <ol>{item.steps.map((step) => <li key={step}>{step}</li>)}</ol>
                <p><strong>المسؤول المقترح:</strong> {item.owner} · {item.review_window}</p>
                <p className="decision-limit">{item.limitation}</p>
              </details>
              <div className="decision-card-footer">
                <a href={target}>عرض التحليل</a>
                <button type="button" aria-pressed={done} aria-label={`${done ? "إلغاء مراجعة" : "تمت مراجعة"}: ${item.title}`} onClick={() => review(item.id)}>
                  {done && <Check size={15} aria-hidden="true" />}{done ? "تمت المراجعة" : "تحديد كمراجَعة"}
                </button>
              </div>
            </article>
          );
        })}
      </div> : <p className="decision-empty" role="status">لا توجد توصيات تطابق الفلاتر الحالية.</p>}
      <p className="decision-note">المراجعة محلية لهذه الجلسة ولا تُحفظ، وتعني الاطلاع فقط. التوصيات تستند إلى سجل اصطناعي مستقل؛ لا ينفّذ النظام أي إجراء أو شراء.</p>
    </section>
  );
}
