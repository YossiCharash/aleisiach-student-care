import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { AcceptInvitationPage } from "@/pages/AcceptInvitationPage";
import { createTestQueryClient } from "@/test/renderWithClient";
import { authApi } from "@/lib/api/endpoints";
import { AuthProvider } from "@/lib/auth/AuthContext";
import { getToken } from "@/lib/auth/tokenStorage";
import { ApiError } from "@/lib/api/client";
import type { UserResponse } from "@/lib/api/types";

vi.mock("@/lib/api/endpoints", () => ({
  authApi: {
    invitationStatus: vi.fn(),
    renewInvitation: vi.fn(),
    acceptInvitation: vi.fn(),
  },
}));

const statusMock = vi.mocked(authApi.invitationStatus);
const acceptMock = vi.mocked(authApi.acceptInvitation);
const renewMock = vi.mocked(authApi.renewInvitation);

function renderPage(path = "/accept-invitation?token=abc"): void {
  render(
    <QueryClientProvider client={createTestQueryClient()}>
      <AuthProvider>
        <MemoryRouter initialEntries={[path]}>
          <Routes>
            <Route path="/accept-invitation" element={<AcceptInvitationPage />} />
            <Route path="/" element={<p>מסך ראשי</p>} />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

async function submitForm(): Promise<void> {
  await userEvent.type(await screen.findByLabelText("שם משתמש"), "dana");
  await userEvent.type(screen.getByLabelText("סיסמה"), "long-password");
  await userEvent.type(screen.getByLabelText("אישור סיסמה"), "long-password");
  await userEvent.click(screen.getByRole("button", { name: "הפעלת החשבון וכניסה" }));
}

describe("AcceptInvitationPage", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    localStorage.clear();
    sessionStorage.clear();
  });

  it("signs the user in right after registration", async () => {
    statusMock.mockResolvedValue({ status: "valid" });
    acceptMock.mockResolvedValue({
      token: "session-token",
      institution_name: "עלי שיח",
      user: {
        id: "u1",
        full_name: "דנה",
        email: "dana@example.com",
        username: "dana",
        role: "instructor",
        status: "active",
      } as UserResponse,
    });
    renderPage();
    await submitForm();
    expect(await screen.findByText("מסך ראשי")).toBeInTheDocument();
    expect(getToken()).toBe("session-token");
  });

  it("stays on the form when the username is taken", async () => {
    statusMock.mockResolvedValue({ status: "valid" });
    acceptMock.mockRejectedValue(
      new ApiError(409, "username_already_used", "שם המשתמש כבר תפוס.")
    );
    renderPage();
    await submitForm();
    expect(await screen.findByText("שם המשתמש כבר תפוס.")).toBeInTheDocument();
    expect(getToken()).toBeNull();
  });

  it("shows the registration form for a valid link", async () => {
    statusMock.mockResolvedValue({ status: "valid" });
    renderPage();
    expect(await screen.findByLabelText("שם משתמש")).toBeInTheDocument();
  });

  it("sends a registered user to the login page", async () => {
    statusMock.mockResolvedValue({ status: "already_active" });
    renderPage();
    expect(await screen.findByRole("link", { name: "מעבר לכניסה" })).toHaveAttribute(
      "href",
      "/login"
    );
    expect(screen.queryByLabelText("שם משתמש")).not.toBeInTheDocument();
  });

  it("lets the holder of an expired link request a new one", async () => {
    statusMock.mockResolvedValue({ status: "expired" });
    renewMock.mockResolvedValue(undefined);
    renderPage();
    await userEvent.click(
      await screen.findByRole("button", { name: "שלחו לי קישור חדש" })
    );
    expect(renewMock).toHaveBeenCalledWith("abc");
    expect(await screen.findByText(/קישור חדש נשלח/)).toBeInTheDocument();
  });

  it("falls back to the form when the check itself fails", async () => {
    statusMock.mockRejectedValue(new Error("network"));
    renderPage();
    expect(await screen.findByLabelText("שם משתמש")).toBeInTheDocument();
  });

  it("reports a missing token without calling the server", () => {
    renderPage("/accept-invitation");
    expect(screen.getByText(/קישור ההזמנה חסר או שגוי/)).toBeInTheDocument();
    expect(statusMock).not.toHaveBeenCalled();
  });
});
