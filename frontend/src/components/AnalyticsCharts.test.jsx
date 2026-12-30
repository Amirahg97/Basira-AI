import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import OrdersChart from "./OrdersChart";
import SalesChart from "./SalesChart";

describe("Basira analytics charts", () => {
  it("presents formatted sales metrics in clear chart highlights", () => {
    render(
      <SalesChart
        result={{
          "ملخص المبيعات": {
            "إجمالي المبيعات": "1,400 ريال",
            "متوسط قيمة الطلب": "450 ريال",
          },
          dashboard: {
            metrics: {
              total_sales: 1400,
              average_order_value: 450,
            },
          },
        }}
      />,
    );

    expect(screen.getByText("تحليل المبيعات")).toBeInTheDocument();
    expect(screen.getByText("1,400 ريال")).toBeInTheDocument();
    expect(screen.getByText("450 ريال")).toBeInTheDocument();
  });

  it("parses formatted legacy sales values without losing thousands", () => {
    render(
      <SalesChart
        result={{
          "ملخص المبيعات": {
            "إجمالي المبيعات": "1,400 ريال",
            "متوسط قيمة الطلب": "466.67 ريال",
          },
        }}
      />,
    );

    expect(screen.getByText("1,400 ريال")).toBeInTheDocument();
    expect(screen.getByText("466.67 ريال")).toBeInTheDocument();
  });

  it("only lists order statuses that exist in the uploaded data", () => {
    render(<OrdersChart counts={{ completed: 2, pending: 1 }} />);

    expect(screen.getByText("3")).toBeInTheDocument();
    expect(screen.getByText("مكتمل")).toBeInTheDocument();
    expect(screen.getByText("قيد الانتظار")).toBeInTheDocument();
    expect(screen.queryByText("متأخر")).not.toBeInTheDocument();
  });

  it("includes processing and other order statuses in the distribution", () => {
    render(
      <OrdersChart
        counts={{ completed: 13, pending: 3, processing: 1, delayed: 5, cancelled: 1, returned: 1, other: 2 }}
      />,
    );

    expect(screen.getByText("26")).toBeInTheDocument();
    expect(screen.getByText("قيد المعالجة")).toBeInTheDocument();
    expect(screen.getByText("أخرى")).toBeInTheDocument();
  });

  it("shows a clear empty state when no orders are available", () => {
    render(<OrdersChart counts={{}} />);

    expect(
      screen.getByText("لا توجد طلبات مسجلة حتى الآن."),
    ).toBeInTheDocument();
  });
});
