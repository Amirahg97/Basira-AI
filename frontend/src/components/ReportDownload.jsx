import { Download, FileText, LoaderCircle } from "lucide-react";

import "./ReportDownload.css";

function ReportDownload({ result, onDownload, loading = false, error = "" }) {
  if (!result || !["dashboard", "message"].includes(result.type)) return null;

  return (
    <section className="report-download" dir="rtl">
      <div className="report-download__details">
        <span className="report-download__icon" aria-hidden="true">
          <FileText size={24} strokeWidth={1.8} />
        </span>

        <div>
          <h2>تقرير أداء متجرك</h2>
          <p>احتفظ بالنتائج والتوصيات في تقرير منسق وجاهز للمشاركة.</p>
        </div>
      </div>

      <button
        className="report-download__button"
        disabled={loading}
        onClick={onDownload}
        type="button"
      >
        {loading ? (
          <LoaderCircle className="report-download__spinner" size={19} />
        ) : (
          <Download size={19} strokeWidth={1.9} />
        )}
        {loading ? "جاري تجهيز التقرير..." : "تحميل التقرير PDF"}
      </button>

      {error && (
        <p className="report-download__error" role="alert">
          {error}
        </p>
      )}
    </section>
  );
}

export default ReportDownload;
