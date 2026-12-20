import { afterEach, describe, expect, it, vi } from "vitest";
import { onInstitutionSwitchedInAnotherTab } from "@/lib/auth/sessionInstitutionStorage";

const KEY = "aleisiach.session.activeInstitution";

function storageChange(
  key: string,
  oldValue: string | null,
  newValue: string | null
): void {
  window.dispatchEvent(new StorageEvent("storage", { key, oldValue, newValue }));
}

describe("onInstitutionSwitchedInAnotherTab", () => {
  const handler = vi.fn();
  let stop: () => void = () => undefined;

  afterEach(() => {
    stop();
    handler.mockReset();
  });

  it("reports a switch made in another tab", () => {
    stop = onInstitutionSwitchedInAnotherTab(handler);
    storageChange(KEY, "home", "branch");
    expect(handler).toHaveBeenCalledOnce();
  });

  it("ignores login, logout and unrelated keys", () => {
    stop = onInstitutionSwitchedInAnotherTab(handler);
    storageChange(KEY, null, "home");
    storageChange(KEY, "home", null);
    storageChange("other", "home", "branch");
    expect(handler).not.toHaveBeenCalled();
  });

  it("stops listening after unsubscribing", () => {
    onInstitutionSwitchedInAnotherTab(handler)();
    storageChange(KEY, "home", "branch");
    expect(handler).not.toHaveBeenCalled();
  });
});
