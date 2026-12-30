import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import AIResponse from "./AIResponse";
import ErrorBoundary from "./ErrorBoundary";
import { normalizeMessageResponse } from "../utils/responseFormatting";

function Result({ response }) {
  return (
    <ErrorBoundary resetKey={response}>
      <AIResponse data={normalizeMessageResponse(response)} />
    </ErrorBoundary>
  );
}

describe("AIResponse compatibility", () => {
  it("renders the Arabic store summary with nested analysis", () => {
    const response = {
      type: "message",
      data: {
        title: "ملخص أداء المتجر",
        category: "summary",
        summary: "أداء المتجر متوسط.",
        details: {
          "صحة المتجر": {
            health_score: 68,
            reasons: ["نسبة الطلبات المتأخرة 25%."],
            score_components: { delayed_penalty: 18.75 },
          },
          "أهم المخاطر": [
            {
              title: "ارتفاع الطلبات المتأخرة",
              supporting_metric: "25%",
            },
          ],
        },
      },
    };

    render(<Result response={response} />);

    expect(screen.getByText("ملخص أداء المتجر")).toBeInTheDocument();
    expect(screen.getByText("أداء المتجر متوسط.")).toBeInTheDocument();
    expect(screen.getByText("68")).toBeInTheDocument();
    expect(screen.getByText("18.75")).toBeInTheDocument();
  });

  it("renders a plain string message", () => {
    render(
      <Result
        response={{ type: "message", message: "تم تحليل الملف بنجاح." }}
      />,
    );

    expect(screen.getByText("تم تحليل الملف بنجاح.")).toBeInTheDocument();
  });

  it("shows the Arabic brand in legacy backend titles", () => {
    render(
      <Result
        response={{
          type: "message",
          data: {
            title: "رد StorePilot AI",
            summary: "تحليل StorePilot AI جاهز.",
          },
        }}
      />,
    );

    expect(screen.getByText("رد بصيرة")).toBeInTheDocument();
    expect(screen.getByText("تحليل بصيرة جاهز.")).toBeInTheDocument();
    expect(screen.queryByText(/StorePilot AI/)).not.toBeInTheDocument();
  });

  it("renders the structured message shape", () => {
    render(
      <Result
        response={{
          type: "message",
          message: "ملخص منظم",
          data: {
            metrics: { total_orders: 8 },
            health: { health_status: "Moderate" },
            risks: [],
            opportunities: [{ title: "فرصة نمو" }],
          },
        }}
      />,
    );

    expect(screen.getByText("ملخص منظم")).toBeInTheDocument();
    expect(screen.getByText("8")).toBeInTheDocument();
    expect(screen.getByText("فرصة نمو")).toBeInTheDocument();
  });

  it("handles empty data and missing optional fields", () => {
    const { rerender } = render(
      <Result response={{ type: "message", data: {} }} />,
    );

    expect(screen.getByText("لا توجد نتائج متاحة.")).toBeInTheDocument();

    rerender(
      <Result
        response={{
          type: "message",
          data: { title: "نتيجة جزئية", summary: null },
        }}
      />,
    );
    expect(screen.getByText("نتيجة جزئية")).toBeInTheDocument();
  });

  it("renders unexpected object values instead of passing them to JSX", () => {
    render(
      <Result
        response={{
          type: "message",
          data: {
            title: "قيم متداخلة",
            summary: { unexpected: true },
            details: {
              arbitrary: { deeply: { nested: { value: "آمن" } } },
            },
            recommendations: { not: "an array" },
          },
        }}
      />,
    );

    expect(
      screen.getAllByText((_, element) =>
        element?.textContent?.includes('"unexpected": true'),
      ).length,
    ).toBeGreaterThan(0);
    expect(screen.getByText("آمن")).toBeInTheDocument();
  });

  it("hides empty sections and deduplicates recommendations", () => {
    const repeated =
      "مراجعة الطلبات المتأخرة والتواصل مع العملاء اليوم.";
    render(
      <Result
        response={{
          type: "message",
          data: {
            title: "نتيجة",
            summary: "ملخص",
            details: {
              "الأولويات": [repeated],
              "قسم فارغ": [],
              "كائن فارغ": {},
            },
            recommendations: [repeated, repeated],
          },
        }}
      />,
    );

    expect(screen.queryByText("قسم فارغ")).not.toBeInTheDocument();
    expect(screen.queryByText("كائن فارغ")).not.toBeInTheDocument();
    expect(screen.getAllByText(repeated)).toHaveLength(1);
    expect(screen.queryByText("التوصيات")).not.toBeInTheDocument();
  });

  it("formats structured currency, percentages, and counts", () => {
    render(
      <Result
        response={{
          type: "message",
          message: "المؤشرات",
          data: {
            metrics: {
              total_sales: 6840,
              completion_rate: 50,
              average_order_value: 855.5,
              total_orders: 8,
            },
          },
        }}
      />,
    );

    expect(screen.getByText("6,840 ريال")).toBeInTheDocument();
    expect(screen.getByText("50%")).toBeInTheDocument();
    expect(screen.getByText("855.5 ريال")).toBeInTheDocument();
    expect(screen.getByText("8")).toBeInTheDocument();
  });

  it("renders findings with Arabic priority badges and clear actions", () => {
    render(
      <Result
        response={{
          type: "message",
          data: {
            title: "فرص تحسين الأداء",
            summary: "أهم فرص مدعومة بالبيانات.",
            details: {
              1: {
                title: "تسريع تحويل الطلبات المفتوحة",
                observation: "توجد طلبات تحتاج إلى متابعة.",
                supporting_metric: "33.33% من الطلبات",
                recommended_action: "ترتيب الطلبات حسب القيمة والعمر.",
                priority: "High",
              },
              2: {
                title: "تنمية العملاء ذوي القيمة العالية",
                priority: "medium",
              },
              3: {
                title: "معالجة الخطر العاجل",
                priority: "Critical",
              },
              4: {
                title: "متابعة فرص النمو المستقبلية",
                priority: "Low",
              },
            },
          },
        }}
      />,
    );

    expect(
      screen.getByText("تسريع تحويل الطلبات المفتوحة"),
    ).toBeInTheDocument();
    expect(screen.getAllByText("الأولوية")).toHaveLength(4);
    expect(screen.getByText("مرتفعة")).toBeInTheDocument();
    expect(screen.getByText("متوسطة")).toBeInTheDocument();
    expect(screen.getByText("حرجة")).toBeInTheDocument();
    expect(screen.getByText("منخفضة")).toBeInTheDocument();
    expect(screen.getByText("الإجراء المقترح")).toBeInTheDocument();
    expect(
      screen.getByText("ترتيب الطلبات حسب القيمة والعمر."),
    ).toBeInTheDocument();
    expect(screen.queryByText("High")).not.toBeInTheDocument();
  });

  it("translates priority values inside nested structured details", () => {
    render(
      <Result
        response={{
          type: "message",
          data: {
            title: "تحليل المخاطر",
            summary: "مراجعة الحالات الحالية.",
            details: {
              "أهم المخاطر": [
                { title: "متابعة الشحن", priority: "MEDIUM" },
                { title: "فرصة التحسين", priority: "low" },
              ],
            },
          },
        }}
      />,
    );

    expect(screen.getByText("متوسطة")).toBeInTheDocument();
    expect(screen.getByText("منخفضة")).toBeInTheDocument();
    expect(screen.queryByText("MEDIUM")).not.toBeInTheDocument();
  });
});
