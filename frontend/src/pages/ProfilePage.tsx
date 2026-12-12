import { useState, type FormEvent } from "react";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { Alert, Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { ApiError, apiRequest } from "@/lib/api";
import { useAuth } from "@/contexts/AuthContext";
import type { AccountType, User } from "@/types/api";

export function ProfilePage() {
  const { user, setUser } = useAuth();

  const [name, setName] = useState(user?.name || "");
  const [accountType, setAccountType] = useState<AccountType>(user?.account_type || "creator");
  const [username, setUsername] = useState(user?.profile?.username || "");
  const [niche, setNiche] = useState(user?.profile?.niche || "");
  const [country, setCountry] = useState(user?.profile?.country || "");
  const [bio, setBio] = useState(user?.profile?.bio || "");
  const [skillsText, setSkillsText] = useState((user?.profile?.skills || []).join(", "));
  const [interestsText, setInterestsText] = useState((user?.profile?.interests || []).join(", "));
  const [isPublic, setIsPublic] = useState(user?.profile?.is_public ?? true);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const splitCsv = (text: string) =>
    text
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setMessage("");
    setLoading(true);
    try {
      const res = await apiRequest<{ user: User }>("/users/profile", {
        method: "PUT",
        body: JSON.stringify({
          name,
          account_type: accountType,
          username: username.trim() || null,
          niche: niche.trim() || null,
          country: country.trim() || null,
          bio: bio.trim() || null,
          skills: splitCsv(skillsText),
          interests: splitCsv(interestsText),
          is_public: isPublic,
        }),
      });
      setUser(res.data.user);
      setMessage("Profile saved successfully.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save profile.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="mx-auto max-w-2xl">
        <h1 className="text-2xl font-bold tracking-tight">Profile &amp; Preferences</h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
          Keep your niche, skills, and visibility settings up to date.
        </p>

        {message && (
          <div className="mt-4">
            <Alert tone="success">{message}</Alert>
          </div>
        )}
        {error && (
          <div className="mt-4">
            <Alert tone="error">{error}</Alert>
          </div>
        )}

        <Card className="mt-6">
          <form onSubmit={handleSave} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <Input label="Display name" value={name} onChange={(e) => setName(e.target.value)} required />
              <Input
                label="Username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                hint="14-day cooldown applies after setting a username"
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label
                  htmlFor="profile-account-type"
                  className="block text-sm font-medium text-slate-700 dark:text-slate-200"
                >
                  Account type
                </label>
                <select
                  id="profile-account-type"
                  value={accountType}
                  onChange={(e) => setAccountType(e.target.value as AccountType)}
                  className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-900"
                >
                  <option value="creator">Creator</option>
                  <option value="freelancer">Freelancer</option>
                  <option value="business">Business</option>
                  <option value="agency">Agency</option>
                  <option value="general">General User</option>
                </select>
              </div>
              <Input label="Content niche" value={niche} onChange={(e) => setNiche(e.target.value)} />
            </div>

            <Input label="Country" value={country} onChange={(e) => setCountry(e.target.value)} />
            <Input
              label="Skills (comma-separated)"
              value={skillsText}
              onChange={(e) => setSkillsText(e.target.value)}
            />
            <Input
              label="Interests (comma-separated)"
              value={interestsText}
              onChange={(e) => setInterestsText(e.target.value)}
            />

            <div>
              <label
                htmlFor="profile-bio"
                className="block text-sm font-medium text-slate-700 dark:text-slate-200"
              >
                Bio
              </label>
              <textarea
                id="profile-bio"
                rows={3}
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-900"
              />
            </div>

            <label className="flex items-center gap-2.5 text-sm">
              <input
                type="checkbox"
                checked={isPublic}
                onChange={(e) => setIsPublic(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-brand-600 focus:ring-brand-500"
              />
              <span>Allow public discovery of my creator/freelancer profile</span>
            </label>

            <div className="pt-2">
              <Button type="submit" loading={loading}>
                Save Changes
              </Button>
            </div>
          </form>
        </Card>
      </div>
    </DashboardLayout>
  );
}
