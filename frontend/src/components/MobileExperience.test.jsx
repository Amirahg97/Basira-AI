import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import Header from "./Header";
import LoginPage from "./LoginPage";
import StoreCopilot from "./StoreCopilot";

describe("Basira mobile and accessibility experience", () => {
  it("uses a responsive branded banner that keeps the approved identity", () => {
    render(<Header />);

    const banner = screen.getByRole("banner");
    expect(banner.className).toBe("basira-header");
    expect(screen.getByText("بصيرة")).toBeInTheDocument();
    expect(screen.getByText("متجرك، برؤية أوضح.")).toBeInTheDocument();
  });

  it("connects login labels to mobile-friendly form controls", () => {
    render(<LoginPage onLogin={() => undefined} />);

    expect(screen.getByText("البريد الإلكتروني").htmlFor).toBe(
      "basira-email",
    );
    expect(screen.getByText("كلمة المرور").htmlFor).toBe(
      "basira-password",
    );
    expect(screen.getByText("تسجيل الدخول").getAttribute("type")).toBe(
      "submit",
    );
  });

  it("makes the upload area usable with touch and keyboard", () => {
    render(
      <StoreCopilot
        file={null}
        setFile={() => undefined}
        question=""
        setQuestion={() => undefined}
        onSubmit={() => undefined}
        loading={false}
        error=""
      />,
    );

    const upload = screen.getByRole("button", {
      name: "اختيار ملف بيانات المتجر",
    });
    expect(upload.tabIndex).toBe(0);
    expect(upload.getAttribute("aria-label")).toBe("اختيار ملف بيانات المتجر");
    fireEvent.keyDown(upload, { key: "Enter" });
    expect(screen.getByText("ماذا تريد أن تعرف عن متجرك؟").htmlFor).toBe(
      "basira-question",
    );
  });
});
