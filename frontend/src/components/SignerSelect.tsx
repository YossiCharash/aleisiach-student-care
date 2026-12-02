import type { ReactNode } from "react";
import type { StaffMember } from "@/lib/api/types";
import { StaffMultiSelect } from "@/components/StaffMultiSelect";
import { withAssigned } from "@/lib/utils/staff";

const LABEL = "חתום על ידי";

export function SignerSelect({
  candidates,
  value,
  current = [],
  onChange,
}: {
  candidates: StaffMember[];
  value: string[];
  current?: StaffMember[];
  onChange: (value: string[]) => void;
}): ReactNode {
  return (
    <div className="max-w-md">
      <span className="mb-1 block text-sm font-medium text-ink">{LABEL}</span>
      <StaffMultiSelect
        label={LABEL}
        candidates={withAssigned(candidates, current)}
        selected={value}
        onChange={onChange}
      />
    </div>
  );
}
