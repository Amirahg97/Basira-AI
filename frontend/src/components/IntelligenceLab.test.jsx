import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import IntelligenceLab from "./IntelligenceLab";
import { askDemoIntelligence } from "../services/api";

vi.mock("../services/api", () => ({ askDemoIntelligence: vi.fn() }));

describe("Basira intelligence lab", () => {
  beforeEach(() => vi.clearAllMocks());
  it("does not fetch until requested, then displays source and fact", async () => {
    askDemoIntelligence.mockResolvedValue({
      status: "grounded", mode: "local_retrieval", retrieval_mode: "hybrid_local", elapsed_ms: 12,
      facts: [{ id: "gross", title: "إجمالي الطلبات", value: 12800, unit: "ر.س" }],
      citations: [{ id: "test-source", title: "مصدر الاختبار", text: "توصية موثقة", source: "knowledge", match: "semantic", source_uri: "backend/app/intelligence/knowledge.py" }],
      trace: ["supervisor", "retrieval", "verify"],
    });
    render(<IntelligenceLab />);
    expect(askDemoIntelligence).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "استرجاع الأدلة" }));
    await screen.findByText("مصدر الاختبار");
    expect(screen.getByText("إجمالي الطلبات")).toBeInTheDocument();
    expect(screen.getByText("التحقق")).toBeInTheDocument();
    expect(screen.getByText("بحث دلالي هجين محلي")).toBeInTheDocument();
    expect(screen.getByText("مطابقة دلالية")).toBeInTheDocument();
  });
  it("shows a recoverable error", async () => {
    askDemoIntelligence.mockRejectedValue(new Error("network"));
    render(<IntelligenceLab />);
    fireEvent.click(screen.getByRole("button", { name: "ما وضع المخزون؟" }));
    await screen.findByRole("alert");
    await waitFor(() => expect(screen.getByRole("button", { name: "استرجاع الأدلة" })).toBeEnabled());
  });
});
