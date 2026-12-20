import { useState, type FormEvent, type ReactNode } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { authApi } from "@/lib/api/endpoints";
import { AuthLayout } from "@/components/layout/AuthLayout";
import { Button } from "@/components/ui/Button";
import { PasswordInput } from "@/components/ui/PasswordInput";
import { Label } from "@/components/ui/Label";
import { Alert } from "@/components/ui/Alert";
import { errorMessage } from "@/components/ui/ErrorState";
import { LoadingState } from "@/components/ui/Spinner";
import { useLinkStatus } from "@/pages/auth/useLinkStatus";

export function ResetPasswordPage(): ReactNode {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const status = useLinkStatus("password-reset", token, authApi.passwordResetStatus);
  const navigate = useNavigate();
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent): Promise<void> {
    event.preventDefault();
    setError(null);
    if (password !== confirm) {
      setError("הסיסמאות אינן תואמות.");
      return;
    }
    setSubmitting(true);
    try {
      await authApi.confirmPasswordReset(token, password);
      navigate("/login", { replace: true, state: { notice: "password-reset" } });
    } catch (caught) {
      setError(errorMessage(caught, "קישור האיפוס אינו תקף או שפג תוקפו."));
    } finally {
      setSubmitting(false);
    }
  }

  if (status === "checking") {
    return (
      <AuthLayout title="איפוס סיסמה">
        <LoadingState label="בודק את הקישור…" />
      </AuthLayout>
    );
  }

  if (status !== "valid") {
    return (
      <AuthLayout title="איפוס סיסמה">
        <Alert tone="error">
          קישור האיפוס כבר נוצל, פג תוקפו או שגוי. אפשר לבקש קישור חדש.
        </Alert>
        <Button asChild className="mt-4 w-full">
          <Link to="/forgot-password">שליחת קישור חדש</Link>
        </Button>
        <Link
          to="/login"
          className="mt-4 block text-center text-sm text-brand hover:underline"
        >
          חזרה לכניסה
        </Link>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout title="איפוס סיסמה" subtitle="בחרו סיסמה חדשה">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert tone="error">{error}</Alert>}
        <div>
          <Label htmlFor="password">סיסמה חדשה</Label>
          <PasswordInput
            id="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            minLength={8}
            maxLength={128}
            autoComplete="new-password"
            required
            autoFocus
          />
          <p className="mt-1 text-xs text-ink-muted">לפחות 8 תווים.</p>
        </div>
        <div>
          <Label htmlFor="confirm">אישור סיסמה</Label>
          <PasswordInput
            id="confirm"
            value={confirm}
            onChange={(event) => setConfirm(event.target.value)}
            autoComplete="new-password"
            required
          />
        </div>
        <Button type="submit" className="w-full" disabled={submitting}>
          {submitting ? "מאפס…" : "איפוס סיסמה"}
        </Button>
      </form>
    </AuthLayout>
  );
}
