import { describe, expect, it } from "vitest";

import {
  formatChartCurrency,
  formatChartNumber,
  normalizeChartNumber,
} from "./chartFormatting";

describe("Basira chart formatting", () => {
  it("preserves comma-separated sales amounts", () => {
    expect(normalizeChartNumber("1,400 ريال")).toBe(1400);
    expect(formatChartCurrency("14,250.5 ريال")).toBe("14,250.5 ريال");
  });

  it("formats values consistently without clipping long separators", () => {
    expect(formatChartNumber(1400)).toBe("1,400");
    expect(formatChartCurrency(466.67)).toBe("466.67 ريال");
  });

  it("handles invalid or missing values safely", () => {
    expect(normalizeChartNumber(undefined)).toBe(0);
    expect(normalizeChartNumber("غير متاح")).toBe(0);
    expect(normalizeChartNumber(Number.NaN)).toBe(0);
  });
});
