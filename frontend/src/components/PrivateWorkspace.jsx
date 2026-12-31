import { useState } from "react";
import { createPrivateReport, loadPrivateWorkspace, readPrivateReport } from "../services/api";
import "./PrivateWorkspace.css";

const labels = { owner: "مالك المتجر", analyst: "محلل", viewer: "مشاهد" };

export default function PrivateWorkspace({ session, onLogout, onDemo }) {
  const [workspace, setWorkspace] = useState(null);
  const [report, setReport] = useState(null);
  const [snapshot, setSnapshot] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const canWrite = session.user.role !== "viewer";

  async function load() {
    const data = await loadPrivateWorkspace(session.access_token);
    setWorkspace(data);
    setSnapshot(data.snapshots[0]?.snapshot_id || "");
  }

  async function perform(operation) {
    if (loading) return;
    setLoading(true);
    setError("");
    try {
      await operation();
    } catch (err) {
      setError(err.message || "تعذر تحميل مساحة العمل.");
    } finally { setLoading(false); }
  }

  return (
    <section className="private-workspace" aria-labelledby="private-heading">
      <div className="private-workspace__header">
        <div>
          <p>مساحة العمل الخاصة · {labels[session.user.role]}</p>
          <h2 id="private-heading">{workspace?.store?.name || "متجرك الآمن"}</h2>
          <span dir="ltr">{session.user.email}</span>
        </div>
        <div className="private-workspace__actions">
          <button onClick={onDemo}>تجربة بصيرة</button>
          <button onClick={onLogout}>تسجيل الخروج</button>
        </div>
      </div>
      <p className="private-workspace__notice">{canWrite ? "يمكنك تحليل الملفات محليًا وإنشاء تقارير من اللقطات الاصطناعية المحفوظة." : "حساب قراءة فقط. يمكنك استعراض التقارير المخزنة دون إنشاء تقارير أو رفع ملفات."}</p>
      <button disabled={loading} onClick={() => perform(load)}>{loading ? "جارٍ التحميل…" : "عرض تقارير المتجر المحفوظة"}</button>
      {error && <p role="alert" className="private-workspace__error">{error}</p>}
      {workspace && <div className="private-workspace__content">
        <h3>التقارير المحفوظة</h3>
        {workspace.reports.length ? <ul>{workspace.reports.map(item => <li key={item.report_id}>
          <span>{item.title}</span>
          <button disabled={loading} onClick={() => perform(async () => setReport(await readPrivateReport(session.access_token,item.report_id)))}>عرض التقرير</button>
        </li>)}</ul> : <p>لا توجد تقارير محفوظة.</p>}
        {canWrite && workspace.snapshots.length > 0 && <div className="private-workspace__create">
          <label htmlFor="snapshot-id">لقطة المتجر المحفوظة</label>
          <select id="snapshot-id" value={snapshot} onChange={event => setSnapshot(event.target.value)}>{workspace.snapshots.map(item => <option key={item.snapshot_id} value={item.snapshot_id}>{item.snapshot_id}</option>)}</select>
          <button disabled={loading || !snapshot} onClick={() => perform(async () => {
            setReport(await createPrivateReport(session.access_token,snapshot)); await load();
          })}>إنشاء تقرير من اللقطة</button>
        </div>}
        {report && <div className="private-workspace__report">
          <h3>{report.title}</h3>
          <div><span>الطلبات</span><strong>{report.payload.total_orders}</strong></div>
          <div><span>إجمالي قيم الطلبات</span><strong>{report.payload.total_sales} ر.س</strong></div>
          <div><span>الطلبات المتأخرة</span><strong>{report.payload.delayed_orders}</strong></div>
        </div>}
      </div>}
    </section>
  );
}
