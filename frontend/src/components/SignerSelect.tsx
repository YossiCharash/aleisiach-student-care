import type { ReactNode } from "react";
import type { StaffMember } from "@/lib/api/types";
import { Label } from "@/components/ui/Label";

export function SignerSelect({
  id,
  candidates,
  value,
  currentName = null,
  onChange,
}: {
  id: string;
  candidates: StaffMember[];
  value: string | null;
  currentName?: string | null;
  onChange: (value: string | null) => void;
}): ReactNode {
  const keepsFormerSigner =
    value !== null &&
    currentName !== null &&
    !candidates.some((member) => member.id === value);

  return (
    <div className="max-w-xs">
      <Label htmlFor={id}>חתום על ידי</Label>
      <select
        id={id}
        value={value ?? ""}
        onChange={(event) => onChange(event.target.value || null)}
        className="h-10 w-full rounded-xl border border-slate-300 bg-white px-3 text-sm"
      >
        <option value="">ללא</option>
        {keepsFormerSigner && <option value={value}>{currentName}</option>}
        {candidates.map((member) => (
          <option key={member.id} value={member.id}>
            {member.full_name}
          </option>
        ))}
      </select>
    </div>
  );
}
