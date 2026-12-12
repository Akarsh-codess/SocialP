import { useEffect } from "react";
import { useLocation } from "react-router-dom";
import { apiRequest } from "@/lib/api";
import { getAnalyticsConsent, type AnalyticsConsent } from "@/components/seo/ConsentBanner";

const VISITOR_TOKEN_KEY = "socialp_anon_visitor_id";
const PRIVATE_PREFIXES = ["/dashboard", "/onboarding", "/profile", "/super-admin", "/login", "/signup", "/forgot-password"];

function getOrCreateAnonToken(): string | null {
  try {
    if (typeof window === "undefined" || typeof window.localStorage?.getItem !== "function") {
      return null;
    }
    let token = window.localStorage.getItem(VISITOR_TOKEN_KEY);
    if (!token) {
      token =
        typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
          ? crypto.randomUUID()
          : `${Date.now()}-${Math.random().toString(36).slice(2)}`;
      window.localStorage.setItem(VISITOR_TOKEN_KEY, token);
    }
    return token;
  } catch {
    return null;
  }
}

export function usePageViewTracker(consent?: AnalyticsConsent) {
  const { pathname } = useLocation();

  useEffect(() => {
    const activeConsent = consent || getAnalyticsConsent();
    if (activeConsent !== "granted") return;
    if (PRIVATE_PREFIXES.some((prefix) => pathname.startsWith(prefix))) return;

    const visitorToken = getOrCreateAnonToken();
    void apiRequest("/public/page-view", {
      method: "POST",
      body: JSON.stringify({
        path: pathname,
        visitor_token: visitorToken,
      }),
    }).catch(() => {
      // Never disrupt user browsing if analytics endpoint is unreachable
    });
  }, [pathname, consent]);
}
