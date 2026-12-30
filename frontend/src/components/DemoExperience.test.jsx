import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import LoginPage from "./LoginPage";
import StoreCopilot from "./StoreCopilot";

function renderCopilot(overrides = {}) {
  return render(
    <StoreCopilot
      file={null}
      setFile={() => undefined}
      question=""
      setQuestion={() => undefined}
      onSubmit={() => undefined}
      onStartDemo={() => undefined}
      onExitDemo={() => undefined}
      demoMode={false}
      loading={false}
      error=""
      {...overrides}
    />,
  );
}

describe("Basira instant demo", () => {
  it("starts a store demo directly from the login screen", () => {
    let started = false;

    render(
      <LoginPage
        onLogin={() => undefined}
        onDemo={() => {
          started = true;
        }}
      />,
    );

    fireEvent.click(screen.getByText("جرب بصيرة"));

    expect(started).toBe(true);
  });

  it("lets an existing visitor start without uploading Excel", () => {
    let started = false;

    renderCopilot({
      onStartDemo: () => {
        started = true;
      },
    });

    fireEvent.click(screen.getByText("جرب بصيرة بدون ملف"));

    expect(started).toBe(true);
  });

  it("replaces the upload box with a clear demo notice", () => {
    renderCopilot({ demoMode: true });

    expect(
      screen.getByText("أنت الآن تستكشف متجرًا تجريبيًا"),
    ).toBeInTheDocument();
    expect(
      screen.queryByText("ارفع ملف بيانات المتجر"),
    ).not.toBeInTheDocument();
  });

  it("allows returning from demo data to a real Excel file", () => {
    let exited = false;

    renderCopilot({
      demoMode: true,
      onExitDemo: () => {
        exited = true;
      },
    });

    fireEvent.click(screen.getByText("استخدام ملف Excel"));

    expect(exited).toBe(true);
  });

  it("does not request credentials in the public demo", () => {
    let started = false;
    render(<LoginPage demoOnly onDemo={() => { started = true; }} />);

    expect(screen.queryByText("البريد الإلكتروني")).not.toBeInTheDocument();
    expect(screen.queryByText("كلمة المرور")).not.toBeInTheDocument();
    fireEvent.click(screen.getByText("جرب بصيرة"));
    expect(started).toBe(true);
  });

  it("does not expose upload controls or a way to exit into upload mode in the public demo", () => {
    renderCopilot({ demoMode: false, allowFileUpload: false });

    expect(screen.getByText("أنت الآن تستكشف متجرًا تجريبيًا")).toBeInTheDocument();
    expect(screen.queryByText("استخدام ملف Excel")).not.toBeInTheDocument();
    expect(screen.queryByText("ارفع ملف بيانات المتجر")).not.toBeInTheDocument();
  });
});
