import type { ReactNode } from "react";
import { useMutation } from "@tanstack/react-query";
import { authApi } from "@/lib/api/endpoints";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { errorMessage } from "@/components/ui/ErrorState";

export function RenewInvitation({ token }: { token: string }): ReactNode {
  const renew = useMutation({ mutationFn: () => authApi.renewInvitation(token) });

  if (renew.isSuccess) {
    return (
      <Alert tone="success">
        קישור חדש נשלח לכתובת הדוא״ל שאליה הוזמנתם. ההודעה עשויה להגיע תוך כמה דקות — יש
        לפתוח את ההודעה האחרונה שהתקבלה.
      </Alert>
    );
  }

  return (
    <div className="space-y-4">
      <Alert tone="info">
        הקישור הזה כבר אינו פעיל — פג תוקפו או שנשלחה אחריו הזמנה חדשה יותר.
      </Alert>
      {renew.isError && <Alert tone="error">{errorMessage(renew.error)}</Alert>}
      <Button
        className="w-full"
        onClick={() => renew.mutate()}
        disabled={renew.isPending}
      >
        {renew.isPending ? "שולח…" : "שלחו לי קישור חדש"}
      </Button>
    </div>
  );
}
