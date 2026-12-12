import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { build } from "vite";

const FRONTEND_DIR = path.resolve(import.meta.dirname, "..");
const DIST_DIR = path.join(FRONTEND_DIR, "dist");
const SSR_OUT_DIR = path.join(FRONTEND_DIR, ".prerender-tmp");

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function buildHeadTags(meta, siteOrigin) {
  const canonicalUrl = `${siteOrigin}${meta.path === "/" ? "/" : meta.path}`;
  const jsonLdScripts = (meta.jsonLd || [])
    .map(
      (schema) =>
        `    <script type="application/ld+json" data-socialp-jsonld="true">${JSON.stringify(schema)}</script>`,
    )
    .join("\n");

  return [
    `    <title>${escapeHtml(meta.title)}</title>`,
    `    <meta name="description" content="${escapeHtml(meta.description)}" />`,
    `    <meta name="robots" content="${escapeHtml(meta.robots)}" />`,
    `    <link rel="canonical" href="${escapeHtml(canonicalUrl)}" />`,
    `    <meta property="og:site_name" content="SocialP" />`,
    `    <meta property="og:title" content="${escapeHtml(meta.title)}" />`,
    `    <meta property="og:description" content="${escapeHtml(meta.description)}" />`,
    `    <meta property="og:type" content="${escapeHtml(meta.ogType || "website")}" />`,
    `    <meta property="og:url" content="${escapeHtml(canonicalUrl)}" />`,
    `    <meta name="twitter:card" content="summary_large_image" />`,
    `    <meta name="twitter:title" content="${escapeHtml(meta.title)}" />`,
    `    <meta name="twitter:description" content="${escapeHtml(meta.description)}" />`,
    jsonLdScripts,
  ]
    .filter(Boolean)
    .join("\n");
}

function injectRouteIntoTemplate(templateHtml, meta, renderedBody, siteOrigin) {
  let html = templateHtml;
  // Strip existing default title and description before inserting route-specific SEO tags
  html = html.replace(/<title>[\s\S]*?<\/title>/i, "");
  html = html.replace(/<meta\s+name="description"[\s\S]*?\/>/i, "");
  html = html.replace("</head>", `${buildHeadTags(meta, siteOrigin)}\n  </head>`);
  html = html.replace('<div id="root"></div>', `<div id="root">${renderedBody}</div>`);
  return html;
}

async function run() {
  const templateHtml = fs.readFileSync(path.join(DIST_DIR, "index.html"), "utf-8");

  await build({
    root: FRONTEND_DIR,
    logLevel: "silent",
    build: {
      ssr: "src/entry-prerender.tsx",
      outDir: ".prerender-tmp",
      emptyOutDir: true,
    },
  });

  const entryFile = path.join(SSR_OUT_DIR, "entry-prerender.js");
  const ssrModule = await import(pathToFileURL(entryFile).href);
  const { PUBLIC_SEO_ROUTES, resolveRouteSeo, resolveSiteOrigin, renderRouteHtml } = ssrModule;

  const SITE_ORIGIN = resolveSiteOrigin({
    viteSiteUrl: process.env.VITE_SITE_URL,
    vercelProdUrl: process.env.VERCEL_PROJECT_PRODUCTION_URL,
    vercelUrl: process.env.VERCEL_URL,
  });

  // Keep a clean SPA shell for private/authenticated routes (with noindex default)
  const privateShellHtml = templateHtml.replace(
    "</head>",
    '    <meta name="robots" content="noindex, nofollow" />\n  </head>',
  );
  fs.writeFileSync(path.join(DIST_DIR, "app-shell.html"), privateShellHtml, "utf-8");

  for (const route of PUBLIC_SEO_ROUTES) {
    const meta = resolveRouteSeo(route.path, SITE_ORIGIN);
    const bodyHtml = renderRouteHtml(route.path);
    const finalHtml = injectRouteIntoTemplate(templateHtml, meta, bodyHtml, SITE_ORIGIN);

    if (route.path === "/") {
      fs.writeFileSync(path.join(DIST_DIR, "index.html"), finalHtml, "utf-8");
    } else {
      const targetDir = path.join(DIST_DIR, route.path.replace(/^\/+/, ""));
      fs.mkdirSync(targetDir, { recursive: true });
      fs.writeFileSync(path.join(targetDir, "index.html"), finalHtml, "utf-8");
    }
  }

  // Generate sitemap.xml containing ONLY indexable public pages
  const today = new Date().toISOString().split("T")[0];
  const urlEntries = PUBLIC_SEO_ROUTES.filter((r) => r.indexable)
    .map((r) => {
      const loc = `${SITE_ORIGIN}${r.path === "/" ? "/" : r.path}`;
      return [
        "  <url>",
        `    <loc>${escapeHtml(loc)}</loc>`,
        `    <lastmod>${today}</lastmod>`,
        `    <changefreq>${r.changefreq || "weekly"}</changefreq>`,
        `    <priority>${r.priority || "0.8"}</priority>`,
        "  </url>",
      ].join("\n");
    })
    .join("\n");

  const sitemapXml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urlEntries}\n</urlset>\n`;
  fs.writeFileSync(path.join(DIST_DIR, "sitemap.xml"), sitemapXml, "utf-8");

  // Generate robots.txt protecting authenticated & admin routes
  const robotsTxt = [
    "User-agent: *",
    "Allow: /",
    "Disallow: /dashboard",
    "Disallow: /onboarding",
    "Disallow: /profile",
    "Disallow: /super-admin",
    "Disallow: /login",
    "Disallow: /signup",
    "Disallow: /forgot-password",
    "Disallow: /api/",
    "",
    `Sitemap: ${SITE_ORIGIN}/sitemap.xml`,
    "",
  ].join("\n");
  fs.writeFileSync(path.join(DIST_DIR, "robots.txt"), robotsTxt, "utf-8");

  fs.rmSync(SSR_OUT_DIR, { recursive: true, force: true });
  console.log(
    `[seo-build] Prerendered ${PUBLIC_SEO_ROUTES.length} public routes, sitemap.xml, and robots.txt for ${SITE_ORIGIN}`,
  );
}

run().catch((err) => {
  console.error("[seo-build] Failed:", err);
  process.exit(1);
});
