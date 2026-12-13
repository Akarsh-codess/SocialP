import { useEffect, useMemo, useState, type ReactNode } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { motion, useReducedMotion } from "framer-motion";
import {
  BarChart3,
  Bell,
  Compass,
  LayoutDashboard,
  LogOut,
  Menu,
  Search,
  UserCircle,
  X,
} from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { SocialPLogo } from "@/components/BrandLogo";
import { Badge } from "@/components/ui/Card";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

export function DashboardLayout({ children }: { children: ReactNode }) {
  const { pathname } = useLocation();
  const reduceMotion = useReducedMotion();
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchFocused, setSearchFocused] = useState(false);

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    gsap.registerPlugin(ScrollTrigger);
    const ctx = gsap.context(() => {
      gsap.utils.toArray<HTMLElement>("main h1, main h2, main h3").forEach((heading) => {
        gsap.fromTo(heading, { y: 20, autoAlpha: 0 }, {
          y: 0, autoAlpha: 1, duration: 0.65, ease: "power3.out",
          scrollTrigger: { trigger: heading, start: "top 90%", once: true },
        });
      });
    });
    return () => ctx.revert();
  }, [pathname]);

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const navItems = useMemo(() => {
    const items = [
      { label: "Overview", to: "/dashboard", icon: LayoutDashboard, keywords: "dashboard home feed checklist credits" },
      { label: "Profile & Niche", to: "/profile", icon: UserCircle, keywords: "username bio skills privacy account" },
      { label: "Onboarding Setup", to: "/onboarding", icon: Compass, keywords: "niche platforms goals account type" },
    ];
    if (user?.role === "super_admin") {
      items.push({
        label: "Admin Analytics",
        to: "/super-admin/analytics",
        icon: BarChart3,
        keywords: "super admin growth metrics retention errors jobs",
      });
    }
    return items;
  }, [user?.role]);

  const filteredRoutes = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return [];
    return navItems.filter(
      (item) =>
        item.label.toLowerCase().includes(q) ||
        item.keywords.toLowerCase().includes(q) ||
        item.to.toLowerCase().includes(q),
    );
  }, [navItems, searchQuery]);

  const handleSearchSelect = (to: string) => {
    setSearchQuery("");
    setSearchFocused(false);
    navigate(to);
  };

  const SidebarBody = () => (
    <div className="flex h-full flex-col justify-between p-4">
      <div>
        <Link to="/dashboard" className="mb-6 flex items-center gap-2.5 px-2 font-bold">
          <SocialPLogo className="dashboard-brand-logo" />
        </Link>

        <nav aria-label="Workspace navigation" className="space-y-1">
          {navItems
            .filter((item) => item.to !== "/onboarding")
            .map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={() => setSidebarOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                      isActive
                        ? "bg-brand-50 text-brand-700 dark:bg-brand-950/60 dark:text-brand-300"
                        : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                    }`
                  }
                >
                  <Icon className="h-4 w-4" />
                  {item.label}
                </NavLink>
              );
            })}
        </nav>

        <div className="mt-6 rounded-xl border border-slate-200 bg-slate-50 p-3.5 dark:border-slate-800 dark:bg-slate-900/60">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Plan
            </span>
            <Badge tone="brand">{(user?.subscription_tier || "free").toUpperCase()}</Badge>
          </div>
          <p className="mt-2 text-sm font-semibold">
            {user?.ai_credits_balance ?? 0} AI Credits
          </p>
          <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
            Role: {user?.account_type || "unassigned"}
          </p>
        </div>
      </div>

      <div className="border-t border-slate-200 pt-4 dark:border-slate-800">
        <button
          type="button"
          onClick={handleLogout}
          className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-rose-600 hover:bg-rose-50 dark:text-rose-400 dark:hover:bg-rose-950/30"
        >
          <LogOut className="h-4 w-4" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="workspace-shell flex min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <aside className="workspace-sidebar hidden w-64 shrink-0 border-r border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-950 md:block">
        <SidebarBody />
      </aside>

      {sidebarOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div
            className="fixed inset-0 bg-slate-900/50"
            onClick={() => setSidebarOpen(false)}
          />
          <aside className="workspace-sidebar relative z-10 w-64 bg-white dark:bg-slate-950">
            <button
              type="button"
              aria-label="Close sidebar"
              onClick={() => setSidebarOpen(false)}
              className="absolute right-3 top-4 rounded-lg p-1.5 text-slate-500"
            >
              <X className="h-5 w-5" />
            </button>
            <SidebarBody />
          </aside>
        </div>
      )}

      <div className="workspace-content flex min-w-0 flex-1 flex-col">
        <header className="workspace-topbar sticky top-0 z-30 flex items-center justify-between gap-4 border-b border-slate-200 bg-white/90 px-4 py-3 backdrop-blur dark:border-slate-800 dark:bg-slate-950/90 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              aria-label="Open sidebar"
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 md:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="relative hidden sm:block">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="search"
                aria-label="Jump to workspace page"
                placeholder="Jump to workspace page..."
                value={searchQuery}
                onFocus={() => setSearchFocused(true)}
                onBlur={() => setTimeout(() => setSearchFocused(false), 150)}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Escape") {
                    setSearchQuery("");
                    setSearchFocused(false);
                  } else if (e.key === "Enter" && filteredRoutes.length > 0) {
                    e.preventDefault();
                    handleSearchSelect(filteredRoutes[0].to);
                  }
                }}
                className="w-64 rounded-lg border border-slate-200 bg-slate-50 py-1.5 pl-9 pr-3 text-sm focus:border-brand-500 focus:outline-none dark:border-slate-800 dark:bg-slate-900"
              />
              {searchFocused && searchQuery.trim() && (
                <div
                  role="listbox"
                  aria-label="Workspace navigation results"
                  className="absolute left-0 top-10 z-50 w-72 rounded-xl border border-slate-200 bg-white p-1.5 shadow-lg dark:border-slate-800 dark:bg-slate-900"
                >
                  {filteredRoutes.length === 0 ? (
                    <p className="px-3 py-2 text-xs text-slate-500">
                      No matching workspace pages
                    </p>
                  ) : (
                    filteredRoutes.map((item) => {
                      const Icon = item.icon;
                      return (
                        <button
                          key={item.to}
                          type="button"
                          onMouseDown={(e) => {
                            e.preventDefault();
                            handleSearchSelect(item.to);
                          }}
                          className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-sm hover:bg-slate-100 dark:hover:bg-slate-800"
                        >
                          <Icon className="h-4 w-4 text-brand-600" />
                          <span>{item.label}</span>
                        </button>
                      );
                    })
                  )}
                </div>
              )}
            </div>
          </div>

          <div className="relative flex items-center gap-2">
            <button
              type="button"
              onClick={() => setNotificationsOpen((v) => !v)}
              aria-label="Notifications"
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              <Bell className="h-5 w-5" />
            </button>

            {notificationsOpen && (
              <div className="absolute right-0 top-12 w-72 rounded-xl border border-slate-200 bg-white p-4 shadow-lg dark:border-slate-800 dark:bg-slate-900">
                <p className="text-sm font-semibold">Notifications</p>
                <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
                  No new notifications yet. Activity alerts from publishing, community, and hiring will appear here.
                </p>
              </div>
            )}

            <Link
              to="/profile"
              className="ml-1 flex items-center gap-2 rounded-lg border border-slate-200 px-2.5 py-1.5 text-sm font-medium hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-900"
            >
              <span className="flex h-6 w-6 items-center justify-center rounded-full bg-brand-600 text-xs font-bold text-white">
                {user?.name?.charAt(0).toUpperCase() || "S"}
              </span>
              <span className="hidden sm:inline">{user?.name}</span>
            </Link>
          </div>
        </header>

        <motion.main
          key={pathname}
          className="workspace-content flex-1 p-4 sm:p-6 lg:p-8"
          initial={reduceMotion ? false : { opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
        >{children}</motion.main>
      </div>
    </div>
  );
}
