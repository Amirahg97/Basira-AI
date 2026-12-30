import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import AIInsight from "./AIInsight";
import RecommendationList from "./RecommendationList";

describe("dashboard factual fallbacks", () => {
  it("uses the structured recommendation as today's priority", () => {
    render(
      <AIInsight
        result={{
          "ملخص الطلبات": {
            "الملخص": "يوجد طلب متأخر واحد.",
          },
          "ملخص المبيعات": {
            "إجمالي المبيعات": "500 ريال",
            "متوسط قيمة الطلب": "250 ريال",
          },
          "ملخص المخزون": {
            "الملخص": "جميع المنتجات لديها مخزون كافٍ.",
            "المنتج الأكثر مبيعًا": "Notebook",
          },
        }}
        dashboard={{
          order_status_counts: { delayed: 1 },
          inventory: { available: true },
          metrics: {
            best_selling_product: { name: "Notebook" },
          },
          recommendations: [
            {
              title: "معالجة الطلبات المتأخرة",
              description: "راجع الطلب المتأخر مع شركة الشحن.",
              priority: "high",
              category: "shipping",
            },
          ],
        }}
      />,
    );

    expect(
      screen.getByText("راجع الطلب المتأخر مع شركة الشحن."),
    ).toBeInTheDocument();
  });

  it("does not invent an inventory warning without product data", () => {
    render(
      <AIInsight
        result={{
          "ملخص الطلبات": { "الملخص": "لا توجد طلبات متأخرة." },
          "ملخص المبيعات": {
            "إجمالي المبيعات": "500 ريال",
            "متوسط قيمة الطلب": "250 ريال",
          },
          "ملخص المخزون": {
            "الملخص": "لا توجد بيانات منتجات متاحة للتحليل.",
            "المنتج الأكثر مبيعًا": "لا توجد بيانات",
          },
        }}
        dashboard={{
          order_status_counts: { delayed: 0 },
          inventory: { available: false },
          metrics: { best_selling_product: null },
          recommendations: [],
        }}
      />,
    );

    expect(
      screen.getByText(
        "لا توجد بيانات منتجات كافية لتحليل أداء المخزون حاليًا.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.queryByText(/المحافظة على توفره/),
    ).not.toBeInTheDocument();
  });

  it("renders structured recommendations without changing the list UI", () => {
    render(
      <RecommendationList
        recommendations={[
          {
            title: "إعادة توفير المنتجات النافدة",
            description: "يوجد منتج نافد من المخزون.",
            priority: "high",
            category: "inventory",
          },
        ]}
      />,
    );

    expect(
      screen.getByText("إعادة توفير المنتجات النافدة"),
    ).toBeInTheDocument();
    expect(
      screen.getByText("يوجد منتج نافد من المخزون."),
    ).toBeInTheDocument();
  });

  it("isolates English product names inside Arabic recommendation text", () => {
    const { container } = render(
      <RecommendationList
        recommendations={[
          {
            title: "مراقبة الاعتماد على المنتج الأعلى مبيعًا",
            description:
              "يمثل المنتج Wireless Mouse حصة كبيرة من الوحدات المباعة.",
            priority: "medium",
            category: "sales",
          },
        ]}
      />,
    );

    const latinSegment = container.querySelector('bdi[dir="ltr"]');
    expect(latinSegment).toHaveTextContent("Wireless Mouse");
    expect(screen.getByText(/حصة كبيرة من الوحدات المباعة/)).toBeInTheDocument();
  });

});
