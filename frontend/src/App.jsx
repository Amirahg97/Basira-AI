import { useRef, useState } from "react";
import "./styles/App.css";

import LoginPage from "./components/LoginPage";
import Header from "./components/Header";
import StoreCopilot from "./components/StoreCopilot";
import Dashboard from "./components/Dashboard";
import AIResponse from "./components/AIResponse";
import ErrorBoundary from "./components/ErrorBoundary";
import ReportDownload from "./components/ReportDownload";
import IntelligenceLab from "./components/IntelligenceLab";
import PredictiveLab from "./components/PredictiveLab";
import PrivateWorkspace from "./components/PrivateWorkspace";

import { askDemoStore, askStorePilotWithFile, loginPrivate, logoutPrivate } from "./services/api";
import { downloadReportPdf } from "./utils/reportPdf";
import {
  normalizeMessageResponse,
  safeDashboardData,
} from "./utils/responseFormatting";

const PUBLIC_DEMO_ONLY = !["0", "false", "no", "off", ""].includes(
  String(import.meta.env.VITE_BASIRA_PUBLIC_DEMO_ONLY ?? "0").trim().toLowerCase(),
);

const LOCAL_WORKBOOKS = import.meta.env.VITE_BASIRA_LOCAL_WORKBOOKS === "1" && !PUBLIC_DEMO_ONLY;

function App() {
  const generation = useRef(0);
  const [session, setSession] = useState(null);
  const [localMode, setLocalMode] = useState(false);
  const [demoMode, setDemoMode] = useState(false);
  const isLoggedIn = Boolean(session || localMode || demoMode);
  const canUpload = !PUBLIC_DEMO_ONLY && (localMode || Boolean(session && session.user.role !== "viewer"));
  const [file, setFile] = useState(null);
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [reportLoading, setReportLoading] = useState(false);
  const [reportError, setReportError] = useState("");

  const analyzeStore = async (submittedQuestion, useDemo) => {
    const current = ++generation.current;
    setLoading(true);
    setError("");
    setReportError("");
    setResult(null);

    try {
      const response = useDemo
        ? await askDemoStore(submittedQuestion)
        : await askStorePilotWithFile(file, submittedQuestion, session?.access_token);
      if (current === generation.current) setResult(response);
    } catch (err) {
      if (current === generation.current) setError(err.message || "تعذر الاتصال بالخادم.");
    } finally {
      if (current === generation.current) setLoading(false);
    }
  };

  const handleSubmit = () => analyzeStore(question, demoMode || PUBLIC_DEMO_ONLY);

  const handleStartDemo = async () => {
    const initialQuestion = "حلل متجري بالكامل";

    setDemoMode(true);
    setFile(null);
    setQuestion(initialQuestion);

    await analyzeStore(initialQuestion, true);
  };

  const handleExitDemo = () => {
    if (PUBLIC_DEMO_ONLY) return;
    generation.current++;
    setLoading(false);
    setDemoMode(false);
    setQuestion("");
    setResult(null);
    setError("");
    setReportError("");
  };

  const handleLogin = async (email, password) => {
    const result = await loginPrivate(email, password);
    generation.current++; setLoading(false);
    setSession(result);
    setDemoMode(false);
    setLocalMode(false);
    setResult(null);
    setFile(null);
    setQuestion("");
  };

  const handleLogout = async () => {
    const token = session?.access_token;
    generation.current++;
    setSession(null); setLocalMode(false); setDemoMode(false); setLoading(false);
    setResult(null); setFile(null); setQuestion(""); setError(""); setReportError("");
    if (token) {
      try { await logoutPrivate(token); } catch {
        // Local credentials are removed even if the server is unreachable.
      }
    }
  };

  const handleDownloadReport = async () => {
    setReportLoading(true);
    setReportError("");

    try {
      await downloadReportPdf(result);
    } catch (err) {
      console.error(err);
      setReportError(
        err.message || "تعذر تحميل التقرير. حاولي مرة أخرى.",
      );
    } finally {
      setReportLoading(false);
    }
  };

  if (!isLoggedIn) {
    return (
      <LoginPage
        onLogin={handleLogin}
        localOnly={LOCAL_WORKBOOKS}
        onLocal={() => setLocalMode(true)}
        onDemo={handleStartDemo}
        demoOnly={PUBLIC_DEMO_ONLY}
      />
    );
  }

  return (
    <div className="app-shell">
      <div className="app-container">
        <Header />
        {(demoMode || PUBLIC_DEMO_ONLY) && (
          <nav className="workspace-nav" aria-label="أقسام بصيرة">
            <a href="#analysis-workspace"><strong>تحليل المتجر</strong><span>الطلبات والمبيعات والتقارير</span></a>
            <a href="#predictive-workspace"><strong>مركز القرار</strong><span>التنبؤ والمخزون والتنبيهات</span></a>
            <a href="#intelligence-workspace"><strong>مختبر الأدلة</strong><span>البحث الذكي وتقييم الجودة</span></a>
          </nav>
        )}

        {session && !demoMode && <PrivateWorkspace key={session.user.user_id} session={session} onLogout={handleLogout} onDemo={handleStartDemo} />}
        {demoMode && !PUBLIC_DEMO_ONLY && <button className="predict-action" onClick={handleExitDemo}>{session || localMode ? "العودة إلى مساحة العمل الخاصة" : "العودة لتسجيل الدخول"}</button>}
        {(demoMode || canUpload) && <StoreCopilot
          file={file}
          setFile={setFile}
          question={question}
          setQuestion={setQuestion}
          onSubmit={handleSubmit}
          onStartDemo={handleStartDemo}
          onExitDemo={handleExitDemo}
          demoMode={demoMode}
          allowFileUpload={canUpload}
          loading={loading}
          error={error}
        />}

        <ErrorBoundary resetKey={result}>
          <ReportDownload
            result={result}
            onDownload={handleDownloadReport}
            loading={reportLoading}
            error={reportError}
          />

          {result?.type === "dashboard" && (
            <Dashboard data={safeDashboardData(result?.data)} />
          )}

          {result?.type === "message" && (
            <AIResponse data={normalizeMessageResponse(result)} />
          )}
        </ErrorBoundary>

        {(demoMode || PUBLIC_DEMO_ONLY) && (<>
          <PredictiveLab />
          <IntelligenceLab />
        </>)}
      </div>
    </div>
  );
}

export default App;
