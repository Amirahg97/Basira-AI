import { describe, expect, it } from "vitest";

import {
  formatPriority,
  formatStructuredValue,
} from "./responseFormatting";

describe("Arabic priority formatting", () => {
  it("translates supported English priority levels", () => {
    expect(formatPriority("Critical")).toBe("حرجة");
    expect(formatPriority("High")).toBe("مرتفعة");
    expect(formatPriority("medium")).toBe("متوسطة");
    expect(formatPriority("Moderate")).toBe("متوسطة");
    expect(formatPriority("LOW")).toBe("منخفضة");
  });

  it("preserves Arabic and unrecognized priority values", () => {
    expect(formatPriority("مرتفعة")).toBe("مرتفعة");
    expect(formatPriority("custom")).toBe("custom");
  });

  it("only localizes strings that belong to a priority field", () => {
    expect(formatStructuredValue("High", "priority")).toBe("مرتفعة");
    expect(formatStructuredValue("High", "title")).toBe("High");
    expect(formatStructuredValue(826, "total_sales")).toBe("826 ريال");
  });
});
