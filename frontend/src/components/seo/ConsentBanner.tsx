import { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";

const CONSENT_KEY = "socialp_analytics_consent";

export type AnalyticsConsent = "granted" | "declined" | "unset";

export function getAnalyticsConsent(): AnalyticsConsent {
  try {
    if (typeof window !== "undefined" && typeof window.localStorage?.getItem === "function") {
      const value = window.localStorage.getItem(CONSENT_KEY);
      if (value === "granted" || value === "declined") return value;
    }
  } catch {
    // Ignore restricted storage
  }
  return "unset";
}

export function ConsentBanner({
  onConsentChange,
}: {
  onConsentChange?: (consent: AnalyticsConsent) => void;
}) {
  const [consent, setConsent] = useState<AnalyticsConsent>(() => getAnalyticsConsent());

  useEffect(() => {
    onConsentChange?.(consent);
  }, [consent, onConsentChange]);

  if (consent !== "unset") return null;

  const updateChoice = (choice: "granted" | "declined") => {
    try {
      if (typeof window !== "undefined" && typeof window.localStorage?.setItem === "function") {
        window.localStorage.setItem(CONSENT_KEY, choice);
      }
    } catch {
      // Ignore
    }
    setConsent(choice);
  };

  return (
    <aside
      aria-label="Privacy and analytics preferences"
      className="fixed bottom-4 right-4 z-50 max-w-sm rounded-2xl border border-slate-200 bg-white p-4 shadow-xl dark:border-slate-800 dark:bg-slate-900"
    >
      <p className="text-sm font-semibold text-slate-900 dark:text-white">
        Privacy-first visitor metrics
      </p>
      <p className="mt-1 text-xs leading-relaxed text-slate-600 dark:text-slate-400">
        SocialP uses cookieless, anonymized visitor counting (no IPs or personal profiles stored) to
        report accurate public platform growth. You can opt in or decline at any time.
      </p>
      <div className="mt-3 flex items-center justify-end gap-2">
        <Button size="sm" variant="ghost" onClick={() => updateChoice("declined")}>
          Decline
        </Button>
        <Button size="sm" onClick={() => updateChoice("granted")}>
          Allow Anonymous Count
        </Button>
      </div>
    </aside>
  );
}
