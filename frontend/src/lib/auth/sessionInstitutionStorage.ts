const INSTITUTION_KEY = "aleisiach.session.institution";

export function getStoredInstitutionName(): string | null {
  try {
    return window.localStorage.getItem(INSTITUTION_KEY);
  } catch {
    return null;
  }
}

export function setStoredInstitutionName(name: string | null): void {
  try {
    if (name === null) {
      window.localStorage.removeItem(INSTITUTION_KEY);
      return;
    }
    window.localStorage.setItem(INSTITUTION_KEY, name);
  } catch {
    // Storage unavailable; the in-memory context still holds the name for this tab.
  }
}

export function clearStoredInstitutionName(): void {
  setStoredInstitutionName(null);
}

const ACTIVE_INSTITUTION_KEY = "aleisiach.session.activeInstitution";

export function getStoredActiveInstitutionId(): string | null {
  try {
    return window.localStorage.getItem(ACTIVE_INSTITUTION_KEY);
  } catch {
    return null;
  }
}

export function setStoredActiveInstitutionId(id: string | null): void {
  try {
    if (id === null) {
      window.localStorage.removeItem(ACTIVE_INSTITUTION_KEY);
      return;
    }
    window.localStorage.setItem(ACTIVE_INSTITUTION_KEY, id);
  } catch {
    // Storage unavailable; the in-memory context still holds the id for this tab.
  }
}

export function onInstitutionSwitchedInAnotherTab(handler: () => void): () => void {
  function handleStorage(event: StorageEvent): void {
    const switched = event.oldValue !== null && event.newValue !== null;
    if (event.key === ACTIVE_INSTITUTION_KEY && switched) {
      handler();
    }
  }
  window.addEventListener("storage", handleStorage);
  return () => window.removeEventListener("storage", handleStorage);
}
