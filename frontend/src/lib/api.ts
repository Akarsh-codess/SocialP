import type { ApiErrorResponse, ApiSuccessResponse, User } from "@/types/api";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

// In-memory short-lived access & CSRF tokens (survives cross-origin navigation; rehydrated via /auth/refresh on reload)
let inMemoryAccessToken: string | null = null;
let inMemoryCsrfToken: string | null = null;
let refreshPromise: Promise<{ ok: boolean; user?: User }> | null = null;

export function setAccessToken(token: string | null) {
  inMemoryAccessToken = token;
}

export function setAuthTokens(tokens: { accessToken?: string | null; csrfToken?: string | null }) {
  if (tokens.accessToken !== undefined) {
    inMemoryAccessToken = tokens.accessToken;
  }
  if (tokens.csrfToken !== undefined) {
    inMemoryCsrfToken = tokens.csrfToken;
  }
}

export function clearAuthTokens() {
  inMemoryAccessToken = null;
  inMemoryCsrfToken = null;
}

export function getAccessToken(): string | null {
  return inMemoryAccessToken;
}

export class ApiError extends Error {
  code: string;
  status: number;
  details: Record<string, unknown>;

  constructor(
    code: string,
    message: string,
    status: number,
    details: Record<string, unknown> = {},
  ) {
    super(message);
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

function getCookieValue(name: string): string | null {
  if (typeof document === "undefined") return null;
  const escaped = name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const match = document.cookie.match(new RegExp(`(?:^|; )${escaped}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

export async function tryRefreshSession(): Promise<{ ok: boolean; user?: User }> {
  if (refreshPromise) return refreshPromise;
  refreshPromise = (async () => {
    try {
      const res = await fetch(`${API_BASE}/auth/refresh`, {
        method: "POST",
        credentials: "include",
      });
      if (!res.ok) {
        clearAuthTokens();
        return { ok: false };
      }
      const data = (await res.json().catch(() => null)) as ApiSuccessResponse<{
        access_token?: string;
        csrf_token?: string;
        user?: User;
      }> | null;
      if (data?.success && data.data?.access_token) {
        setAuthTokens({
          accessToken: data.data.access_token,
          csrfToken: data.data.csrf_token ?? null,
        });
        return { ok: true, user: data.data.user };
      }
      clearAuthTokens();
      return { ok: false };
    } catch {
      return { ok: false };
    } finally {
      refreshPromise = null;
    }
  })();
  return refreshPromise;
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  retryOnUnauthorized = true,
): Promise<ApiSuccessResponse<T>> {
  const method = (options.method || "GET").toUpperCase();
  const headers = new Headers(options.headers || {});

  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  if (inMemoryAccessToken && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${inMemoryAccessToken}`);
  }

  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    const csrfToken = inMemoryCsrfToken || getCookieValue("socialp_csrf_token");
    if (csrfToken && !headers.has("X-CSRF-Token")) {
      headers.set("X-CSRF-Token", csrfToken);
    }
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    method,
    headers,
    credentials: "include",
  });

  if (
    response.status === 401 &&
    retryOnUnauthorized &&
    !path.startsWith("/auth/login") &&
    !path.startsWith("/auth/register") &&
    !path.startsWith("/auth/verify-otp") &&
    !path.startsWith("/auth/refresh")
  ) {
    const refreshed = await tryRefreshSession();
    if (refreshed.ok) {
      return apiRequest<T>(path, options, false);
    }
  }

  const payload = (await response.json().catch(() => null)) as
    | ApiSuccessResponse<T>
    | ApiErrorResponse
    | null;

  if (!response.ok || !payload || !payload.success) {
    const errObj = payload && !payload.success ? payload.error : null;
    throw new ApiError(
      errObj?.code || "REQUEST_FAILED",
      errObj?.message || `Request failed with status ${response.status}.`,
      response.status,
      errObj?.details || {},
    );
  }

  return payload;
}
