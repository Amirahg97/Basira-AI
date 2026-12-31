import { BRAND_NAME } from "../branding";

export function resolveApiBaseUrl(environment = import.meta.env) {
  const configuredUrl = String(environment.VITE_API_BASE_URL || "").trim();

  if (configuredUrl) return configuredUrl.replace(/\/+$/, "");

  return environment.DEV === false ? "" : "http://127.0.0.1:8000";
}

const API_BASE_URL = resolveApiBaseUrl();

async function readResponseBody(response) {
  try {
    return await response.json();
  } catch {
    return {};
  }
}

async function submitStoreQuestion(path, formData, fallbackError, token) {
  let response;

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method: "POST",
      body: formData,
      ...(token ? { headers: { Authorization: `Bearer ${token}` } } : {}),
    });
  } catch {
    throw new Error(
      "تعذر الاتصال بخادم " +
        BRAND_NAME +
        ". تأكدي أن الـ Backend يعمل على المنفذ 8000.",
    );
  }

  const data = await readResponseBody(response);

  if (!response.ok) {
    throw new Error(
      data.detail || data.message || fallbackError,
    );
  }

  return data;
}

export async function askStorePilotWithFile(file, question, token) {
  if (!file) {
    throw new Error("ارفعي ملف Excel أولًا.");
  }

  const trimmedQuestion = question.trim();

  if (!trimmedQuestion) {
    throw new Error("اكتبي سؤالك أولًا.");
  }

  const formData = new FormData();
  formData.append("file", file);
  formData.append("question", trimmedQuestion);

  return submitStoreQuestion(
    "/upload/ask",
    formData,
    "تعذر تحليل ملف المتجر.",
    token,
  );
}

export async function askDemoStore(question) {
  const trimmedQuestion = question.trim();

  if (!trimmedQuestion) {
    throw new Error("اكتبي سؤالك أولًا.");
  }

  const formData = new FormData();
  formData.append("question", trimmedQuestion);

  return submitStoreQuestion(
    "/demo/ask",
    formData,
    "تعذر تشغيل المتجر التجريبي.",
  );
}

export async function askDemoIntelligence(question) {
  const response = await fetch(`${API_BASE_URL}/demo/intelligence/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question: question.trim() }),
  });
  const data = await readResponseBody(response);
  if (!response.ok) throw new Error("تعذر تحليل السؤال. حاولي مجددًا.");
  return data;
}

export async function getDemoPredictiveOverview() {
  const response = await fetch(`${API_BASE_URL}/demo/predictive/overview`);
  const data = await readResponseBody(response);
  if (!response.ok) throw new Error("تعذر تحميل التحليل التنبؤي.");
  return data;
}

async function privateRequest(path, token, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    cache: "no-store",
    headers: {
      ...(options.headers || {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });
  const data = await readResponseBody(response);
  if (!response.ok) {
    const error = new Error(typeof data.detail === "string" ? data.detail : "تعذر إتمام العملية.");
    error.status = response.status;
    throw error;
  }
  return data;
}

export function loginPrivate(email, password) {
  return privateRequest("/auth/login", null, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
}

export function logoutPrivate(token) {
  return privateRequest("/auth/logout", token, { method: "POST", body: "" });
}

export function loadPrivateWorkspace(token) {
  return Promise.all([privateRequest("/private/store", token), privateRequest("/private/reports", token),
    privateRequest("/private/snapshots", token)])
    .then(([store, reports, snapshots]) => ({ store, reports: reports.reports, snapshots: snapshots.snapshots }));
}

export function readPrivateReport(token, reportId) {
  return privateRequest(`/private/reports/${encodeURIComponent(reportId)}`, token);
}

export function createPrivateReport(token, snapshotId) {
  return privateRequest("/private/reports", token, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ snapshot_id: snapshotId }),
  });
}

export async function getDemoEvaluation() {
  const response = await fetch(`${API_BASE_URL}/demo/intelligence/evaluation`);
  const data = await readResponseBody(response);
  if (!response.ok) throw new Error("تعذر تحميل تقرير التقييم.");
  return data;
}
