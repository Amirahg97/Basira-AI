import { render, screen, fireEvent } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import PredictiveLab from "./PredictiveLab";
import { getDemoPredictiveOverview } from "../services/api";

vi.mock("../services/api", () => ({ getDemoPredictiveOverview: vi.fn() }));
vi.mock("recharts", () => {
  const Container = ({ children }) => <div>{children}</div>;
  return { ResponsiveContainer: Container, ComposedChart: Container, Area: () => null, Line: () => null,
    CartesianGrid: () => null, Tooltip: () => null, XAxis: () => null, YAxis: () => null };
});

describe("Predictive analytics lab", () => {
  beforeEach(() => vi.clearAllMocks());
  it("loads only on request and displays forecast, inventory and anomaly evidence", async () => {
    getDemoPredictiveOverview.mockResolvedValue({
      dataset: { days: 280, rows: 1960, sku_count: 7, start: "2026-01-01", end: "2026-10-07" },
      split: { train: { start: "2026-01-01", end: "2026-07-15", days: 196 } },
      forecast: { model: "ridge", horizon_days: 14, projected_total: 115295.46,
        test_metrics: { wape_pct: 10.7, mae: 845.9 }, baseline_test_metrics: { wape_pct: 19.76 },
        interval_target_pct: 90, interval_test_coverage_pct: 100, recent: [],
        daily: [{ date: "2026-10-08", forecast: 8000, lower: 7000, upper: 9000 }] },
      inventory: { scenarios: 1000, products: [{ sku: "001", name: "قهوة مختصة", stock: 42,
        lead_days: 5, risk: "high", stockout_probability_pct: 99, suggested_reorder_units: 100 }] },
      anomalies: { test_metrics: { precision_pct: 85.71, recall_pct: 100, f1_pct: 92.31, tp: 6, injected_events: 6 },
        alerts: [{ date: "2026-10-06", signal: "returns", return_rate_pct: 33.7 }] },
    });
    render(<PredictiveLab />);
    expect(getDemoPredictiveOverview).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "عرض التوقعات" }));
    expect(await screen.findByText("قهوة مختصة")).toBeInTheDocument();
    expect(screen.getByText("10.7%")).toBeInTheDocument();
    expect(screen.getByText("ارتفاع المرتجعات")).toBeInTheDocument();
    expect(screen.getByText("6/6")).toBeInTheDocument();
    expect(screen.getByText("Ridge Regression")).toBeInTheDocument();
  });
  it("recovers from a failed request", async () => {
    getDemoPredictiveOverview.mockRejectedValue(new Error("offline"));
    render(<PredictiveLab />);
    fireEvent.click(screen.getByRole("button", { name: "عرض التوقعات" }));
    expect(await screen.findByRole("alert")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "عرض التوقعات" })).toBeEnabled();
  });
});
