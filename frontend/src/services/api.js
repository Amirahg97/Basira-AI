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

async function submitStoreQuestion(path, formData, fallbackError) {
  let response;

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method: "POST",
      body: formData,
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

export async function askStorePilotWithFile(file, question) {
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
