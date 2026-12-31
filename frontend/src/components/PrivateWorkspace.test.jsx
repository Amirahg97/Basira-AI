import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import LoginPage from "./LoginPage";
import PrivateWorkspace from "./PrivateWorkspace";
import { loadPrivateWorkspace } from "../services/api";

vi.mock("../services/api", () => ({ loadPrivateWorkspace: vi.fn(), readPrivateReport: vi.fn(), createPrivateReport: vi.fn() }));

describe("private authentication UI", () => {
  it("passes credentials to server callback, shows failure, and does not fake success", async () => {
    const onLogin = vi.fn().mockRejectedValue(new Error("البريد الإلكتروني أو كلمة المرور غير صحيحة."));
    render(<LoginPage onLogin={onLogin} onDemo={() => {}} />);
    fireEvent.change(screen.getByLabelText("البريد الإلكتروني"), { target: { value: "test@example.com" } });
    fireEvent.change(screen.getByLabelText("كلمة المرور"), { target: { value: "wrong-password" } });
    fireEvent.click(screen.getByRole("button", { name: "تسجيل الدخول" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("غير صحيحة");
    expect(onLogin).toHaveBeenCalledWith("test@example.com", "wrong-password");
    await waitFor(() => expect(screen.getByLabelText("كلمة المرور")).toHaveValue(""));
  });

  it("read-only role does not offer report creation", async () => {
    loadPrivateWorkspace.mockResolvedValue({ store: { name: "متجر تجريبي" }, reports: [{ report_id: "r1", title: "تقرير" }], snapshots: [{ snapshot_id: "s1" }] });
    render(<PrivateWorkspace session={{ access_token: "test", user: { user_id: "u1", email: "viewer@example.com", role: "viewer" } }} onLogout={() => {}} onDemo={() => {}} />);
    fireEvent.click(screen.getByRole("button", { name: "عرض تقارير المتجر المحفوظة" }));
    expect(await screen.findByText("تقرير")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "إنشاء تقرير من اللقطة" })).not.toBeInTheDocument();
  });
});
