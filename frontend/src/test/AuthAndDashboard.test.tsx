import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import App from "@/App";
import { clearAuthTokens } from "@/lib/api";

describe("Authentication rehydration across reload & functional dashboard search", () => {
  beforeEach(() => {
    clearAuthTokens();
  });

  it("rehydrates session on reload via /auth/refresh and sends Bearer + CSRF on profile mutation", async () => {
    const fetchMock = vi.fn().mockImplementation(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/auth/refresh")) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            success: true,
            message: "Session refreshed.",
            data: {
              access_token: "fresh-access-jwt",
              csrf_token: "fresh-csrf-token",
              expires_in_seconds: 3600,
              user: {
                id: "u1",
                name: "Aarav",
                email: "aarav@example.com",
                mobile: null,
                is_verified: true,
                is_active: true,
                role: "user",
                account_type: "creator",
                onboarding_completed: true,
                subscription_tier: "free",
                ai_credits_balance: 25,
                created_at: null,
                last_login_at: null,
                profile: {
                  username: "aarav",
                  avatar_url: null,
                  bio: "Old bio",
                  country: "India",
                  language: "en",
                  niche: "Aviation",
                  business_category: null,
                  skills: [],
                  social_platforms: [],
                  interests: [],
                  goals: [],
                  is_public: true,
                  updated_at: null,
                },
              },
            },
          }),
        };
      }
      if (url.endsWith("/users/profile") && init?.method === "PUT") {
        const hdrs = new Headers(init.headers);
        expect(hdrs.get("Authorization")).toBe("Bearer fresh-access-jwt");
        expect(hdrs.get("X-CSRF-Token")).toBe("fresh-csrf-token");
        return {
          ok: true,
          status: 200,
          json: async () => ({
            success: true,
            message: "Profile updated successfully.",
            data: {
              user: {
                id: "u1",
                name: "Aarav",
                email: "aarav@example.com",
                mobile: null,
                is_verified: true,
                is_active: true,
                role: "user",
                account_type: "creator",
                onboarding_completed: true,
                subscription_tier: "free",
                ai_credits_balance: 25,
                created_at: null,
                last_login_at: null,
                profile: {
                  username: "aarav",
                  avatar_url: null,
                  bio: "Updated bio",
                  country: "India",
                  language: "en",
                  niche: "Aviation",
                  business_category: null,
                  skills: [],
                  social_platforms: [],
                  interests: [],
                  goals: [],
                  is_public: true,
                  updated_at: null,
                },
              },
            },
          }),
        };
      }
      if (url.endsWith("/dashboard/overview")) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            success: true,
            message: "OK",
            data: {
              user: { name: "Aarav", profile: { niche: "Aviation" } },
              metrics: {
                connected_accounts_count: 0,
                scheduled_posts_count: 0,
                ai_credits_balance: 25,
                subscription_tier: "free",
                analytics_status: { available: false, reason: "None", source: "live_database" },
              },
              setup_checklist: [],
              personalised_feed: [],
            },
          }),
        };
      }
      return {
        ok: false,
        status: 404,
        json: async () => ({ success: false, error: { code: "NOT_FOUND", message: "Not found" } }),
      };
    });
    vi.stubGlobal("fetch", fetchMock);

    window.history.pushState({}, "", "/profile");
    render(<App />);

    expect(await screen.findByText(/Profile & Preferences/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Save Changes/i }));

    expect(await screen.findByText(/Profile saved successfully\./i)).toBeInTheDocument();
  });

  it("filters workspace navigation in dashboard search and hides admin routes from normal users", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/auth/refresh")) {
          return {
            ok: true,
            status: 200,
            json: async () => ({
              success: true,
              message: "OK",
              data: {
                access_token: "jwt-1",
                csrf_token: "csrf-1",
                user: {
                  id: "u1",
                  name: "Aarav",
                  email: "aarav@example.com",
                  mobile: null,
                  is_verified: true,
                  is_active: true,
                  role: "user",
                  account_type: "creator",
                  onboarding_completed: true,
                  subscription_tier: "free",
                  ai_credits_balance: 25,
                  created_at: null,
                  last_login_at: null,
                  profile: null,
                },
              },
            }),
          };
        }
        return {
          ok: true,
          status: 200,
          json: async () => ({
            success: true,
            message: "OK",
            data: {
              user: { name: "Aarav", profile: null },
              metrics: {
                connected_accounts_count: 0,
                scheduled_posts_count: 0,
                ai_credits_balance: 25,
                subscription_tier: "free",
                analytics_status: { available: false, reason: "None", source: "live_database" },
              },
              setup_checklist: [],
              personalised_feed: [],
            },
          }),
        };
      }),
    );

    window.history.pushState({}, "", "/dashboard");
    render(<App />);
    const searchInput = await screen.findByLabelText(/Jump to workspace page/i);
    fireEvent.focus(searchInput);
    fireEvent.change(searchInput, { target: { value: "admin" } });
    expect(await screen.findByText(/No matching workspace pages/i)).toBeInTheDocument();

    fireEvent.change(searchInput, { target: { value: "profile" } });
    const profileResult = await screen.findByRole("button", { name: /Profile & Niche/i });
    fireEvent.mouseDown(profileResult);

    await waitFor(() => {
      expect(window.location.pathname).toBe("/profile");
    });
  });
});
