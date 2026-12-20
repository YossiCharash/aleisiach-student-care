import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { LoginPage } from "@/pages/LoginPage";
import { ApiError } from "@/lib/api/client";

const login = vi.fn();
vi.mock("@/lib/auth/AuthContext", () => ({ useAuth: () => ({ login }) }));

function renderPage(state?: unknown): void {
  render(
    <MemoryRouter initialEntries={[{ pathname: "/login", state }]}>
      <LoginPage />
    </MemoryRouter>
  );
}

async function submit(): Promise<void> {
  await userEvent.type(screen.getByLabelText("שם משתמש או דוא״ל"), "dana");
  await userEvent.type(screen.getByLabelText("סיסמה"), "wrong-password");
  await userEvent.click(screen.getByRole("button", { name: "כניסה" }));
}

describe("LoginPage", () => {
  beforeEach(() => {
    login.mockReset();
  });

  it("confirms a completed password reset", () => {
    renderPage({ notice: "password-reset" });
    expect(screen.getByText(/הסיסמה הוחלפה/)).toBeInTheDocument();
  });

  it("explains the lockout and recovery when credentials are rejected", async () => {
    login.mockRejectedValue(
      new ApiError(401, "authentication_failed", "שם המשתמש או הסיסמה שגויים.")
    );
    renderPage();
    await submit();
    expect(await screen.findByText(/הכניסה ננעלת לזמן קצר/)).toBeInTheDocument();
  });

  it("does not blame the credentials for other failures", async () => {
    login.mockRejectedValue(new ApiError(500, "internal", "אירעה שגיאה."));
    renderPage();
    await submit();
    expect(await screen.findByText("אירעה שגיאה.")).toBeInTheDocument();
    expect(screen.queryByText(/ננעלת/)).not.toBeInTheDocument();
  });
});
