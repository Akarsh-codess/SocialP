import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { ArrowRight, CheckCircle2, Circle, Compass, Link2 } from "lucide-react";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { Alert, Badge, Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { apiRequest } from "@/lib/api";
import type { DashboardOverview } from "@/types/api";

export function DashboardPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["dashboard-overview"],
    queryFn: async () => {
      const res = await apiRequest<DashboardOverview>("/dashboard/overview");
      return res.data;
    },
  });

  return (
    <DashboardLayout>
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">
              Welcome{data?.user ? `, ${data.user.name}` : ""}
            </h1>
            <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
              Your unified SocialP workspace. All metrics reflect real connected account data only.
            </p>
          </div>
          <Link to="/profile">
            <Button variant="outline" size="sm">
              Edit Niche &amp; Profile
            </Button>
          </Link>
        </div>

        {isLoading && (
          <Card>
            <p className="text-sm text-slate-500">Loading your workspace overview...</p>
          </Card>
        )}

        {error && (
          <Alert tone="error">
            Unable to load dashboard overview. Please refresh or sign in again.
          </Alert>
        )}

        {data && (
          <>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Card>
                <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
                  Connected Social Accounts
                </p>
                <p className="mt-2 text-3xl font-bold">{data.metrics.connected_accounts_count}</p>
                <p className="mt-1 text-xs text-slate-500">OAuth linking arrives in Phase 3</p>
              </Card>

              <Card>
                <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
                  Scheduled Posts
                </p>
                <p className="mt-2 text-3xl font-bold">{data.metrics.scheduled_posts_count}</p>
                <p className="mt-1 text-xs text-slate-500">Calendar &amp; queue arrive in Phase 3</p>
              </Card>

              <Card>
                <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
                  AI Credits Balance
                </p>
                <p className="mt-2 text-3xl font-bold">{data.metrics.ai_credits_balance}</p>
                <p className="mt-1 text-xs text-slate-500">
                  Tier: {data.metrics.subscription_tier.toUpperCase()}
                </p>
              </Card>

              <Card>
                <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
                  Analytics Status
                </p>
                <div className="mt-2">
                  <Badge tone={data.metrics.analytics_status.available ? "success" : "warning"}>
                    {data.metrics.analytics_status.available ? "Live Data" : "No Accounts Linked"}
                  </Badge>
                </div>
                <p className="mt-2 text-xs text-slate-500">
                  {data.metrics.analytics_status.reason}
                </p>
              </Card>
            </div>

            <div className="grid gap-6 lg:grid-cols-3">
              <Card className="lg:col-span-2">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Compass className="h-5 w-5 text-brand-600" />
                    <h2 className="text-lg font-semibold">Personalised For Your Niche</h2>
                  </div>
                  {data.user.profile?.niche && (
                    <Badge tone="brand">{data.user.profile.niche}</Badge>
                  )}
                </div>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  Cold-start recommendations tailored to your account type, niche, and interests.
                </p>

                <div className="mt-4 space-y-3">
                  {data.personalised_feed.map((item) => (
                    <div
                      key={item.id}
                      className="rounded-xl border border-slate-200 p-4 dark:border-slate-800"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <Badge tone="neutral">{item.category}</Badge>
                        <span className="text-[11px] text-slate-400">Source: {item.source}</span>
                      </div>
                      <h3 className="mt-2 text-sm font-semibold">{item.title}</h3>
                      <p className="mt-1 text-xs leading-relaxed text-slate-600 dark:text-slate-400">
                        {item.description}
                      </p>
                      <Link
                        to="/profile"
                        className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:underline dark:text-brand-400"
                      >
                        <ArrowRight className="h-3.5 w-3.5" />
                        {item.action_label}
                      </Link>
                    </div>
                  ))}
                </div>
              </Card>

              <Card>
                <div className="flex items-center gap-2">
                  <Link2 className="h-5 w-5 text-brand-600" />
                  <h2 className="text-lg font-semibold">Setup Checklist</h2>
                </div>
                <ul className="mt-4 space-y-3">
                  {data.setup_checklist.map((step) => (
                    <li key={step.key} className="flex items-start gap-2.5 text-sm">
                      {step.completed ? (
                        <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                      ) : (
                        <Circle className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />
                      )}
                      <span
                        className={
                          step.completed
                            ? "text-slate-500 line-through dark:text-slate-400"
                            : "text-slate-800 dark:text-slate-200"
                        }
                      >
                        {step.label}
                      </span>
                    </li>
                  ))}
                </ul>
              </Card>
            </div>
          </>
        )}
      </div>
    </DashboardLayout>
  );
}
