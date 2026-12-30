import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import ErrorBoundary from "./ErrorBoundary";

function BrokenResult() {
  throw new Error("render failure");
}

describe("ErrorBoundary", () => {
  it("shows the Arabic fallback instead of a blank page", () => {
    vi.spyOn(console, "error").mockImplementation(() => {});

    render(
      <ErrorBoundary resetKey="broken">
        <BrokenResult />
      </ErrorBoundary>,
    );

    expect(
      screen.getByRole("alert"),
    ).toHaveTextContent(
      "حدث خطأ أثناء عرض النتيجة. يرجى المحاولة مرة أخرى.",
    );
  });
});
