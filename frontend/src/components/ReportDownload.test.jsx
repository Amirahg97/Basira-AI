import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import ReportDownload from "./ReportDownload";

describe("merchant report download", () => {
  it("offers the PDF action after a store analysis is available", () => {
    let requested = false;

    render(
      <ReportDownload
        result={{ type: "dashboard", data: {} }}
        onDownload={() => {
          requested = true;
        }}
      />,
    );

    const button = screen.getByText("تحميل التقرير PDF");
    expect(screen.getByText("تقرير أداء متجرك")).toBeInTheDocument();
    fireEvent.click(button);
    expect(requested).toBe(true);
  });

  it("does not offer a report before analysis", () => {
    render(<ReportDownload result={null} onDownload={() => undefined} />);

    expect(screen.queryByText("تحميل التقرير PDF")).not.toBeInTheDocument();
  });

  it("prevents repeat clicks while the document is being prepared", () => {
    render(
      <ReportDownload
        result={{ type: "message", data: {} }}
        loading
        onDownload={() => undefined}
      />,
    );

    const button = screen.getByText("جاري تجهيز التقرير...");
    expect(button.disabled).toBe(true);
  });

  it("shows Arabic feedback if exporting the PDF fails", () => {
    render(
      <ReportDownload
        result={{ type: "dashboard", data: {} }}
        error="تعذر تحميل التقرير. حاولي مرة أخرى."
        onDownload={() => undefined}
      />,
    );

    expect(screen.getByRole("alert")).toHaveTextContent(
      "تعذر تحميل التقرير. حاولي مرة أخرى.",
    );
  });
});
