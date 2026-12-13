import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { PublicLayout } from "@/layouts/PublicLayout";
import { Alert, Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { ApiError, apiRequest, setAuthTokens } from "@/lib/api";
import { useAuth } from "@/contexts/AuthContext";
import type { User } from "@/types/api";

export function LoginPage() {
  const navigate = useNavigate();
  const { setUser } = useAuth();
  const [contact, setContact] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiRequest<{ user: User; access_token?: string; csrf_token?: string }>(
        "/auth/login",
        {
          method: "POST",
          body: JSON.stringify({ contact, password }),
        },
      );
      setAuthTokens({
        accessToken: res.data.access_token ?? null,
        csrfToken: res.data.csrf_token ?? null,
      });
      setUser(res.data.user);
      navigate(res.data.user.onboarding_completed ? "/dashboard" : "/onboarding");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Login failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <PublicLayout>
      <div className="mx-auto max-w-md px-4 py-14 sm:px-6">
        <Card>
          <h1 className="text-2xl font-bold tracking-tight">Welcome back</h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
            Sign in with your email address or mobile number.
          </p>

          {error && (
            <div className="mt-4">
              <Alert tone="error">{error}</Alert>
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <Input
              label="Email or mobile number"
              value={contact}
              onChange={(e) => setContact(e.target.value)}
              placeholder="you@example.com or +919876543210"
              required
            />
            <Input
              label="Password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your password"
              required
            />
            <div className="flex justify-end">
              <Link
                to="/forgot-password"
                className="text-xs font-medium text-brand-600 hover:underline dark:text-brand-400"
              >
                Forgot password?
              </Link>
            </div>
            <Button type="submit" loading={loading} className="w-full">
              Login
            </Button>
          </form>

          <p className="mt-6 text-center text-sm text-slate-600 dark:text-slate-400">
            New to SocialP?{" "}
            <Link to="/signup" className="font-semibold text-brand-600 hover:underline dark:text-brand-400">
              Create an account
            </Link>
          </p>
        </Card>
      </div>
    </PublicLayout>
  );
}
