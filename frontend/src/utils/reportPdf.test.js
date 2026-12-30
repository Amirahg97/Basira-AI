import { describe, expect, it, vi } from "vitest";

import {
  buildReportModel,
  createReportPdf,
  downloadReportPdf,
} from "./reportPdf";

function createCanvasDocument() {
  const paintedText = [];

  const context = new Proxy(
    {
      measureText(text) {
        return { width: Array.from(String(text)).length * 15 };
      },
      fillText(text) {
        paintedText.push(String(text));
      },
    },
    {
      get(target, property) {
        return property in target ? target[property] : () => undefined;
      },
    },
  );

  return {
    paintedText,
    fonts: {
      ready: Promise.resolve(),
      load: async () => [],
    },
    createElement(tag) {
      if (tag !== "canvas") throw new Error("Unexpected element: " + tag);

      return {
        width: 0,
        height: 0,
        getContext: () => context,
        toDataURL: () => "data:image/jpeg;base64,/9j/2Q==",
      };
    },
  };
}

describe("Arabic PDF merchant reports", () => {
  it("builds dashboard indicators and recommendations from supplied facts", () => {
    const model = buildReportModel({
      type: "dashboard",
      data: {
        "العنوان": "تحليل شامل للمتجر",
        "ملخص الطلبات": {
          "الملخص": "يوجد طلب متأخر واحد.",
          "مستوى الخطورة": "مرتفع",
        },
        "ملخص المخزون": {
          "الملخص": "لا توجد بيانات منتجات متاحة للتحليل.",
        },
        dashboard: {
          metrics: {
            total_sales: 1350,
            total_orders: 4,
            completed_orders: 3,
            average_order_value: 337.5,
          },
          inventory: { available: false },
          recommendations: [
            {
              title: "معالجة الطلب المتأخر",
              description: "تواصل مع شركة الشحن اليوم.",
              priority: "high",
            },
          ],
        },
      },
    });

    expect(model.title).toBe("تحليل شامل للمتجر");
    expect(model.metrics.some((metric) => metric.value === "1,350 ريال")).toBe(
      true,
    );
    expect(model.metrics.some((metric) => metric.value === "75%")).toBe(true);
    expect(model.sections.some((section) => section.text.includes("طلب متأخر"))).toBe(
      true,
    );
    expect(model.recommendations[0].priority).toBe("مرتفعة");
    expect(model.recommendations[0].description).toBe(
      "تواصل مع شركة الشحن اليوم.",
    );
    expect(model.metrics.some((metric) => metric.label.includes("المخزون"))).toBe(
      false,
    );
  });

  it("includes processing and unclassified orders in the PDF distribution", () => {
    const model = buildReportModel({
      type: "dashboard",
      data: {
        dashboard: {
          metrics: { total_orders: 26 },
          order_status_counts: {
            completed: 13, pending: 3, processing: 1, delayed: 5,
            cancelled: 1, returned: 1, other: 2,
          },
        },
      },
    });

    expect(model.orderDistribution.map((item) => item.label)).toContain("قيد المعالجة");
    expect(model.orderDistribution.map((item) => item.label)).toContain("أخرى");
    expect(model.orderDistribution.reduce((sum, item) => sum + item.count, 0)).toBe(26);
  });

  it("preserves structured Arabic findings without inventing unavailable metrics", () => {
    const model = buildReportModel({
      type: "message",
      data: {
        title: "فرص تحسين الأداء",
        summary: "أهم الفرص المدعومة ببيانات المتجر.",
        details: {
          1: {
            title: "تنمية العملاء ذوي القيمة العالية",
            supporting_metric: "826 ريال",
            recommended_action: "تواصل مع العميل Ahmed.",
            priority: "Medium",
          },
        },
        recommendations: ["تابع الطلبات المفتوحة."],
      },
    });

    expect(model.title).toBe("فرص تحسين الأداء");
    expect(model.summary).toBe("أهم الفرص المدعومة ببيانات المتجر.");
    expect(model.metrics).toHaveLength(0);
    expect(model.sections[0].title).toBe("تنمية العملاء ذوي القيمة العالية");
    expect(model.sections[0].lines.some((line) => line.includes("متوسطة"))).toBe(
      true,
    );
    expect(model.sections[0].lines.some((line) => line.includes("Ahmed"))).toBe(
      true,
    );
    expect(model.recommendations[0].title).toBe("تابع الطلبات المفتوحة.");
  });

  it("renders the Arabic report and returns a downloadable PDF document", async () => {
    const document = createCanvasDocument();
    const report = await createReportPdf(
      {
        type: "message",
        data: {
          title: "ملخص أداء المتجر",
          summary: "إجمالي المبيعات 826 ريال.",
          recommendations: ["عالج الطلب المتأخر."],
        },
      },
      { document, date: new Date("2026-08-25T12:00:00Z") },
    );
    const contents = new TextDecoder().decode(await report.arrayBuffer());

    expect(report.type).toBe("application/pdf");
    expect(contents.startsWith("%PDF-1.4")).toBe(true);
    expect(contents.includes("/Subtype /Image")).toBe(true);
    expect(contents.includes("startxref")).toBe(true);
    expect(document.paintedText.includes("بصيرة")).toBe(true);
    expect(document.paintedText.includes("إجمالي المبيعات 826 ريال.")).toBe(true);
    expect(document.paintedText.includes("عالج الطلب المتأخر.")).toBe(true);
  });

  it("adds extra pages when recommendations do not fit on one page", async () => {
    const document = createCanvasDocument();
    const report = await createReportPdf(
      {
        type: "message",
        data: {
          title: "تقرير التوصيات",
          summary: "نتائج التحليل.",
          recommendations: Array.from(
            { length: 24 },
            (_, index) => "التوصية رقم " + (index + 1) + ": مراجعة الطلبات الحالية.",
          ),
        },
      },
      { document },
    );
    const contents = new TextDecoder().decode(await report.arrayBuffer());
    const pageCount = Number(contents.match(/\/Count (\d+)/)?.[1] || 0);

    expect(pageCount).toBeGreaterThan(1);
    expect(document.paintedText.some((text) => text.includes("التوصية رقم 24"))).toBe(
      true,
    );
  });

  it("downloads the report as a named PDF without uploading store data", async () => {
    const document = createCanvasDocument();
    const createCanvas = document.createElement.bind(document);
    let selectedFile = null;
    let receivedBlob = null;
    let revokedUrl = null;
    let networkRequested = false;
    const link = {
      style: {},
      click() {
        selectedFile = this.download;
      },
      remove() {},
    };

    document.body = { appendChild() {} };
    document.createElement = (tag) =>
      tag === "a" ? link : createCanvas(tag);

    vi.stubGlobal("URL", {
      createObjectURL(blob) {
        receivedBlob = blob;
        return "blob:basira-report";
      },
      revokeObjectURL(url) {
        revokedUrl = url;
      },
    });
    vi.stubGlobal("setTimeout", (callback) => callback());
    vi.stubGlobal("fetch", () => {
      networkRequested = true;
      throw new Error("The report must stay on the merchant's device.");
    });

    await downloadReportPdf(
      {
        type: "message",
        data: { title: "ملخص المتجر", summary: "إجمالي المبيعات 826 ريال." },
      },
      { document },
    );

    expect(receivedBlob.type).toBe("application/pdf");
    expect(selectedFile.startsWith("تقرير-بصيرة-")).toBe(true);
    expect(selectedFile.endsWith(".pdf")).toBe(true);
    expect(link.href).toBe("blob:basira-report");
    expect(revokedUrl).toBe("blob:basira-report");
    expect(networkRequested).toBe(false);
  });

  it("rejects downloads without a completed analysis", async () => {
    await expect(createReportPdf(null, { document: createCanvasDocument() })).rejects.toThrow(
      "لا توجد نتائج تحليل جاهزة للتصدير.",
    );
  });
});
