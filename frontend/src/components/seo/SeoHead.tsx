import { useEffect } from "react";
import { useLocation } from "react-router-dom";
import { getSiteOrigin, resolveRouteSeo } from "@/seo/routeMeta";

function upsertMetaTag(attr: "name" | "property", key: string, content: string) {
  let tag = document.head.querySelector(`meta[${attr}="${key}"]`) as HTMLMetaElement | null;
  if (!tag) {
    tag = document.createElement("meta");
    tag.setAttribute(attr, key);
    document.head.appendChild(tag);
  }
  tag.setAttribute("content", content);
}

function upsertCanonical(href: string) {
  let link = document.head.querySelector('link[rel="canonical"]') as HTMLLinkElement | null;
  if (!link) {
    link = document.createElement("link");
    link.setAttribute("rel", "canonical");
    document.head.appendChild(link);
  }
  link.setAttribute("href", href);
}

export function SeoHead() {
  const { pathname } = useLocation();

  useEffect(() => {
    const origin = getSiteOrigin();
    const meta = resolveRouteSeo(pathname, origin);
    const canonicalUrl = `${origin}${meta.path === "/" ? "/" : meta.path}`;

    document.title = meta.title;
    upsertMetaTag("name", "description", meta.description);
    upsertMetaTag("name", "robots", meta.robots);
    upsertCanonical(canonicalUrl);

    // Open Graph
    upsertMetaTag("property", "og:site_name", "SocialP");
    upsertMetaTag("property", "og:title", meta.title);
    upsertMetaTag("property", "og:description", meta.description);
    upsertMetaTag("property", "og:type", meta.ogType || "website");
    upsertMetaTag("property", "og:url", canonicalUrl);

    // Twitter/X Card
    upsertMetaTag("name", "twitter:card", "summary_large_image");
    upsertMetaTag("name", "twitter:title", meta.title);
    upsertMetaTag("name", "twitter:description", meta.description);

    // Structured data JSON-LD
    document.head
      .querySelectorAll('script[data-socialp-jsonld="true"]')
      .forEach((node) => node.remove());

    for (const schema of meta.jsonLd || []) {
      const script = document.createElement("script");
      script.type = "application/ld+json";
      script.dataset.socialpJsonld = "true";
      script.textContent = JSON.stringify(schema);
      document.head.appendChild(script);
    }
  }, [pathname]);

  return null;
}
