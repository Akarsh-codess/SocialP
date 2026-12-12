import { renderToString } from "react-dom/server";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StaticRouter } from "react-router-dom/server";
import { AuthProvider } from "@/contexts/AuthContext";
import { ThemeProvider } from "@/contexts/ThemeContext";
import { AppRoutes } from "@/App";
import { PUBLIC_SEO_ROUTES, resolveRouteSeo, resolveSiteOrigin } from "@/seo/routeMeta";

export { PUBLIC_SEO_ROUTES, resolveRouteSeo, resolveSiteOrigin };

export function renderRouteHtml(urlPath: string): string {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return renderToString(
    <ThemeProvider>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <StaticRouter location={urlPath}>
            <AppRoutes />
          </StaticRouter>
        </AuthProvider>
      </QueryClientProvider>
    </ThemeProvider>,
  );
}
