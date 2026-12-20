import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { InstitutionSummary, NetworkManagerResponse } from "@/lib/api/types";
import { renderWithClient } from "@/test/renderWithClient";
import { NetworkManagersDialog } from "@/pages/institutions/NetworkManagersDialog";
import { networkManagersApi } from "@/lib/api/endpoints";

vi.mock("@/lib/api/endpoints", () => ({
  networkManagersApi: { list: vi.fn(), setInstitutions: vi.fn() },
}));

const listMock = vi.mocked(networkManagersApi.list);
const saveMock = vi.mocked(networkManagersApi.setInstitutions);

function institution(id: string, name: string): InstitutionSummary {
  return {
    id,
    name,
    is_active: true,
    created_at: "2026-09-01T00:00:00Z",
    contact_name: null,
    contact_phone: null,
    user_count: 1,
    student_count: 0,
    pending_manager_email: null,
  };
}

function manager(institutionIds: string[]): NetworkManagerResponse {
  return {
    user_id: "u1",
    full_name: "נעמה",
    email: "net@example.com",
    home_institution_id: "home",
    home_institution_name: "מוסד בית",
    institution_ids: institutionIds,
  };
}

const institutions = [
  institution("home", "מוסד בית"),
  institution("a", "סניף א"),
  institution("b", "סניף ב"),
  institution("c", "סניף ג"),
];

function renderDialog(): void {
  renderWithClient(
    <NetworkManagersDialog
      open
      onOpenChange={() => undefined}
      institutions={institutions}
    />
  );
}

describe("NetworkManagersDialog", () => {
  beforeEach(() => {
    listMock.mockReset();
    saveMock.mockReset();
  });

  it("picks a manager from the list and grants three institutions at once", async () => {
    listMock.mockResolvedValue([manager([])]);
    saveMock.mockResolvedValue(manager(["a", "b", "c"]));
    renderDialog();

    await userEvent.selectOptions(await screen.findByLabelText("מנהל/ת"), "u1");
    for (const name of ["סניף א", "סניף ב", "סניף ג"]) {
      await userEvent.click(screen.getByRole("checkbox", { name }));
    }
    await userEvent.click(screen.getByRole("button", { name: "שמירה" }));

    expect(saveMock).toHaveBeenCalledWith("u1", ["a", "b", "c"]);
    expect(await screen.findByText("הגישה עודכנה.")).toBeInTheDocument();
  });

  it("shows the home institution as always included", async () => {
    listMock.mockResolvedValue([manager([])]);
    renderDialog();

    await userEvent.selectOptions(await screen.findByLabelText("מנהל/ת"), "u1");

    const home = screen.getByRole("checkbox", { name: /מוסד בית/ });
    expect(home).toBeChecked();
    expect(home).toBeDisabled();
  });

  it("removes one institution and keeps the others when editing", async () => {
    listMock.mockResolvedValue([manager(["a", "b"])]);
    saveMock.mockResolvedValue(manager(["b"]));
    renderDialog();

    await userEvent.click(
      await screen.findByRole("button", { name: "עריכת הגישה של נעמה" })
    );
    await userEvent.click(screen.getByRole("checkbox", { name: "סניף א" }));
    await userEvent.click(screen.getByRole("button", { name: "שמירה" }));

    expect(saveMock).toHaveBeenCalledWith("u1", ["b"]);
  });

  it("cannot save before a manager is chosen", async () => {
    listMock.mockResolvedValue([manager([])]);
    renderDialog();

    expect(await screen.findByRole("button", { name: "שמירה" })).toBeDisabled();
  });
});
