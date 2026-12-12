import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { PublicLayout } from "@/layouts/PublicLayout";
import { Alert, Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { ApiError, apiRequest, setAuthTokens } from "@/lib/api";
import { useAuth } from "@/contexts/AuthContext";
import type { User } from "@/types/api";

export function SignUpPage() {
  const navigate = useNavigate();
  const { setUser } = useAuth();

  const [step, setStep] = useState<"register" | "verify">("register");
  const [channel, setChannel] = useState<"email" | "mobile">("email");
  const [name, setName] = useState("");
  const [contact, setContact] = useState("");
  const [password, setPassword] = useState("");
  const [otp, setOtp] = useState("");
  const [deliveryMode, setDeliveryMode] = useState<string>("");
  const [normalizedContact, setNormalizedContact] = useState<string>("");
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [loading, setLoading] = useState(false);

  const handleRegister = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setInfo("");
    setLoading(true);
    try {
      const res = await apiRequest<{
        contact: string;
        delivery_mode: string;
        delivery_detail: string;
      }>("/auth/register", {
        method: "POST",
        body: JSON.stringify({ name, channel, contact, password }),
      });
      setNormalizedContact(res.data.contact);
      setDeliveryMode(res.data.delivery_mode);
      setInfo(
        res.data.delivery_mode === "dev_console"
          ? "Development mode active: check the backend server terminal logs for your 6-digit verification OTP."
          : `We sent a 6-digit verification code to ${res.data.contact}.`,
      );
      setStep("verify");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to register right now.");
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOtp = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiRequest<{ user: User; access_token?: string; csrf_token?: string }>(
        "/auth/verify-otp",
        {
          method: "POST",
          body: JSON.stringify({
            contact: normalizedContact || contact,
            otp: otp.trim(),
            purpose: "register",
          }),
        },
      );
      setAuthTokens({
        accessToken: res.data.access_token ?? null,
        csrfToken: res.data.csrf_token ?? null,
      });
      setUser(res.data.user);
      navigate("/onboarding");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "OTP verification failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleResend = async () => {
    setError("");
    setInfo("");
    try {
      await apiRequest("/auth/resend-otp", {
        method: "POST",
        body: JSON.stringify({ contact: normalizedContact || contact, purpose: "register" }),
      });
      setInfo(
        deliveryMode === "dev_console"
          ? "A new development OTP was printed to the backend terminal."
          : "A new verification code has been sent.",
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not resend OTP yet.");
    }
  };

  return (
    <PublicLayout>
      <div className="mx-auto max-w-md px-4 py-14 sm:px-6">
        <Card>
          <h1 className="text-2xl font-bold tracking-tight">
            {step === "register" ? "Create your SocialP account" : "Verify your contact"}
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
            {step === "register"
              ? "Register using either your email address OR your mobile number."
              : `Enter the 6-digit code sent to ${normalizedContact || contact}. Expires in 5 minutes.`}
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

          {step === "register" ? (
            <form onSubmit={handleRegister} className="mt-6 space-y-4">
              <Input
                label="Full name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. Aarav Sharma"
                required
              />

              <div>
                <span className="block text-sm font-medium text-slate-700 dark:text-slate-200">
                  Register with
                </span>
                <div className="mt-1.5 grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      setChannel("email");
                      setContact("");
                    }}
                    className={`rounded-lg border px-3 py-2 text-sm font-medium transition ${
                      channel === "email"
                        ? "border-brand-600 bg-brand-50 text-brand-700 dark:bg-brand-950/60 dark:text-brand-300"
                        : "border-slate-300 text-slate-600 dark:border-slate-700 dark:text-slate-300"
                    }`}
                  >
                    Email Address
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setChannel("mobile");
                      setContact("");
                    }}
                    className={`rounded-lg border px-3 py-2 text-sm font-medium transition ${
                      channel === "mobile"
                        ? "border-brand-600 bg-brand-50 text-brand-700 dark:bg-brand-950/60 dark:text-brand-300"
                        : "border-slate-300 text-slate-600 dark:border-slate-700 dark:text-slate-300"
                    }`}
                  >
                    Mobile Number
                  </button>
                </div>
              </div>

              <Input
                label={channel === "email" ? "Email address" : "Mobile number"}
                type={channel === "email" ? "email" : "tel"}
                value={contact}
                onChange={(e) => setContact(e.target.value)}
                placeholder={channel === "email" ? "you@example.com" : "+919876543210"}
                hint={
                  channel === "mobile"
                    ? "Include country code (e.g. +91...)"
                    : undefined
                }
                required
              />

              <Input
                label="Password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="At least 8 chars with letter & number"
                required
              />

              <Button type="submit" loading={loading} className="w-full">
                Send Verification OTP
              </Button>
            </form>
          ) : (
            <form onSubmit={handleVerifyOtp} className="mt-6 space-y-4">
              <Input
                label="6-digit OTP"
                inputMode="numeric"
                maxLength={6}
                value={otp}
                onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))}
                placeholder="123456"
                required
              />
              <Button type="submit" loading={loading} className="w-full">
                Verify &amp; Continue
              </Button>
              <div className="flex items-center justify-between text-xs">
                <button
                  type="button"
                  onClick={handleResend}
                  className="font-medium text-brand-600 hover:underline dark:text-brand-400"
                >
                  Resend OTP (60s cooldown)
                </button>
                <button
                  type="button"
                  onClick={() => setStep("register")}
                  className="text-slate-500 hover:underline"
                >
                  Change contact
                </button>
              </div>
            </form>
          )}

          <p className="mt-6 text-center text-sm text-slate-600 dark:text-slate-400">
            Already have an account?{" "}
            <Link to="/login" className="font-semibold text-brand-600 hover:underline dark:text-brand-400">
              Login
            </Link>
          </p>
        </Card>
      </div>
    </PublicLayout>
  );
}
