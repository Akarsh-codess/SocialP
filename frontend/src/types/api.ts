export type AccountType = "creator" | "freelancer" | "business" | "agency" | "general";

export interface UserProfile {
  username: string | null;
  avatar_url: string | null;
  bio: string | null;
  country: string | null;
  language: string;
  niche: string | null;
  business_category: string | null;
  skills: string[];
  social_platforms: string[];
  interests: string[];
  goals: string[];
  is_public: boolean;
  updated_at: string | null;
}

export interface User {
  id: string;
  name: string;
  email: string | null;
  mobile: string | null;
  is_verified: boolean;
  is_active: boolean;
  role: "user" | "super_admin";
  account_type: AccountType | null;
  onboarding_completed: boolean;
  subscription_tier: string;
  ai_credits_balance: number;
  created_at: string | null;
  last_login_at: string | null;
  profile: UserProfile | null;
}

export interface SetupChecklistItem {
  key: string;
  label: string;
  completed: boolean;
}

export interface PersonalisedFeedItem {
  id: string;
  category: string;
  title: string;
  description: string;
  source: string;
  action_label: string;
}

export interface DashboardOverview {
  user: User;
  metrics: {
    connected_accounts_count: number;
    scheduled_posts_count: number;
    ai_credits_balance: number;
    subscription_tier: string;
    analytics_status: {
      available: boolean;
      reason: string;
      source: string;
    };
  };
  setup_checklist: SetupChecklistItem[];
  personalised_feed: PersonalisedFeedItem[];
}

export interface ApiSuccessResponse<T> {
  success: true;
  data: T;
  message: string;
}

export interface ApiErrorResponse {
  success: false;
  error: {
    code: string;
    message: string;
    details?: Record<string, unknown>;
  };
}

export interface PublicStats {
  total_registered_users: number;
  total_verified_users: number;
  monthly_active_users_30d: number;
  total_unique_visitors_30d: number;
  total_page_views_30d: number;
  registered_creators: number;
  registered_businesses: number;
  completed_marketplace_projects: number;
  reporting_period: {
    accounts: string;
    activity_and_traffic: string;
  };
  last_updated: string;
  source: string;
  has_real_activity: boolean;
  definitions: Record<string, string>;
}

export interface AdminGrowthAnalytics {
  generated_at: string;
  registrations: {
    total: number;
    verified: number;
    last_24h: number;
    last_7d: number;
    last_30d: number;
    daily_series_14d: { date: string; count: number }[];
    account_type_breakdown: Record<string, number>;
  };
  traffic_and_engagement: {
    monthly_active_users_30d: number;
    unique_visitors_30d: number;
    page_views_30d: number;
    top_paths_30d: { path: string; page_views: number }[];
  };
  retention: {
    cohort_window: string;
    cohort_eligible_users: number;
    retained_users: number;
    retention_rate_pct: number | null;
    note: string;
  };
  marketplace: {
    completed_projects: number;
    status: string;
  };
  ai_and_resources: {
    total_ai_credits_allocated: number;
    ai_generations_count: number;
    status: string;
  };
  api_performance_24h: {
    total_requests: number;
    error_4xx_count: number;
    error_5xx_count: number;
    avg_latency_ms: number;
    p95_latency_ms: number;
    recent_errors: {
      items: {
        id: string;
        endpoint: string;
        method: string;
        status_code: number;
        latency_ms: number;
        created_at: string | null;
      }[];
      pagination: {
        page: number;
        per_page: number;
        total: number;
        pages: number;
        has_next: boolean;
        has_prev: boolean;
      };
    };
  };
  background_jobs: Record<string, number>;
  security_indicators_7d: {
    failed_logins: number;
    otp_resends: number;
  };
}
