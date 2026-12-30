import { afterEach, describe, expect, it, vi } from "vitest";

import {
  askDemoStore,
  askStorePilotWithFile,
  resolveApiBaseUrl,
} from "./api";

describe("deployment API routing", () => {
  it("keeps the existing backend address during local development", () => {
    expect(resolveApiBaseUrl({ DEV: true })).toBe("http://127.0.0.1:8000");
  });

  it("uses the same public origin for a deployed frontend and backend", () => {
    expect(resolveApiBaseUrl({ DEV: false })).toBe("");
  });

  it("respects an explicitly configured backend without duplicate slashes", () => {
    expect(
      resolveApiBaseUrl({
        DEV: false,
        VITE_API_BASE_URL: "https://api.basira.example/",
      }),
    ).toBe("https://api.basira.example");
  });
});

describe("askStorePilotWithFile", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("turns a backend error response into a friendly error", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        json: vi.fn().mockResolvedValue({
          detail: "تعذر تحليل الملف.",
        }),
      }),
    );

    await expect(
      askStorePilotWithFile(
        new File(["test"], "store.xlsx"),
        "لخص أداء المتجر.",
      ),
    ).rejects.toThrow("تعذر تحليل الملف.");
  });
  it("turns a network failure into a clear backend message", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new TypeError("Load failed")),
    );

    await expect(
      askStorePilotWithFile(
        new File(["test"], "store.xlsx"),
        "حلل المتجر.",
      ),
    ).rejects.toThrow(
      "تعذر الاتصال بخادم بصيرة. تأكدي أن الـ Backend يعمل على المنفذ 8000.",
    );
  });

});

describe("instant store demo", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("sends the question to the demo endpoint without requiring a file", async () => {
    let requestedUrl;
    let requestedQuestion;

    vi.stubGlobal("fetch", (url, options) => {
      requestedUrl = url;
      requestedQuestion = options.body.get("question");

      return Promise.resolve({
        ok: true,
        json: () => Promise.resolve({ type: "dashboard", data: {} }),
      });
    });

    const result = await askDemoStore("  حلل متجري بالكامل  ");

    expect(requestedUrl).toBe("http://127.0.0.1:8000/demo/ask");
    expect(requestedQuestion).toBe("حلل متجري بالكامل");
    expect(result.type).toBe("dashboard");
  });

  it("rejects an empty demo question before sending a request", async () => {
    await expect(askDemoStore("   ")).rejects.toThrow(
      "اكتبي سؤالك أولًا.",
    );
  });

  it("shows the backend error if demo analysis is unavailable", async () => {
    vi.stubGlobal("fetch", () =>
      Promise.resolve({
        ok: false,
        json: () =>
          Promise.resolve({ detail: "تعذر تشغيل المتجر التجريبي." }),
      }),
    );

    await expect(askDemoStore("حلل المتجر")).rejects.toThrow(
      "تعذر تشغيل المتجر التجريبي.",
    );
  });
});
