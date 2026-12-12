import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { PublicLayout } from "@/layouts/PublicLayout";
import { Alert, Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { ApiError, apiRequest } from "@/lib/api";

export function ForgotPasswordPage() {
  const navigate = useNavigate();
  const [step, setStep] = useState<"request" | "reset">("request");
  const [contact, setContact] = useState("");
  const [otp, setOtp] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [loading, setLoading] = useState(false);

  const handleRequestOtp = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setInfo("");
    setLoading(true);
    try {
      const res = await apiRequest<{ delivery_mode: string }>("/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ contact }),
      });
      setInfo(
        res.data.delivery_mode === "dev_console"
          ? "If an account exists, a development OTP was logged to the backend terminal."
          : "If an account matches that contact, a verification code has been sent.",
      );
      setStep("reset");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Request failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleReset = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await apiRequest("/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({ contact, otp, new_password: newPassword }),
      });
      navigate("/login");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Password reset failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <PublicLayout>
      <div className="mx-auto max-w-md px-4 py-14 sm:px-6">
        <Card>
          <h1 className="text-2xl font-bold tracking-tight">Recover password</h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
            Verify with a one-time OTP. Resetting your password revokes all active sessions.
          </p>

          {error && (
            <div className="mt-4">
              <Alert tone="error">{error}</Alert>
            </div>
          )}
          {info && (
            <div className="mt-4">
              <Alert tone="info">{info}</Alert>
            </div>
          )}

          {step === "request" ? (
            <form onSubmit={handleRequestOtp} className="mt-6 space-y-4">
              <Input
                label="Email or mobile number"
                value={contact}
                onChange={(e) => setContact(e.target.value)}
                placeholder="you@example.com or +919876543210"
                required
              />
              <Button type="submit" loading={loading} className="w-full">
                Send Recovery OTP
              </Button>
            </form>
          ) : (
            <form onSubmit={handleReset} className="mt-6 space-y-4">
              <Input
                label="6-digit OTP"
                inputMode="numeric"
                maxLength={6}
                value={otp}
                onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))}
                required
              />
              <Input
                label="New password"
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="At least 8 chars with letter & number"
                required
              />
              <Button type="submit" loading={loading} className="w-full">
                Reset Password
              </Button>
            </form>
          )}

          <p className="mt-6 text-center text-sm text-slate-600 dark:text-slate-400">
            <Link to="/login" className="font-semibold text-brand-600 hover:underline dark:text-brand-400">
              Back to Login
            </Link>
          </p>
        </Card>
      </div>
    </PublicLayout>
  );
}
