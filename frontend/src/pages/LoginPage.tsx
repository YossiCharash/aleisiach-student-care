import { useState, type FormEvent, type ReactNode } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ApiError } from "@/lib/api/client";
import { useAuth } from "@/lib/auth/AuthContext";
import { AuthLayout } from "@/components/layout/AuthLayout";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { PasswordInput } from "@/components/ui/PasswordInput";
import { Label } from "@/components/ui/Label";
import { Alert } from "@/components/ui/Alert";
import { errorMessage } from "@/components/ui/ErrorState";
import { homePath } from "@/lib/auth/homePath";

interface LoginLocationState {
  from?: string;
  notice?: "password-reset";
}

const notices = {
  "password-reset": "הסיסמה הוחלפה. אפשר להיכנס עם הסיסמה החדשה.",
} as const;

export function LoginPage(): ReactNode {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const state = location.state as LoginLocationState | null;
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [rejected, setRejected] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent): Promise<void> {
    event.preventDefault();
    setError(null);
    setRejected(false);
    setSubmitting(true);
    try {
      const user = await login(username, password);
      const from = state?.from;
      const fallback = homePath(user);
      const target =
        from && from.startsWith("/") && !from.startsWith("//") ? from : fallback;
      navigate(target, { replace: true });
    } catch (caught) {
      setRejected(caught instanceof ApiError && caught.status === 401);
      setError(errorMessage(caught, "שם המשתמש או הסיסמה שגויים."));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout title="כניסה למערכת" subtitle="הזינו שם משתמש או דוא״ל, וסיסמה">
      <form onSubmit={handleSubmit} className="space-y-4">
        {state?.notice && !error && <Alert tone="success">{notices[state.notice]}</Alert>}
        {error && (
          <Alert tone="error">
            {error}
            {rejected && (
              <ul className="mt-2 list-disc space-y-1 ps-4 text-xs">
                <li>אחרי כמה ניסיונות שגויים הכניסה ננעלת לזמן קצר.</li>
                <li>אם הדוא״ל רשום בכמה מוסדות, יש להיכנס עם שם המשתמש.</li>
                <li>לא זוכרים? לחצו על ״שכחתי סיסמה״ — שם המשתמש יופיע בהודעה שתישלח.</li>
              </ul>
            )}
          </Alert>
        )}
        <div>
          <Label htmlFor="username">שם משתמש או דוא״ל</Label>
          <Input
            id="username"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            autoComplete="username"
            required
            autoFocus
          />
        </div>
        <div>
          <Label htmlFor="password">סיסמה</Label>
          <PasswordInput
            id="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="current-password"
            required
          />
        </div>
        <Button type="submit" className="w-full" disabled={submitting}>
          {submitting ? "מתחבר…" : "כניסה"}
        </Button>
        <div className="text-center text-sm">
          <Link to="/forgot-password" className="text-brand hover:underline">
            שכחתי סיסמה
          </Link>
        </div>
      </form>
    </AuthLayout>
  );
}
