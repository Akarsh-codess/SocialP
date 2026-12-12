export interface RouteSeoMeta {
  path: string;
  title: string;
  description: string;
  robots: string;
  ogType?: "website" | "article";
  indexable: boolean;
  changefreq?: "daily" | "weekly" | "monthly";
  priority?: string;
  jsonLd?: Record<string, unknown>[];
}

const SITE_NAME = "SocialP";

export function normalizeOriginUrl(raw?: string | null): string {
  const trimmed = (raw || "").trim().replace(/\/+$/, "");
  if (!trimmed) return "";
  if (/^https?:\/\//i.test(trimmed)) return trimmed;
  return `https://${trimmed}`;
}

export function resolveSiteOrigin(options?: {
  viteSiteUrl?: string;
  vercelProdUrl?: string;
  vercelUrl?: string;
  windowOrigin?: string;
}): string {
  const explicit = normalizeOriginUrl(options?.viteSiteUrl);
  if (explicit) return explicit;

  const vercelProd = normalizeOriginUrl(options?.vercelProdUrl);
  if (vercelProd) return vercelProd;

  const vercelDeploy = normalizeOriginUrl(options?.vercelUrl);
  if (vercelDeploy) return vercelDeploy;

  const runtimeOrigin = normalizeOriginUrl(options?.windowOrigin);
  if (runtimeOrigin) return runtimeOrigin;

  return "https://socialp.example";
}

export function getSiteOrigin(): string {
  const viteSiteUrl =
    typeof import.meta !== "undefined" ? import.meta.env?.VITE_SITE_URL : undefined;
  const vercelProdUrl =
    typeof __VERCEL_PROJECT_PRODUCTION_URL__ !== "undefined"
      ? __VERCEL_PROJECT_PRODUCTION_URL__
      : undefined;
  const vercelUrl =
    typeof __VERCEL_URL__ !== "undefined" ? __VERCEL_URL__ : undefined;
  const windowOrigin =
    typeof window !== "undefined" ? window.location?.origin : undefined;

  return resolveSiteOrigin({
    viteSiteUrl,
    vercelProdUrl,
    vercelUrl,
    windowOrigin,
  });
}

function organizationSchema(origin: string): Record<string, unknown> {
  return {
    "@context": "https://schema.org",
    "@type": "Organization",
    name: "SocialP",
    url: origin,
    description:
      "Integrated AI-powered social media management, creator growth intelligence, freelance marketplace, and business campaign platform.",
  };
}

function websiteSchema(origin: string): Record<string, unknown> {
  return {
    "@context": "https://schema.org",
    "@type": "WebSite",
    name: "SocialP",
    url: origin,
  };
}

function softwareAppSchema(origin: string): Record<string, unknown> {
  return {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    name: "SocialP",
    applicationCategory: "BusinessApplication",
    operatingSystem: "Web",
    url: origin,
    offers: {
      "@type": "Offer",
      price: "0",
      priceCurrency: "USD",
    },
  };
}

export const PUBLIC_SEO_ROUTES: RouteSeoMeta[] = [
  {
    path: "/",
    title: "SocialP — AI-Powered Social Media, Creator Economy & Business Platform",
    description:
      "Unify social media scheduling, AI Content Studio, creator growth intelligence, freelance hiring, and community networking on SocialP.",
    robots: "index, follow",
    ogType: "website",
    indexable: true,
    changefreq: "daily",
    priority: "1.0",
  },
  {
    path: "/features",
    title: "Features — Social Media Management, AI Studio & Analytics | SocialP",
    description:
      "Explore SocialP capabilities: unified OAuth publishing, multi-provider AI Content Studio, creator SEO intelligence, and SocialP Hire.",
    robots: "index, follow",
    ogType: "website",
    indexable: true,
    changefreq: "weekly",
    priority: "0.9",
  },
  {
    path: "/for-creators",
    title: "For Creators — YouTube & Instagram Growth Workspace | SocialP",
    description:
      "Built for YouTubers, Instagram creators, and video storytellers: niche-personalised workflows, keyword intelligence, and editor hiring.",
    robots: "index, follow",
    ogType: "website",
    indexable: true,
    changefreq: "weekly",
    priority: "0.9",
  },
  {
    path: "/for-businesses",
    title: "For Businesses & Agencies — Multi-Brand Campaigns & Talent | SocialP",
    description:
      "Coordinate multi-brand social calendars, team approvals, creator collaborations, and freelance hiring inside one secure business workspace.",
    robots: "index, follow",
    ogType: "website",
    indexable: true,
    changefreq: "weekly",
    priority: "0.9",
  },
  {
    path: "/marketplace",
    title: "SocialP Hire — Freelance Marketplace for Creators & Brands",
    description:
      "Discover and hire specialized video editors, thumbnail designers, and social media strategists with transparent milestone tracking.",
    robots: "index, follow",
    ogType: "website",
    indexable: true,
    changefreq: "weekly",
    priority: "0.8",
  },
  {
    path: "/pricing",
    title: "Pricing & Plans — Free, Creator Pro, Business & Agency | SocialP",
    description:
      "Start free with starter AI credits and personalised workspace setup. Transparent subscription tiers for creators, businesses, and agencies.",
    robots: "index, follow",
    ogType: "website",
    indexable: true,
    changefreq: "weekly",
    priority: "0.8",
  },
  {
    path: "/community",
    title: "Creator Community & Public Profiles | SocialP",
    description:
      "Claim your unique @username, connect with creators and freelancers in your niche, and join moderated community discussions.",
    robots: "index, follow",
    ogType: "website",
    indexable: true,
    changefreq: "weekly",
    priority: "0.8",
  },
  {
    path: "/resources",
    title: "Resources & Creator Guides — SocialP Knowledge Hub",
    description:
      "Practical guides on multi-platform publishing workflows, YouTube SEO fundamentals, creator-editor collaboration, and brand media kits.",
    robots: "index, follow",
    ogType: "article",
    indexable: true,
    changefreq: "weekly",
    priority: "0.8",
  },
];

export const PRIVATE_NOINDEX_ROUTES: RouteSeoMeta[] = [
  {
    path: "/login",
    title: "Login | SocialP",
    description: "Sign in to your SocialP workspace.",
    robots: "noindex, nofollow",
    indexable: false,
  },
  {
    path: "/signup",
    title: "Sign Up | SocialP",
    description: "Create a SocialP account with email or mobile verification.",
    robots: "noindex, nofollow",
    indexable: false,
  },
  {
    path: "/forgot-password",
    title: "Recover Password | SocialP",
    description: "Reset your SocialP password securely via OTP.",
    robots: "noindex, nofollow",
    indexable: false,
  },
  {
    path: "/onboarding",
    title: "Workspace Onboarding | SocialP",
    description: "Personalise your SocialP account.",
    robots: "noindex, nofollow",
    indexable: false,
  },
  {
    path: "/dashboard",
    title: "Dashboard | SocialP",
    description: "Authenticated SocialP dashboard.",
    robots: "noindex, nofollow",
    indexable: false,
  },
  {
    path: "/profile",
    title: "Profile Settings | SocialP",
    description: "Manage your SocialP profile and privacy settings.",
    robots: "noindex, nofollow",
    indexable: false,
  },
  {
    path: "/super-admin/analytics",
    title: "Super Admin Growth Analytics | SocialP",
    description: "Restricted SocialP platform administration.",
    robots: "noindex, nofollow",
    indexable: false,
  },
];

export function resolveRouteSeo(pathname: string, origin = getSiteOrigin()): RouteSeoMeta {
  const normalized = pathname === "/" ? "/" : pathname.replace(/\/+$/, "");
  const all = [...PUBLIC_SEO_ROUTES, ...PRIVATE_NOINDEX_ROUTES];
  const matched = all.find((item) => item.path === normalized);

  if (!matched) {
    return {
      path: normalized,
      title: "Page Not Found (404) | SocialP",
      description: "The requested SocialP page could not be found.",
      robots: "noindex, follow",
      indexable: false,
      jsonLd: [],
    };
  }

  const schemas: Record<string, unknown>[] = [];
  if (matched.indexable) {
    if (matched.path === "/") {
      schemas.push(organizationSchema(origin), websiteSchema(origin), softwareAppSchema(origin));
    } else {
      schemas.push({
        "@context": "https://schema.org",
        "@type": matched.ogType === "article" ? "CollectionPage" : "WebPage",
        name: matched.title,
        description: matched.description,
        url: `${origin}${matched.path}`,
        isPartOf: {
          "@type": "WebSite",
          name: SITE_NAME,
          url: origin,
        },
      });
    }
  }

  return {
    ...matched,
    jsonLd: schemas,
  };
}
