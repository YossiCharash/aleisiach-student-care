import { useEffect, useState, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { authApi } from "@/lib/api/endpoints";
import { queryKeys } from "@/lib/api/queryKeys";
import { useAuth } from "@/lib/auth/AuthContext";
import { errorMessage } from "@/components/ui/ErrorState";

export function InstitutionSwitcher(): ReactNode {
  const { activeInstitutionId, switchInstitution, adoptInstitution } = useAuth();
  const navigate = useNavigate();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const query = useQuery({
    queryKey: queryKeys.accessibleInstitutions,
    queryFn: authApi.institutions,
  });

  const serverActive = query.data?.institutions.find(
    (institution) => institution.id === query.data?.active_institution_id
  );

  useEffect(() => {
    if (serverActive !== undefined && serverActive.id !== activeInstitutionId) {
      adoptInstitution(serverActive);
    }
  }, [serverActive, activeInstitutionId, adoptInstitution]);

  if (query.data === undefined || query.data.institutions.length < 2) {
    return null;
  }

  async function handleChange(institutionId: string): Promise<void> {
    setPending(true);
    setError(null);
    try {
      await switchInstitution(institutionId);
      navigate("/students", { replace: true });
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="mb-4">
      <label
        htmlFor="institution-switcher"
        className="mb-1 block text-xs font-medium text-ink-soft"
      >
        מוסד פעיל
      </label>
      <select
        id="institution-switcher"
        value={query.data.active_institution_id ?? ""}
        disabled={pending}
        onChange={(event) => void handleChange(event.target.value)}
        className="h-10 w-full rounded-xl border border-slate-300 bg-white px-3 text-sm disabled:bg-slate-100"
      >
        {query.data.institutions.map((institution) => (
          <option key={institution.id} value={institution.id}>
            {institution.is_home ? institution.name : `${institution.name} (רשת)`}
          </option>
        ))}
      </select>
      {error !== null && <div className="mt-1 text-xs text-rating-red">{error}</div>}
    </div>
  );
}
