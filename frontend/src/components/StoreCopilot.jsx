import { useRef, useState } from "react";
import {
  FileSpreadsheet,
  MessageSquareText,
  Sparkles,
  UploadCloud,
} from "lucide-react";

import { BRAND_NAME } from "../branding";
import "./StoreCopilot.css";

function StoreCopilot({
  file,
  setFile,
  question,
  setQuestion,
  onSubmit,
  onStartDemo,
  onExitDemo,
  demoMode = false,
  allowFileUpload = true,
  loading,
  error,
}) {
  const fileInputRef = useRef(null);
  const [dragActive, setDragActive] = useState(false);
  const [fileError, setFileError] = useState("");
  const showingDemo = demoMode || !allowFileUpload;

  const handleFile = (selectedFile) => {
    if (!selectedFile) return;

    const normalizedName = selectedFile.name.toLowerCase();
    const validExtension =
      normalizedName.endsWith(".xlsx") || normalizedName.endsWith(".xls");

    if (!validExtension) {
      setFileError("يرجى اختيار ملف Excel بصيغة xlsx أو xls.");
      return;
    }

    setFileError("");
    setFile(selectedFile);
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setDragActive(false);
    handleFile(event.dataTransfer.files?.[0]);
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    onSubmit();
  };

  const openFilePicker = () => fileInputRef.current?.click();

  const handleUploadKeyDown = (event) => {
    if (event.key !== "Enter" && event.key !== " ") return;

    event.preventDefault();
    openFilePicker();
  };

  return (
    <section id="analysis-workspace" className="store-copilot" dir="rtl">
      <div className="store-copilot__introduction">
        <h2>{"مرحبًا بك في " + BRAND_NAME}</h2>
        <p>
          {showingDemo
            ? "استكشف بيانات المتجر الجاهز واسأل عن المبيعات والطلبات والمخزون."
            : "ارفع بيانات متجرك، وحدد ما الذي تريد تحليله، واترك الباقي علينا."}
        </p>
      </div>

      <form onSubmit={handleSubmit}>
        {showingDemo ? (
          <div className="store-copilot__demo-card" role="status">
            <span className="store-copilot__demo-icon" aria-hidden="true">
              <Sparkles size={23} />
            </span>

            <div className="store-copilot__demo-copy">
              <strong>أنت الآن تستكشف متجرًا تجريبيًا</strong>
              <span>بيانات جاهزة للتحليل بدون رفع أي ملف</span>
            </div>

            {allowFileUpload && (
              <button
                className="store-copilot__demo-exit"
                onClick={onExitDemo}
                type="button"
              >
                استخدام ملف Excel
              </button>
            )}
          </div>
        ) : (
          <>
            <div
              aria-label="اختيار ملف بيانات المتجر"
              className={
                "store-copilot__upload" +
                (dragActive ? " store-copilot__upload--active" : "")
              }
              onClick={openFilePicker}
              onDragLeave={() => setDragActive(false)}
              onDragOver={(event) => {
                event.preventDefault();
                setDragActive(true);
              }}
              onDrop={handleDrop}
              onKeyDown={handleUploadKeyDown}
              role="button"
              tabIndex={0}
            >
              <span className="store-copilot__upload-icon" aria-hidden="true">
                <UploadCloud size={28} strokeWidth={1.9} />
              </span>

              <h3>ارفع ملف بيانات المتجر</h3>
              <p>اسحب ملف Excel هنا أو اضغط لاختياره</p>

              <input
                accept=".xlsx,.xls"
                className="store-copilot__file-input"
                onChange={(event) => handleFile(event.target.files?.[0])}
                onClick={(event) => event.stopPropagation()}
                ref={fileInputRef}
                type="file"
              />

              {fileError && (
                <p className="store-copilot__file-error" role="alert">
                  {fileError}
                </p>
              )}

              {file && (
                <span className="store-copilot__selected-file">
                  <FileSpreadsheet size={19} color="var(--sp-primary)" />
                  <bdi dir="auto">{file.name}</bdi>
                </span>
              )}
            </div>

            <button
              className="store-copilot__demo-launch"
              disabled={loading}
              onClick={onStartDemo}
              type="button"
            >
              <Sparkles size={18} aria-hidden="true" />
              جرب بصيرة بدون ملف
            </button>
          </>
        )}

        <div className="store-copilot__question">
          <label htmlFor="basira-question">
            <MessageSquareText size={20} color="var(--sp-primary)" />
            ماذا تريد أن تعرف عن متجرك؟
          </label>

          <textarea
            id="basira-question"
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="مثال: حلل متجري بالكامل، أو كم عندي طلب متأخر؟"
            rows={4}
            maxLength={1200}
            value={question}
          />
        </div>

        {error && <p className="store-copilot__error">{error}</p>}

        <button
          className="store-copilot__submit"
          disabled={loading}
          type="submit"
        >
          {loading ? "جاري التحليل..." : "اسأل " + BRAND_NAME}
        </button>
      </form>
    </section>
  );
}

export default StoreCopilot;
