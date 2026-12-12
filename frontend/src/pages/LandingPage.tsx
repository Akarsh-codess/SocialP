import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  BarChart3,
  Briefcase,
  CalendarClock,
  CheckCircle2,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";
import { PublicLayout } from "@/layouts/PublicLayout";
import { Button } from "@/components/ui/Button";
import { Badge, Card } from "@/components/ui/Card";
import { apiRequest } from "@/lib/api";
import type { PublicStats } from "@/types/api";

const PILLARS = [
  {
    icon: CalendarClock,
    title: "Social Media Management",
    description:
      "Unify Reels, Shorts, feed posts, and carousels across Instagram, YouTube, Facebook, and X with official OAuth.",
  },
  {
    icon: Sparkles,
    title: "AI Content Studio",
    description:
      "Context-aware captions, hooks, hashtags, titles, scripts, and platform-specific variants powered by multi-provider AI.",
  },
  {
    icon: BarChart3,
    title: "Creator Growth Intelligence",
    description:
      "Keyword research, title/SEO recommendations, outlier discovery, and honest source-labelled analytics.",
  },
  {
    icon: Briefcase,
    title: "SocialP Hire Marketplace",
    description:
      "Connect creators and businesses with vetted video editors, thumbnail designers, and social media managers.",
  },
  {
    icon: Users,
    title: "Creator Communities",
    description:
      "Public creator profiles, niche discussion groups, personalised feeds, and direct brand collaboration requests.",
  },
  {
    icon: ShieldCheck,
    title: "Enterprise-Grade Security",
    description:
      "Argon2id password hashing, hashed 5-minute OTPs, encrypted OAuth tokens, and strict server-side access control.",
  },
];

export function LandingPage() {
  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ["public-platform-stats"],
    queryFn: async () => {
      const res = await apiRequest<PublicStats>("/public/stats");
      return res.data;
    },
    staleTime: 60_000,
    retry: false,
  });

  const statItems = [
    {
      label: "Registered Users",
      value: stats?.total_registered_users ?? 0,
      note: "All-time database accounts",
    },
    {
      label: "Verified Users",
      value: stats?.total_verified_users ?? 0,
      note: "Completed OTP verification",
    },
    {
      label: "Monthly Active Users",
      value: stats?.monthly_active_users_30d ?? 0,
      note: "Distinct active users (30d)",
    },
    {
      label: "Unique Visitors (30d)",
      value: stats?.total_unique_visitors_30d ?? 0,
      note: "Anonymized deduplicated people",
    },
    {
      label: "Page Views (30d)",
      value: stats?.total_page_views_30d ?? 0,
      note: "Valid non-bot view events",
    },
    {
      label: "Registered Creators",
      value: stats?.registered_creators ?? 0,
      note: "Creator accounts",
    },
    {
      label: "Registered Businesses",
      value: stats?.registered_businesses ?? 0,
      note: "Business & agency accounts",
    },
    {
      label: "Completed Projects",
      value: stats?.completed_marketplace_projects ?? 0,
      note: "SocialP Hire (Phase 7)",
    },
  ];

  return (
    <PublicLayout>
      <section className="relative overflow-hidden bg-gradient-to-b from-brand-50/70 via-white to-slate-50 py-16 dark:from-brand-950/30 dark:via-slate-950 dark:to-slate-950 sm:py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-3xl text-center">
            <Badge tone="brand">API-First Creator &amp; Business Platform</Badge>
            <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-slate-900 dark:text-white sm:text-5xl lg:text-6xl">
              One integrated OS for{" "}
              <span className="text-brand-600 dark:text-brand-400">
                creators, freelancers &amp; businesses
              </span>
            </h1>
            <p className="mt-6 text-lg leading-relaxed text-slate-600 dark:text-slate-300">
              Stop juggling disconnected schedulers, SEO tools, AI writers, and hiring boards.
              SocialP brings content publishing, AI creative studio, growth intelligence, freelance
              hiring, and community networking into one secure platform.
            </p>
            <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
              <Link to="/signup">
                <Button size="lg">
                  Get Started Free
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to="/features">
                <Button variant="outline" size="lg">
                  Explore Capabilities
                </Button>
              </Link>
            </div>
            <div className="mt-8 flex flex-wrap items-center justify-center gap-6 text-xs font-medium text-slate-500 dark:text-slate-400">
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-500" /> Email or mobile OTP signup
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-500" /> Official OAuth architecture
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-500" /> Zero fabricated metrics
              </span>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="mb-10 max-w-2xl">
          <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">
            Built to replace fragmented workflows
          </h2>
          <p className="mt-2 text-slate-600 dark:text-slate-400">
            Every module shares one unified profile, media library, and API-first architecture ready
            for web and upcoming mobile apps.
          </p>
        </div>

        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {PILLARS.map((item) => {
            const Icon = item.icon;
            return (
              <Card key={item.title} className="flex flex-col justify-between">
                <div>
                  <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-brand-600 dark:bg-brand-950/60 dark:text-brand-400">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-4 text-lg font-semibold">{item.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
                    {item.description}
                  </p>
                </div>
              </Card>
            );
          })}
        </div>
      </section>

      <section
        aria-labelledby="platform-metrics-heading"
        className="border-t border-slate-200 bg-slate-50/70 py-14 dark:border-slate-800 dark:bg-slate-950"
      >
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <Badge tone="neutral">Live Platform Telemetry</Badge>
              <h2 id="platform-metrics-heading" className="mt-3 text-2xl font-bold tracking-tight">
                Transparent Platform &amp; Community Metrics
              </h2>
              <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
                Real database counts only. Unique visitors and page views are tracked separately
                with bot filtering and zero personal data.
              </p>
            </div>
            <div className="text-xs text-slate-500 dark:text-slate-400">
              {stats?.last_updated
                ? `Last updated: ${new Date(stats.last_updated).toLocaleString()}`
                : statsLoading
                  ? "Loading live platform counts..."
                  : "Awaiting live API connection (showing 0 baseline)"}
            </div>
          </div>

          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {statItems.map((item) => (
              <Card key={item.label} className="p-5">
                <p className="text-xs font-medium uppercase tracking-wide text-slate-500 dark:text-slate-400">
                  {item.label}
                </p>
                <p className="mt-2 text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
                  {item.value.toLocaleString()}
                </p>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{item.note}</p>
              </Card>
            ))}
          </div>

          {stats && !stats.has_real_activity && (
            <p className="mt-4 text-xs text-slate-500 dark:text-slate-400">
              Empty-state notice: SocialP is newly initialized with no real user or visitor activity
              recorded yet. Counts update automatically as real accounts verify and opt-in visits occur.
            </p>
          )}
        </div>
      </section>

      <section className="border-t border-slate-200 bg-white py-16 dark:border-slate-800 dark:bg-slate-900/50">
        <div className="mx-auto flex max-w-5xl flex-col items-center justify-between gap-6 px-4 text-center sm:flex-row sm:px-6 sm:text-left lg:px-8">
          <div>
            <h2 className="text-2xl font-bold">Ready to claim your SocialP workspace?</h2>
            <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
              Sign up with email or mobile number and personalise your creator or business feed in 60 seconds.
            </p>
          </div>
          <Link to="/signup">
            <Button size="lg">Create Free Account</Button>
          </Link>
        </div>
      </section>
    </PublicLayout>
  );
}
