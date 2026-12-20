import { useState, type FormEvent, type ReactNode } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Pencil } from "lucide-react";
import { networkManagersApi } from "@/lib/api/endpoints";
import { queryKeys } from "@/lib/api/queryKeys";
import type { InstitutionSummary, NetworkManagerResponse } from "@/lib/api/types";
import { toggled } from "@/lib/utils/arrays";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/Dialog";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Label } from "@/components/ui/Label";
import { LoadingState } from "@/components/ui/Spinner";
import { ErrorState, errorMessage } from "@/components/ui/ErrorState";

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  institutions: InstitutionSummary[];
}

export function NetworkManagersDialog({
  open,
  onOpenChange,
  institutions,
}: Props): ReactNode {
  const queryClient = useQueryClient();
  const query = useQuery({
    queryKey: queryKeys.networkManagers,
    queryFn: networkManagersApi.list,
    enabled: open,
  });
  const managers = query.data ?? [];
  const [managerId, setManagerId] = useState("");
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const manager = managers.find((item) => item.user_id === managerId);

  const save = useMutation({
    mutationFn: () => networkManagersApi.setInstitutions(managerId, selectedIds),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: queryKeys.networkManagers }),
  });

  function selectManager(userId: string): void {
    const chosen = managers.find((item) => item.user_id === userId);
    setManagerId(userId);
    setSelectedIds(chosen?.institution_ids ?? []);
    save.reset();
  }

  function toggleInstitution(institutionId: string, checked: boolean): void {
    setSelectedIds(toggled(selectedIds, institutionId, checked));
    save.reset();
  }

  function handleSubmit(event: FormEvent): void {
    event.preventDefault();
    save.mutate();
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>מנהלי רשת</DialogTitle>
          <DialogDescription>
            בחרו מנהל/ת וסמנו את כל המוסדות שתהיה אליהם גישת ניהול מלאה, בנוסף למוסד הבית.
          </DialogDescription>
        </DialogHeader>

        {query.isLoading && <LoadingState />}
        {query.isError && <ErrorState error={query.error} />}
        {query.data && (
          <div className="space-y-4">
            <CurrentNetworkManagers
              managers={managers}
              institutions={institutions}
              onEdit={selectManager}
            />
            <form
              onSubmit={handleSubmit}
              className="space-y-4 border-t border-slate-100 pt-4"
            >
              <div>
                <Label htmlFor="network-manager">מנהל/ת</Label>
                <ManagerSelect
                  managers={managers}
                  institutions={institutions}
                  value={managerId}
                  onChange={selectManager}
                />
              </div>

              {manager && (
                <InstitutionChecklist
                  institutions={institutions}
                  homeId={manager.home_institution_id}
                  selectedIds={selectedIds}
                  onToggle={toggleInstitution}
                />
              )}

              {save.isError && <Alert tone="error">{errorMessage(save.error)}</Alert>}
              {save.isSuccess && <Alert tone="success">הגישה עודכנה.</Alert>}

              <div className="flex justify-start gap-2">
                <Button type="submit" disabled={!manager || save.isPending}>
                  {save.isPending ? "שומר…" : "שמירה"}
                </Button>
                <Button type="button" variant="ghost" onClick={() => onOpenChange(false)}>
                  סגירה
                </Button>
              </div>
            </form>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}

function ManagerSelect({
  managers,
  institutions,
  value,
  onChange,
}: {
  managers: NetworkManagerResponse[];
  institutions: InstitutionSummary[];
  value: string;
  onChange: (userId: string) => void;
}): ReactNode {
  const groups = institutions
    .map((institution) => ({
      institution,
      members: managers.filter((item) => item.home_institution_id === institution.id),
    }))
    .filter((group) => group.members.length > 0);

  return (
    <select
      id="network-manager"
      value={value}
      onChange={(event) => onChange(event.target.value)}
      className="h-10 w-full rounded-xl border border-slate-300 bg-white px-3 text-sm"
    >
      <option value="">— בחירת מנהל/ת —</option>
      {groups.map(({ institution, members }) => (
        <optgroup key={institution.id} label={institution.name}>
          {members.map((member) => (
            <option key={member.user_id} value={member.user_id}>
              {member.full_name} ({member.email})
            </option>
          ))}
        </optgroup>
      ))}
    </select>
  );
}

function InstitutionChecklist({
  institutions,
  homeId,
  selectedIds,
  onToggle,
}: {
  institutions: InstitutionSummary[];
  homeId: string;
  selectedIds: string[];
  onToggle: (institutionId: string, checked: boolean) => void;
}): ReactNode {
  return (
    <fieldset>
      <legend className="mb-1 text-sm font-semibold text-ink">
        מוסדות ברשת ({selectedIds.length + 1})
      </legend>
      <div className="max-h-60 divide-y divide-slate-100 overflow-y-auto rounded-card border border-slate-200">
        {institutions.map((institution) => {
          const isHome = institution.id === homeId;
          return (
            <label
              key={institution.id}
              className="flex items-center gap-2 px-3 py-2 text-sm text-ink"
            >
              <input
                type="checkbox"
                checked={isHome || selectedIds.includes(institution.id)}
                disabled={isHome}
                onChange={(event) => onToggle(institution.id, event.target.checked)}
                className="h-4 w-4 accent-brand"
              />
              {institution.name}
              {isHome && <span className="text-xs text-ink-muted">מוסד הבית</span>}
              {!institution.is_active && (
                <span className="text-xs text-ink-muted">מושבת</span>
              )}
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

function CurrentNetworkManagers({
  managers,
  institutions,
  onEdit,
}: {
  managers: NetworkManagerResponse[];
  institutions: InstitutionSummary[];
  onEdit: (userId: string) => void;
}): ReactNode {
  const current = managers.filter((item) => item.institution_ids.length > 0);
  if (current.length === 0) {
    return <p className="text-sm text-ink-muted">עדיין אין מנהלי רשת.</p>;
  }

  function namesOf(manager: NetworkManagerResponse): string {
    const granted = institutions
      .filter((item) => manager.institution_ids.includes(item.id))
      .map((item) => item.name);
    return [manager.home_institution_name, ...granted].join(" · ");
  }

  return (
    <ul className="max-h-48 divide-y divide-slate-100 overflow-y-auto rounded-card border border-slate-200">
      {current.map((manager) => (
        <li
          key={manager.user_id}
          className="flex items-center justify-between gap-3 px-3 py-2"
        >
          <div className="min-w-0">
            <div className="text-sm font-semibold text-ink">{manager.full_name}</div>
            <div className="text-xs text-ink-muted">{namesOf(manager)}</div>
          </div>
          <Button
            variant="ghost"
            size="icon"
            title={`עריכת הגישה של ${manager.full_name}`}
            onClick={() => onEdit(manager.user_id)}
          >
            <Pencil className="h-4 w-4" />
          </Button>
        </li>
      ))}
    </ul>
  );
}
