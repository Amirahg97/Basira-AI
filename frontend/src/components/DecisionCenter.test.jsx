import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import DecisionCenter from "./DecisionCenter";

const plan = { as_of: "2026-10-07", items: [
  { id: "inventory:sku1", title: "توصية المخزون", category: "inventory", priority: "high",
    owner: "المخزون", review_window: "قبل التوريد", limitation: "محاكاة فقط", steps: ["راجعي الرصيد"],
    evidence: {kind: "inventory", risk_pct: 99, stock: 12, expected_lead_demand: 50, gap_units: 45, lead_days: 5, scenarios: 1000} },
  { id: "anomaly:returns", title: "مراجعة المرتجعات", category: "anomaly", priority: "medium",
    owner: "الجودة", review_window: "قبل التفسير", limitation: "إشارة فقط", steps: ["راجعي السجلات"],
    evidence: {kind: "anomaly", signal: "returns", count: 1, alerts: [{date: "2026-10-06",observed_sales: 900,return_rate_pct: 35}]} },
  { id: "forecast:planning", title: "توصية التوقع", category: "forecast", priority: "routine",
    owner: "التخطيط", review_window: "قبل الأفق", limitation: "توقع وليس حقيقة", steps: ["راجعي الفترة"],
    evidence: {kind: "forecast", horizon_days:14, projected_total:10000, change_pct:null,
      wape_pct:10,baseline_wape_pct:20,interval_test_coverage_pct:90} },
] };

describe("Decision center", () => {
  it("shows evidence, links and independent priority and category filters", () => {
    render(<DecisionCenter plan={plan} />);
    expect(screen.getByText("99%")).toBeInTheDocument();
    const stock = screen.getByRole("heading", { name: "توصية المخزون" }).closest("article");
    expect(within(stock).getByRole("link", {name:"عرض التحليل"})).toHaveAttribute("href","#predict-stock");
    fireEvent.change(screen.getByLabelText("الأولوية"), { target:{value:"high"} });
    expect(screen.queryByText("مراجعة المرتجعات")).not.toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("المجال"), {target:{value:"anomaly"}});
    expect(screen.getByText("لا توجد توصيات تطابق الفلاتر الحالية.")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("الأولوية"), {target:{value:"all"}});
    expect(screen.getByText("مراجعة المرتجعات")).toBeInTheDocument();
    expect(screen.getByText("مرتجعات 35%")).toBeInTheDocument();
  });
  it("marks a review locally, hides reviewed items and supports undo", () => {
    render(<DecisionCenter plan={plan} />);
    const review = screen.getByRole("button", { name:"تمت مراجعة: توصية المخزون" });
    fireEvent.click(review);
    expect(screen.getByRole("button",{name:"إلغاء مراجعة: توصية المخزون"})).toHaveAttribute("aria-pressed","true");
    expect(screen.getByRole("progressbar")).toHaveValue(1);
    fireEvent.click(screen.getByLabelText("إخفاء ما تمت مراجعته"));
    expect(screen.queryByText("توصية المخزون")).not.toBeInTheDocument();
    fireEvent.click(screen.getByLabelText("إخفاء ما تمت مراجعته"));
    fireEvent.click(screen.getByRole("button",{name:"إلغاء مراجعة: توصية المخزون"}));
    expect(screen.getByRole("progressbar")).toHaveValue(0);
    expect(screen.getByText(/لا ينفّذ النظام أي إجراء أو شراء/)).toBeInTheDocument();
  });
});
