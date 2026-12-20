import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import type { AccessibleInstitutionsResponse } from "@/lib/api/types";
import { renderWithClient } from "@/test/renderWithClient";
import { InstitutionSwitcher } from "@/components/layout/InstitutionSwitcher";
import { authApi } from "@/lib/api/endpoints";

const useAuth = vi.hoisted(() => vi.fn());
vi.mock("@/lib/auth/AuthContext", () => ({ useAuth }));
vi.mock("@/lib/api/endpoints", () => ({ authApi: { institutions: vi.fn() } }));

const institutionsMock = vi.mocked(authApi.institutions);
const switchInstitution = vi.fn<(id: string) => Promise<void>>();
const adoptInstitution = vi.fn();

const twoInstitutions: AccessibleInstitutionsResponse = {
  active_institution_id: "home",
  institutions: [
    { id: "home", name: "מוסד בית", is_home: true },
    { id: "branch", name: "סניף", is_home: false },
  ],
};

function renderSwitcher(): void {
  renderWithClient(
    <MemoryRouter>
      <InstitutionSwitcher />
    </MemoryRouter>
  );
}

describe("InstitutionSwitcher", () => {
  beforeEach(() => {
    institutionsMock.mockReset();
    switchInstitution.mockReset();
    switchInstitution.mockResolvedValue(undefined);
    adoptInstitution.mockReset();
    useAuth.mockReturnValue({
      activeInstitutionId: "home",
      switchInstitution,
      adoptInstitution,
    });
  });

  it("renders nothing for a manager of a single institution", async () => {
    institutionsMock.mockResolvedValue({
      active_institution_id: "home",
      institutions: [{ id: "home", name: "מוסד בית", is_home: true }],
    });
    renderSwitcher();

    await waitFor(() => expect(institutionsMock).toHaveBeenCalled());
    expect(screen.queryByLabelText("מוסד פעיל")).not.toBeInTheDocument();
  });

  it("switches to the chosen institution", async () => {
    institutionsMock.mockResolvedValue(twoInstitutions);
    renderSwitcher();

    await userEvent.selectOptions(await screen.findByLabelText("מוסד פעיל"), "branch");

    expect(switchInstitution).toHaveBeenCalledWith("branch");
    expect(screen.getByRole("option", { name: "סניף (רשת)" })).toBeInTheDocument();
  });

  it("adopts the server's active institution when it differs", async () => {
    useAuth.mockReturnValue({
      activeInstitutionId: "branch",
      switchInstitution,
      adoptInstitution,
    });
    institutionsMock.mockResolvedValue(twoInstitutions);
    renderSwitcher();

    await waitFor(() =>
      expect(adoptInstitution).toHaveBeenCalledWith(twoInstitutions.institutions[0])
    );
  });
});
