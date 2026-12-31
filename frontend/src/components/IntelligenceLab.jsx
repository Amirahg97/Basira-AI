import { useState } from "react";
import { askDemoIntelligence } from "../services/api";
import "./IntelligenceLab.css";

const examples = ["كيف أحسن المبيعات؟", "ما وضع المخزون؟", "كيف أخفض المرتجعات؟", "هل يمكن التنبؤ بالطلب؟"];
const agents = {
  supervisor: "المشرف", retrieval: "استرجاع الأدلة", analytics: "محلل البيانات",
  ranking: "ترتيب الأدلة", compose: "صياغة الإجابة", verify: "التحقق",
};
const modes = {
  local_retrieval: "استرجاع محلي · دون نموذج خارجي",
  llm_ranked: "ترتيب الأدلة بنموذج لغوي",
  local_fallback: "استرجاع محلي · تعذر النموذج الخارجي",
};
const statuses = { grounded: "إجابة مدعومة بالأدلة", no_evidence: "أدلة غير كافية", blocked: "طلب مرفوض" };
const format = new Intl.NumberFormat("ar-SA", { maximumFractionDigits: 2 });

export default function IntelligenceLab() {
  const [question, setQuestion] = useState(examples[0]);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  async function submit(value) {
    if (!value.trim() || loading) return;
    setQuestion(value);
    setResult(null);
    setError("");
    setLoading(true);
    try {
      setResult(await askDemoIntelligence(value));
    } catch {
      setError("تعذر الاتصال بمختبر بصيرة. حاولي مرة أخرى.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="intel-lab" aria-labelledby="intel-heading">
      <header className="intel-header">
        <div>
          <p className="intel-kicker">بصيرة 2.0 · بيانات اصطناعية</p>
          <h2 id="intel-heading">مختبر الذكاء المدعوم بالأدلة</h2>
          <p>توصيات إدارية موثقة، مع مؤشرات محسوبة مباشرة من المتجر التجريبي.</p>
        </div>
        <span className="intel-technology" dir="ltr">LangGraph · RAG</span>
      </header>
      <div className="intel-examples" aria-label="أسئلة مقترحة">
        {examples.map((example) => (
          <button key={example} type="button" disabled={loading}
            onClick={() => submit(example)}>{example}</button>
        ))}
      </div>
      <form className="intel-form" onSubmit={(event) => { event.preventDefault(); submit(question); }}>
        <label htmlFor="intel-question">اسألي مختبر بصيرة</label>
        <div className="intel-input-row">
          <input id="intel-question" value={question} onChange={(event) => setQuestion(event.target.value)}
            maxLength={500} disabled={loading} required />
          <button type="submit" disabled={loading || !question.trim()}>{loading ? "جارٍ التحقق…" : "استرجاع الأدلة"}</button>
        </div>
      </form>
      {error && <p role="alert" className="intel-error">{error}</p>}
      {result && (
        <div className="intel-results" aria-live="polite">
          <div className="intel-result-meta">
            <strong>{statuses[result.status]}</strong>
            <span>{modes[result.mode]}</span>
            <span dir="ltr">{format.format(result.elapsed_ms)} ms</span>
          </div>
          <ol className="intel-trace" aria-label="خطوات معالجة السؤال">
            {result.trace.map((node) => <li key={node}>{agents[node] || node}</li>)}
          </ol>
          {result.facts.length > 0 && (
            <div className="intel-facts">
              {result.facts.map((fact) => (
                <article key={fact.id}>
                  <p>{fact.title}</p>
                  <strong>{format.format(fact.value)} <small>{fact.unit}</small></strong>
                  <span>بيانات المتجر التجريبي</span>
                </article>
              ))}
            </div>
          )}
          <div className="intel-answer">
            <h3>التوصية والتحليل</h3>
            {result.status !== "grounded" ? <p>{result.answer}</p> : (
              <ul>
                {result.citations.map((doc) => <li key={doc.id}>{doc.text} <a href={`#evidence-${doc.id}`}>المصدر</a></li>)}
              </ul>
            )}
          </div>
          {result.citations.length > 0 && (
            <div className="intel-citations">
              <h3>الأدلة والمصادر</h3>
              {result.citations.map((doc) => (
                <article id={`evidence-${doc.id}`} key={doc.id}>
                  <strong>{doc.title}</strong>
                  <small dir="ltr">{doc.source} / {doc.id}</small>
                </article>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
