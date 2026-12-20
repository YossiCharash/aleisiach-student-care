import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { ResetPasswordPage } from "@/pages/ResetPasswordPage";
import { createTestQueryClient } from "@/test/renderWithClient";
import { authApi } from "@/lib/api/endpoints";

vi.mock("@/lib/api/endpoints", () => ({
  authApi: { passwordResetStatus: vi.fn(), confirmPasswordReset: vi.fn() },
}));

const statusMock = vi.mocked(authApi.passwordResetStatus);

function renderPage(): void {
  render(
    <QueryClientProvider client={createTestQueryClient()}>
      <MemoryRouter initialEntries={["/reset-password?token=abc"]}>
        <ResetPasswordPage />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("ResetPasswordPage", () => {
  beforeEach(() => vi.resetAllMocks());

  it("shows the form for a valid link", async () => {
    statusMock.mockResolvedValue({ status: "valid" });
    renderPage();
    expect(await screen.findByLabelText("סיסמה חדשה")).toBeInTheDocument();
  });

  it("offers a new link when the old one is spent", async () => {
    statusMock.mockResolvedValue({ status: "expired" });
    renderPage();
    expect(await screen.findByRole("link", { name: "שליחת קישור חדש" })).toHaveAttribute(
      "href",
      "/forgot-password"
    );
  });
});
