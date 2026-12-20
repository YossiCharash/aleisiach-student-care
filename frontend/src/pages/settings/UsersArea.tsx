import { useState, type ReactNode } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { MailPlus, Pencil, UserPlus } from "lucide-react";
import { usersApi } from "@/lib/api/endpoints";
import { queryKeys } from "@/lib/api/queryKeys";
import type { UserResponse } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/AuthContext";
import { roleLabels, userStatusLabels } from "@/lib/utils/hebrew";
import { Card, CardContent } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { LoadingState } from "@/components/ui/Spinner";
import { EmptyState, ErrorState, errorMessage } from "@/components/ui/ErrorState";
import { InviteUserDialog } from "@/pages/settings/InviteUserDialog";
import { EditUserDialog } from "@/pages/settings/EditUserDialog";
import { HelpButton } from "@/components/help/HelpButton";

export function UsersArea(): ReactNode {
  const [inviteOpen, setInviteOpen] = useState(false);
  const query = useQuery({ queryKey: queryKeys.users, queryFn: usersApi.list });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-extrabold text-ink">משתמשים</h1>
        <div className="flex items-center gap-2">
          <HelpButton topic="users" />
          <Button onClick={() => setInviteOpen(true)}>
            <UserPlus className="h-4 w-4" />
            הזמנת משתמש
          </Button>
        </div>
      </div>

      {query.isLoading && <LoadingState />}
      {query.isError && <ErrorState error={query.error} />}
      {query.data && <UsersTable users={query.data} />}

      <InviteUserDialog open={inviteOpen} onOpenChange={setInviteOpen} />
    </div>
  );
}

function UsersTable({ users }: { users: UserResponse[] }): ReactNode {
  if (users.length === 0) {
    return <EmptyState>אין משתמשים.</EmptyState>;
  }

  return (
    <Card>
      <CardContent className="p-0">
        <table className="w-full text-start text-sm">
          <thead className="border-b border-slate-200 bg-slate-50 text-xs tracking-wide text-ink-muted">
            <tr>
              <th className="px-4 py-3 text-start font-semibold">שם</th>
              <th className="px-4 py-3 text-start font-semibold">דוא״ל</th>
              <th className="px-4 py-3 text-start font-semibold">תפקיד</th>
              <th className="px-4 py-3 text-start font-semibold">סטטוס</th>
              <th className="px-4 py-3 text-start font-semibold">פעולות</th>
            </tr>
          </thead>
          <tbody>
            {users.map((user) => (
              <UserRow key={user.id} user={user} />
            ))}
          </tbody>
        </table>
      </CardContent>
    </Card>
  );
}

const statusTone = {
  active: "green",
  invited: "yellow",
  disabled: "neutral",
} as const;

function UserRow({ user }: { user: UserResponse }): ReactNode {
  const queryClient = useQueryClient();
  const { user: currentUser, activeInstitutionId } = useAuth();
  const [editOpen, setEditOpen] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [feedbackError, setFeedbackError] = useState<string | null>(null);
  const isSelf = currentUser?.id === user.id;
  const isVisiting =
    activeInstitutionId != null && user.institution_id !== activeInstitutionId;

  const mutation = useMutation({
    mutationFn: () =>
      user.status === "disabled" ? usersApi.enable(user.id) : usersApi.disable(user.id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: queryKeys.users }),
  });

  const resend = useMutation({
    mutationFn: () => usersApi.resendInvitation(user.id),
    onSuccess: () => {
      setFeedbackError(null);
      setFeedback("קישור התחברות חדש נשלח בדוא״ל.");
    },
    onError: (caught: unknown) => {
      setFeedback(null);
      setFeedbackError(errorMessage(caught));
    },
  });

  return (
    <tr className="border-b border-slate-100 transition-colors last:border-0 hover:bg-slate-50/70">
      <td className="px-4 py-3 font-medium text-ink">{user.full_name}</td>
      <td className="px-4 py-3 text-ink-muted">{user.email}</td>
      <td className="px-4 py-3 text-ink-muted">
        {isVisiting ? "מנהל רשת" : roleLabels[user.role]}
      </td>
      <td className="px-4 py-3">
        <Badge tone={statusTone[user.status]}>{userStatusLabels[user.status]}</Badge>
      </td>
      <td className="px-4 py-3">
        {isVisiting ? (
          <span className="text-xs text-ink-soft">מנוהל על ידי מנהל המערכת</span>
        ) : (
          <UserActions
            user={user}
            isSelf={isSelf}
            onEdit={() => setEditOpen(true)}
            onResend={() => resend.mutate()}
            resendPending={resend.isPending}
            onToggle={() => mutation.mutate()}
            togglePending={mutation.isPending}
          />
        )}
        {feedback !== null && (
          <div className="mt-1 text-xs text-rating-green">{feedback}</div>
        )}
        {feedbackError !== null && (
          <div className="mt-1 text-xs text-rating-red">{feedbackError}</div>
        )}
        {!isVisiting && (
          <EditUserDialog
            user={user}
            isSelf={isSelf}
            open={editOpen}
            onOpenChange={setEditOpen}
          />
        )}
      </td>
    </tr>
  );
}

interface UserActionsProps {
  user: UserResponse;
  isSelf: boolean;
  onEdit: () => void;
  onResend: () => void;
  resendPending: boolean;
  onToggle: () => void;
  togglePending: boolean;
}

function UserActions({
  user,
  isSelf,
  onEdit,
  onResend,
  resendPending,
  onToggle,
  togglePending,
}: UserActionsProps): ReactNode {
  return (
    <div className="flex items-center gap-2">
      <Button variant="outline" size="sm" onClick={onEdit}>
        <Pencil className="h-4 w-4" />
        עריכה
      </Button>
      {user.status === "invited" && (
        <Button variant="outline" size="sm" onClick={onResend} disabled={resendPending}>
          <MailPlus className="h-4 w-4" />
          שליחת קישור התחברות
        </Button>
      )}
      {!isSelf && (
        <Button variant="outline" size="sm" onClick={onToggle} disabled={togglePending}>
          {user.status === "disabled" ? "הפעלה" : "השבתה"}
        </Button>
      )}
    </div>
  );
}
