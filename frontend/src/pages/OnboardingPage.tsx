import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { Alert, Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { ApiError, apiRequest } from "@/lib/api";
import { useAuth } from "@/contexts/AuthContext";
import type { AccountType, User } from "@/types/api";

const ACCOUNT_TYPES: { value: AccountType; label: string; desc: string }[] = [
  { value: "creator", label: "Creator", desc: "YouTubers, Instagrammers, short-form creators" },
  { value: "freelancer", label: "Freelancer", desc: "Video editors, designers, social managers" },
  { value: "business", label: "Business", desc: "Brands, startups, e-commerce stores" },
  { value: "agency", label: "Agency", desc: "Multi-client marketing & media teams" },
  { value: "general", label: "General User", desc: "Explore communities & creator networks" },
];

const PLATFORM_OPTIONS = ["YouTube", "Instagram", "Facebook", "X (Twitter)"];

export function OnboardingPage() {
  const navigate = useNavigate();
  const { user, setUser } = useAuth();

  const [accountType, setAccountType] = useState<AccountType>(user?.account_type || "creator");
  const [username, setUsername] = useState(user?.profile?.username || "");
  const [usernameStatus, setUsernameStatus] = useState<{
    checked: boolean;
    available: boolean;
    reason: string | null;
  } | null>(null);
  const [niche, setNiche] = useState(user?.profile?.niche || "");
  const [businessCategory, setBusinessCategory] = useState(user?.profile?.business_category || "");
  const [country, setCountry] = useState(user?.profile?.country || "");
  const [bio, setBio] = useState(user?.profile?.bio || "");
  const [skillsText, setSkillsText] = useState((user?.profile?.skills || []).join(", "));
  const [interestsText, setInterestsText] = useState((user?.profile?.interests || []).join(", "));
  const [goalsText, setGoalsText] = useState((user?.profile?.goals || []).join(", "));
  const [platforms, setPlatforms] = useState<string[]>(user?.profile?.social_platforms || []);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const checkUsername = async (value: string) => {
    const cleaned = value.trim().toLowerCase();
    if (cleaned.length < 3) {
      setUsernameStatus(null);
      return;
    }
    try {
      const res = await apiRequest<{ available: boolean; reason: string | null }>(
        `/users/username-available?username=${encodeURIComponent(cleaned)}`,
      );
      setUsernameStatus({
        checked: true,
        available: res.data.available,
        reason: res.data.reason,
      });
    } catch {
      setUsernameStatus(null);
    }
  };

  const togglePlatform = (platform: string) => {
    setPlatforms((prev) =>
      prev.includes(platform) ? prev.filter((p) => p !== platform) : [...prev, platform],
    );
  };

  const splitCsv = (text: string) =>
    text
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiRequest<{ user: User }>("/users/onboarding", {
        method: "POST",
        body: JSON.stringify({
          account_type: accountType,
          username: username.trim() || null,
          niche: niche.trim() || null,
          business_category: businessCategory.trim() || null,
          country: country.trim() || null,
          bio: bio.trim() || null,
          skills: splitCsv(skillsText),
          interests: splitCsv(interestsText),
          goals: splitCsv(goalsText),
          social_platforms: platforms,
        }),
      });
      setUser(res.data.user);
      navigate("/dashboard");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save onboarding.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="mx-auto max-w-3xl">
        <h1 className="text-2xl font-bold tracking-tight">Personalise your SocialP workspace</h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
          Your account type, niche, and interests shape your dashboard feed and recommendations.
        </p>

        {error && (
          <div className="mt-4">
            <Alert tone="error">{error}</Alert>
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-6">
          <Card>
            <h2 className="text-base font-semibold">1. Select account type</h2>
            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              {ACCOUNT_TYPES.map((item) => (
                <button
                  key={item.value}
                  type="button"
                  onClick={() => setAccountType(item.value)}
                  className={`rounded-xl border p-3.5 text-left transition ${
                    accountType === item.value
                      ? "border-brand-600 bg-brand-50/70 dark:border-brand-500 dark:bg-brand-950/50"
                      : "border-slate-200 hover:border-slate-300 dark:border-slate-800"
                  }`}
                >
                  <p className="text-sm font-semibold">{item.label}</p>
                  <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{item.desc}</p>
                </button>
              ))}
            </div>
          </Card>

          <Card className="space-y-4">
            <h2 className="text-base font-semibold">2. Identity &amp; niche</h2>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <Input
                  label="Unique username (optional)"
                  value={username}
                  onChange={(e) => {
                    setUsername(e.target.value);
                    void checkUsername(e.target.value);
                  }}
                  placeholder="e.g. aviation_aarav"
                  hint="3-30 lowercase letters, numbers, or underscores"
                />
                {usernameStatus?.checked && (
                  <p
                    className={`mt-1 text-xs font-medium ${
                      usernameStatus.available ? "text-emerald-600" : "text-rose-600"
                    }`}
                  >
                    {usernameStatus.available
                      ? "Username is available"
                      : usernameStatus.reason || "Unavailable"}
                  </p>
                )}
              </div>

              <Input
                label="Primary content niche"
                value={niche}
                onChange={(e) => setNiche(e.target.value)}
                placeholder="e.g. Aviation, Tech Reviews, Fitness"
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                label="Country"
                value={country}
                onChange={(e) => setCountry(e.target.value)}
                placeholder="e.g. India"
              />
              {(accountType === "business" || accountType === "agency") && (
                <Input
                  label="Business category"
                  value={businessCategory}
                  onChange={(e) => setBusinessCategory(e.target.value)}
                  placeholder="e.g. SaaS, D2C Apparel, Education"
                />
              )}
            </div>

            <div>
              <label
                htmlFor="onboarding-bio"
                className="block text-sm font-medium text-slate-700 dark:text-slate-200"
              >
                Short bio
              </label>
              <textarea
                id="onboarding-bio"
                rows={3}
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                placeholder="Tell creators, collaborators, or brands what you focus on..."
                className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-900"
              />
            </div>
          </Card>

          <Card className="space-y-4">
            <h2 className="text-base font-semibold">3. Platforms, skills &amp; goals</h2>
            <div>
              <span className="block text-sm font-medium text-slate-700 dark:text-slate-200">
                Primary social platforms
              </span>
              <div className="mt-2 flex flex-wrap gap-2">
                {PLATFORM_OPTIONS.map((p) => {
                  const selected = platforms.includes(p);
                  return (
                    <button
                      key={p}
                      type="button"
                      onClick={() => togglePlatform(p)}
                      className={`rounded-full border px-3.5 py-1.5 text-xs font-medium transition ${
                        selected
                          ? "border-brand-600 bg-brand-600 text-white"
                          : "border-slate-300 text-slate-700 dark:border-slate-700 dark:text-slate-300"
                      }`}
                    >
                      {p}
                    </button>
                  );
                })}
              </div>
            </div>

            <Input
              label="Skills (comma-separated)"
              value={skillsText}
              onChange={(e) => setSkillsText(e.target.value)}
              placeholder="Video Editing, Thumbnail Design, Storytelling"
            />
            <Input
              label="Interests (comma-separated)"
              value={interestsText}
              onChange={(e) => setInterestsText(e.target.value)}
              placeholder="Cockpit tours, Creator monetization, AI tools"
            />
            <Input
              label="Goals (comma-separated)"
              value={goalsText}
              onChange={(e) => setGoalsText(e.target.value)}
              placeholder="Grow YouTube subscribers, Hire a video editor"
            />
          </Card>

          <div className="flex justify-end gap-3">
            <Button type="submit" loading={loading} size="lg">
              Save &amp; Open Dashboard
            </Button>
          </div>
        </form>
      </div>
    </DashboardLayout>
  );
}
