import { useState, type ReactNode } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useEffect } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "@/contexts/AuthContext";
import { SeoHead } from "@/components/seo/SeoHead";
import { ConsentBanner, getAnalyticsConsent, type AnalyticsConsent } from "@/components/seo/ConsentBanner";
import { usePageViewTracker } from "@/hooks/usePageViewTracker";
import { LandingPage } from "@/pages/LandingPage";
import { MarketingInfoPage, PricingPage } from "@/pages/PublicInfoPages";
import { ResourcesPage } from "@/pages/ResourcesPage";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { LoginPage } from "@/pages/LoginPage";
import { SignUpPage } from "@/pages/SignUpPage";
import { ForgotPasswordPage } from "@/pages/ForgotPasswordPage";
import { OnboardingPage } from "@/pages/OnboardingPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { ProfilePage } from "@/pages/ProfilePage";
import { AdminAnalyticsPage } from "@/pages/AdminAnalyticsPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

function ProtectedRoute({ children }: { children: ReactNode }) {
  const { user, isLoading } = useAuth();
  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center text-sm text-slate-500">
        Verifying session...
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}

function SuperAdminRoute({ children }: { children: ReactNode }) {
  const { user, isLoading } = useAuth();
  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center text-sm text-slate-500">
        Verifying permissions...
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  if (user.role !== "super_admin") {
    return <Navigate to="/dashboard" replace />;
  }
  return <>{children}</>;
}

export function AppRoutes() {
  const [consent, setConsent] = useState<AnalyticsConsent>(() => getAnalyticsConsent());
  usePageViewTracker(consent);

  return (
    <>
      <SeoHead />
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route
          path="/features"
          element={
            <MarketingInfoPage
              badge="Platform Capabilities"
              title="Everything creators and brands need, connected"
              subtitle="SocialP replaces disconnected scheduling, AI copywriting, SEO analytics, and hiring tools with one unified API-first workspace."
              highlights={[
                {
                  title: "Unified Auth & Personalisation",
                  detail: "Register with email or mobile OTP, select your niche, and get tailored recommendations.",
                  status: "Live",
                },
                {
                  title: "Social Media Manager",
                  detail: "OAuth-based multi-platform scheduling for Reels, Shorts, feed posts, and carousels.",
                  status: "Phase 3",
                },
                {
                  title: "AI Content Studio",
                  detail: "Multi-provider AI captions, hooks, hashtags, titles, and content calendars.",
                  status: "Phase 4",
                },
              ]}
            />
          }
        />
        <Route
          path="/for-creators"
          element={
            <MarketingInfoPage
              badge="For Creators"
              title="Built for YouTubers, Instagram creators & video storytellers"
              subtitle="Plan short-form and long-form content, research keywords, collaborate with editors, and track real connected growth."
              highlights={[
                {
                  title: "Niche-Aware Feed",
                  detail: "Whether your channel covers aviation, tech, or fitness, your workspace adapts to your niche.",
                  status: "Live",
                },
                {
                  title: "Growth Intelligence",
                  detail: "YouTube keyword research, title optimisation, and outlier discovery.",
                  status: "Phase 5",
                },
                {
                  title: "Brand Collaborations",
                  detail: "Showcase a verified creator media kit to vetted businesses.",
                  status: "Phase 8",
                },
              ]}
            />
          }
        />
        <Route
          path="/for-businesses"
          element={
            <MarketingInfoPage
              badge="For Businesses & Agencies"
              title="Run multi-brand campaigns and hire creative talent in one place"
              subtitle="Manage brand calendars, recruit video editors and designers, and coordinate creator partnerships."
              highlights={[
                {
                  title: "Business & Agency Onboarding",
                  detail: "Configure your business category, target channels, and campaign goals from day one.",
                  status: "Live",
                },
                {
                  title: "Team Workspaces & RBAC",
                  detail: "Invite collaborators with role-based draft review and publishing permissions.",
                  status: "Phase 8",
                },
                {
                  title: "Campaign Manager",
                  detail: "Distinguishes estimated AI suggestions from verified campaign results.",
                  status: "Phase 8",
                },
              ]}
            />
          }
        />
        <Route
          path="/marketplace"
          element={
            <MarketingInfoPage
              badge="SocialP Hire"
              title="Hire specialized editors, designers & social strategists"
              subtitle="A transparent freelance marketplace integrated directly into your creator and business workspace."
              highlights={[
                {
                  title: "Freelancer Profiles",
                  detail: "Freelancers can set up their skills, niche focus, and public portfolio bio now.",
                  status: "Live",
                },
                {
                  title: "Job Listings & Shortlisting",
                  detail: "Post scoped briefs, review applications, shortlist talent, and track deliverables.",
                  status: "Phase 7",
                },
                {
                  title: "Verified Completion Reviews",
                  detail: "Reviews unlock only after project completion for higher marketplace trust.",
                  status: "Phase 7",
                },
              ]}
            />
          }
        />
        <Route path="/pricing" element={<PricingPage />} />
        <Route
          path="/community"
          element={
            <MarketingInfoPage
              badge="Community & Network"
              title="Connect with creators, editors, and founders in your niche"
              subtitle="Public profiles with reserved username protection, niche groups, and creator networking."
              highlights={[
                {
                  title: "Unique Usernames",
                  detail: "Claim your unique @username with availability checks and reserved-name safeguards.",
                  status: "Live",
                },
                {
                  title: "Feeds & Discussion Groups",
                  detail: "Share updates, join niche groups, comment, and save inspiring posts.",
                  status: "Phase 6",
                },
                {
                  title: "Safety & Moderation",
                  detail: "Block, report, and strict privacy controls built into every profile.",
                  status: "Phase 6",
                },
              ]}
            />
          }
        />
        <Route path="/resources" element={<ResourcesPage />} />

        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<SignUpPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />

        <Route
          path="/onboarding"
          element={
            <ProtectedRoute>
              <OnboardingPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <DashboardPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/profile"
          element={
            <ProtectedRoute>
              <ProfilePage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/super-admin/analytics"
          element={
            <SuperAdminRoute>
              <AdminAnalyticsPage />
            </SuperAdminRoute>
          }
        />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
      <ConsentBanner onConsentChange={setConsent} />
    </>
  );
}

export default function App() {
  useEffect(() => {
    document.documentElement.classList.remove("dark");
  }, []);

  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}
