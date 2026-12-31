import { useState } from "react";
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

import { askDemoStore, askStorePilotWithFile } from "./services/api";
import { downloadReportPdf } from "./utils/reportPdf";
import {
  normalizeMessageResponse,
  safeDashboardData,
} from "./utils/responseFormatting";

const PUBLIC_DEMO_ONLY = !["0", "false", "no", "off", ""].includes(
  String(import.meta.env.VITE_BASIRA_PUBLIC_DEMO_ONLY ?? "0").trim().toLowerCase(),
);

function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [demoMode, setDemoMode] = useState(false);
  const [file, setFile] = useState(null);
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [reportLoading, setReportLoading] = useState(false);
  const [reportError, setReportError] = useState("");

  const analyzeStore = async (submittedQuestion, useDemo) => {
    setLoading(true);
    setError("");
    setReportError("");
    setResult(null);

    try {
      const response = useDemo
        ? await askDemoStore(submittedQuestion)
        : await askStorePilotWithFile(file, submittedQuestion);
      setResult(response);
    } catch (err) {
      console.error(err);
      setError(err.message || "تعذر الاتصال بالخادم.");
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = () => analyzeStore(question, demoMode || PUBLIC_DEMO_ONLY);

  const handleStartDemo = async () => {
    const initialQuestion = "حلل متجري بالكامل";

    setIsLoggedIn(true);
    setDemoMode(true);
    setFile(null);
    setQuestion(initialQuestion);

    await analyzeStore(initialQuestion, true);
  };

  const handleExitDemo = () => {
    if (PUBLIC_DEMO_ONLY) return;
    setDemoMode(false);
    setQuestion("");
    setResult(null);
    setError("");
    setReportError("");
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
        onLogin={() => setIsLoggedIn(true)}
        onDemo={handleStartDemo}
        demoOnly={PUBLIC_DEMO_ONLY}
      />
    );
  }

  return (
    <div className="app-shell">
      <div className="app-container">
        <Header />

        <StoreCopilot
          file={file}
          setFile={setFile}
          question={question}
          setQuestion={setQuestion}
          onSubmit={handleSubmit}
          onStartDemo={handleStartDemo}
          onExitDemo={handleExitDemo}
          demoMode={demoMode}
          allowFileUpload={!PUBLIC_DEMO_ONLY}
          loading={loading}
          error={error}
        />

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
