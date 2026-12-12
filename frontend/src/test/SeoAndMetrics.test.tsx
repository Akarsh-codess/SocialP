import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import App from "@/App";
import {
  PUBLIC_SEO_ROUTES,
  normalizeOriginUrl,
  resolveRouteSeo,
  resolveSiteOrigin,
} from "@/seo/routeMeta";

describe("SocialP SEO metadata, 404, consent, and public stats UI", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/public/stats")) {
          return {
            ok: true,
            status: 200,
            json: async () => ({
              success: true,
              message: "OK",
              data: {
                total_registered_users: 12,
                total_verified_users: 10,
                monthly_active_users_30d: 8,
                total_unique_visitors_30d: 45,
                total_page_views_30d: 112,
                registered_creators: 7,
                registered_businesses: 3,
                completed_marketplace_projects: 0,
                reporting_period: {
                  accounts: "All-time",
                  activity_and_traffic: "Trailing 30 days",
                },
                last_updated: "2026-12-12T10:00:00Z",
                source: "live_aggregated_database",
                has_real_activity: true,
                definitions: {},
              },
            }),
          };
        }
        return {
          ok: false,
          status: 401,
          json: async () => ({
            success: false,
            error: { code: "UNAUTHORIZED", message: "Authentication required." },
          }),
        };
      }),
    );
  });

  it("assigns indexable SEO metadata to public routes and noindex to private/admin routes", () => {
    expect(PUBLIC_SEO_ROUTES.length).toBe(8);
    const home = resolveRouteSeo("/", "https://socialp.example");
    expect(home.robots).toBe("index, follow");
    expect(home.jsonLd?.length).toBe(3);

    const resources = resolveRouteSeo("/resources", "https://socialp.example");
    expect(resources.indexable).toBe(true);
    expect(resources.robots).toBe("index, follow");

    for (const privPath of ["/login", "/signup", "/dashboard", "/profile", "/super-admin/analytics"]) {
      const meta = resolveRouteSeo(privPath, "https://socialp.example");
      expect(meta.indexable).toBe(false);
      expect(meta.robots).toBe("noindex, nofollow");
    }
  });

  it("renders a real 404 page with noindex, follow on unknown routes instead of soft-redirecting", async () => {
    window.history.pushState({}, "", "/this-page-does-not-exist");
    render(<App />);
    expect(await screen.findByText(/This page doesn't exist/i)).toBeInTheDocument();
    const robotsMeta = document.head.querySelector('meta[name="robots"]');
    expect(robotsMeta?.getAttribute("content")).toBe("noindex, follow");
  });

  it("displays public platform statistics distinguishing unique visitors from page views and respects consent decline", async () => {
    window.history.pushState({}, "", "/");
    render(<App />);
    expect(await screen.findByText("45")).toBeInTheDocument();
    expect(await screen.findByText("112")).toBeInTheDocument();
    expect(screen.getByText(/Unique Visitors \(30d\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Page Views \(30d\)/i)).toBeInTheDocument();

    const declineBtn = screen.getByRole("button", { name: /Decline/i });
    fireEvent.click(declineBtn);
    expect(window.localStorage.getItem("socialp_analytics_consent")).toBe("declined");
  });

  it("resolves site origin with priority VITE_SITE_URL > VERCEL_PROJECT_PRODUCTION_URL > VERCEL_URL > window.location.origin", () => {
    expect(normalizeOriginUrl("social-p.vercel.app/")).toBe("https://social-p.vercel.app");
    expect(normalizeOriginUrl("https://social-p.vercel.app///")).toBe("https://social-p.vercel.app");

    // Explicit VITE_SITE_URL overrides Vercel system URLs
    expect(
      resolveSiteOrigin({
        viteSiteUrl: "https://custom.socialp.com/",
        vercelProdUrl: "social-p.vercel.app",
        vercelUrl: "social-p-preview.vercel.app",
        windowOrigin: "http://localhost:5173",
      }),
    ).toBe("https://custom.socialp.com");

    // VERCEL_PROJECT_PRODUCTION_URL fallback prepends https:// when VITE_SITE_URL is absent
    expect(
      resolveSiteOrigin({
        vercelProdUrl: "social-p.vercel.app",
        vercelUrl: "social-p-preview.vercel.app",
        windowOrigin: "http://localhost:5173",
      }),
    ).toBe("https://social-p.vercel.app");

    // VERCEL_URL fallback when VERCEL_PROJECT_PRODUCTION_URL is absent
    expect(
      resolveSiteOrigin({
        vercelUrl: "social-p-git-main.vercel.app",
      }),
    ).toBe("https://social-p-git-main.vercel.app");

    // Localhost client-side runtime fallback when no build URLs are set
    expect(
      resolveSiteOrigin({
        windowOrigin: "http://localhost:5173",
      }),
    ).toBe("http://localhost:5173");
  });
});
