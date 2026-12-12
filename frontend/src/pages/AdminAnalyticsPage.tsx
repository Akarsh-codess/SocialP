import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { Alert, Badge, Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { apiRequest } from "@/lib/api";
import type { AdminGrowthAnalytics } from "@/types/api";

export function AdminAnalyticsPage() {
  const [page, setPage] = useState(1);

  const { data, isLoading, error } = useQuery({
    queryKey: ["admin-growth-analytics", page],
    queryFn: async () => {
      const res = await apiRequest<AdminGrowthAnalytics>(
        `/admin/analytics?page=${page}&per_page=10`,
      );
      return res.data;
    },
  });

  return (
    <DashboardLayout>
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <Badge tone="brand">Super Admin Only</Badge>
            <h1 className="mt-2 text-2xl font-bold tracking-tight">
              Platform Growth &amp; Operations Analytics
            </h1>
            <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
              Live database registrations, traffic, retention, API latency, background jobs, and
              security indicators.
            </p>
          </div>
          {data?.generated_at && (
            <span className="text-xs text-slate-500">
              Generated: {new Date(data.generated_at).toLocaleString()}
            </span>
          )}
        </div>

        {isLoading && <Card>Loading admin analytics...</Card>}
        {error && (
          <Alert tone="error">
            Access denied or unable to load admin analytics. Super Admin authorization is enforced
            server-side.
          </Alert>
        )}

        {data && (
          <>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Card>
                <p className="text-xs font-medium uppercase text-slate-500">Total Registrations</p>
                <p className="mt-2 text-3xl font-bold">{data.registrations.total}</p>
                <p className="mt-1 text-xs text-slate-500">
                  Verified: {data.registrations.verified} | 24h: {data.registrations.last_24h} | 7d:{" "}
                  {data.registrations.last_7d}
                </p>
              </Card>

              <Card>
                <p className="text-xs font-medium uppercase text-slate-500">
                  MAU / Visitors / Views (30d)
                </p>
                <p className="mt-2 text-3xl font-bold">
                  {data.traffic_and_engagement.monthly_active_users_30d}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Unique Visitors: {data.traffic_and_engagement.unique_visitors_30d} | Page Views:{" "}
                  {data.traffic_and_engagement.page_views_30d}
                </p>
              </Card>

              <Card>
                <p className="text-xs font-medium uppercase text-slate-500">API Performance (24h)</p>
                <p className="mt-2 text-3xl font-bold">
                  {data.api_performance_24h.avg_latency_ms} ms
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  p95: {data.api_performance_24h.p95_latency_ms} ms | 4xx:{" "}
                  {data.api_performance_24h.error_4xx_count} | 5xx:{" "}
                  {data.api_performance_24h.error_5xx_count}
                </p>
              </Card>

              <Card>
                <p className="text-xs font-medium uppercase text-slate-500">Cohort Retention</p>
                <p className="mt-2 text-3xl font-bold">
                  {data.retention.retention_rate_pct !== null
                    ? `${data.retention.retention_rate_pct}%`
                    : "N/A"}
                </p>
                <p className="mt-1 text-xs text-slate-500">{data.retention.note}</p>
              </Card>
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <h2 className="text-base font-semibold">Account Type Breakdown</h2>
                <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
                  {Object.entries(data.registrations.account_type_breakdown).map(([type, cnt]) => (
                    <div
                      key={type}
                      className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 dark:border-slate-800"
                    >
                      <span className="capitalize">{type}</span>
                      <span className="font-semibold">{cnt}</span>
                    </div>
                  ))}
                </div>
                <p className="mt-4 text-xs text-slate-500">
                  AI Credits Allocated: {data.ai_and_resources.total_ai_credits_allocated} |{" "}
                  {data.marketplace.status}
                </p>
              </Card>

              <Card>
                <h2 className="text-base font-semibold">Background Jobs &amp; Security (7d)</h2>
                <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
                  {Object.entries(data.background_jobs).map(([status, cnt]) => (
                    <div
                      key={status}
                      className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 dark:border-slate-800"
                    >
                      <span className="capitalize">{status.replace("_", " ")}</span>
                      <span className="font-semibold">{cnt}</span>
                    </div>
                  ))}
                </div>
                <p className="mt-4 text-xs text-slate-500">
                  Failed logins (7d): {data.security_indicators_7d.failed_logins} | OTP resends
                  (7d): {data.security_indicators_7d.otp_resends}
                </p>
              </Card>
            </div>

            <Card>
              <div className="flex items-center justify-between">
                <h2 className="text-base font-semibold">Recent API Errors (4xx / 5xx)</h2>
                <div className="flex items-center gap-2">
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={!data.api_performance_24h.recent_errors.pagination.has_prev}
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                  >
                    Prev
                  </Button>
                  <span className="text-xs text-slate-500">
                    Page {data.api_performance_24h.recent_errors.pagination.page}
                  </span>
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={!data.api_performance_24h.recent_errors.pagination.has_next}
                    onClick={() => setPage((p) => p + 1)}
                  >
                    Next
                  </Button>
                </div>
              </div>
              {data.api_performance_24h.recent_errors.items.length === 0 ? (
                <p className="mt-3 text-sm text-slate-500">No API errors recorded.</p>
              ) : (
                <div className="mt-4 overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                        <th className="py-2 pr-4">Method</th>
                        <th className="py-2 pr-4">Endpoint</th>
                        <th className="py-2 pr-4">Status</th>
                        <th className="py-2 pr-4">Latency</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.api_performance_24h.recent_errors.items.map((err) => (
                        <tr key={err.id} className="border-b border-slate-100 dark:border-slate-900">
                          <td className="py-2 pr-4 font-mono">{err.method}</td>
                          <td className="py-2 pr-4 font-mono">{err.endpoint}</td>
                          <td className="py-2 pr-4">{err.status_code}</td>
                          <td className="py-2 pr-4">{err.latency_ms} ms</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Card>
          </>
        )}
      </div>
    </DashboardLayout>
  );
}
