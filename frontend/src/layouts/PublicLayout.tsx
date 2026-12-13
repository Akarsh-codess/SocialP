import { useState, type ReactNode } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { motion, useReducedMotion } from "framer-motion";
import { Menu, X } from "lucide-react";
import { BrandLogo, SOCIAL_CHANNELS, SocialPLogo } from "@/components/BrandLogo";
import { useAuth } from "@/contexts/AuthContext";
import { Button } from "@/components/ui/Button";
import { useEffect } from "react";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

const PUBLIC_NAV = [
  { label: "Home", to: "/" },
  { label: "Features", to: "/features" },
  { label: "For Creators", to: "/for-creators" },
  { label: "For Businesses", to: "/for-businesses" },
  { label: "Marketplace", to: "/marketplace" },
  { label: "Pricing", to: "/pricing" },
  { label: "Community", to: "/community" },
  { label: "Resources", to: "/resources" },
];

export function PublicLayout({ children }: { children: ReactNode }) {
  const { pathname } = useLocation();
  const reduceMotion = useReducedMotion();
  const { user } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    gsap.registerPlugin(ScrollTrigger);
    const ctx = gsap.context(() => {
      gsap.utils.toArray<HTMLElement>("main h1:not(.showroom-hero h1), main h2, main h3").forEach((heading) => {
        gsap.fromTo(heading, { y: 24, autoAlpha: 0 }, {
          y: 0, autoAlpha: 1, duration: 0.72, ease: "power3.out",
          scrollTrigger: { trigger: heading, start: "top 88%", once: true },
        });
      });
    });
    return () => ctx.revert();
  }, [pathname]);

  return (
    <div className="public-layout flex min-h-screen flex-col bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <header className="public-header sticky top-0 z-40">
        <div className="public-header-inner mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-8">
          <Link to="/" className="public-brand flex items-center gap-2.5 font-bold tracking-tight">
            <SocialPLogo className="public-brand-logo" />
          </Link>

          <nav aria-label="Primary navigation" className="public-nav hidden items-center gap-1 lg:flex">
            {PUBLIC_NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                className={({ isActive }) =>
                  `rounded-lg px-3 py-2 text-sm font-medium transition ${
                    isActive
                      ? "bg-brand-50 text-brand-700 dark:bg-brand-950/60 dark:text-brand-300"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white"
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="flex items-center gap-2">
            <div className="hidden items-center gap-2 sm:flex">
              {user ? (
                <Link to={user.onboarding_completed ? "/dashboard" : "/onboarding"}>
                  <Button size="sm">Open Workspace</Button>
                </Link>
              ) : (
                <>
                  <Link to="/login">
                    <Button variant="ghost" size="sm">
                      Login
                    </Button>
                  </Link>
                  <Link to="/signup">
                    <Button size="sm">Sign Up</Button>
                  </Link>
                </>
              )}
            </div>

            <button
              type="button"
              onClick={() => setMobileOpen((prev) => !prev)}
              aria-label="Toggle navigation menu"
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 lg:hidden"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {mobileOpen && (
          <div className="border-t border-slate-200 bg-white px-4 py-4 dark:border-slate-800 dark:bg-slate-950 lg:hidden">
            <nav className="flex flex-col gap-1">
              {PUBLIC_NAV.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === "/"}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    `rounded-lg px-3 py-2 text-sm font-medium ${
                      isActive
                        ? "bg-brand-50 text-brand-700 dark:bg-brand-950/60 dark:text-brand-300"
                        : "text-slate-700 dark:text-slate-300"
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
              <div className="mt-3 flex gap-2 border-t border-slate-200 pt-3 dark:border-slate-800">
                {user ? (
                  <Link
                    to={user.onboarding_completed ? "/dashboard" : "/onboarding"}
                    className="w-full"
                    onClick={() => setMobileOpen(false)}
                  >
                    <Button className="w-full">Open Workspace</Button>
                  </Link>
                ) : (
                  <>
                    <Link to="/login" className="flex-1" onClick={() => setMobileOpen(false)}>
                      <Button variant="outline" className="w-full">
                        Login
                      </Button>
                    </Link>
                    <Link to="/signup" className="flex-1" onClick={() => setMobileOpen(false)}>
                      <Button className="w-full">Sign Up</Button>
                    </Link>
                  </>
                )}
              </div>
            </nav>
          </div>
        )}
      </header>

      <motion.main
        key={pathname}
        className="flex-1"
        initial={reduceMotion ? false : { opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
      >{children}</motion.main>

      <footer className="public-footer">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="footer-main">
            <div className="footer-brand-block">
              <Link to="/" className="footer-wordmark"><SocialPLogo className="footer-brand-logo" /></Link>
              <p>A home base for the work behind your social presence.</p>
              <div className="footer-channel-row" aria-label="Social channels">
                {SOCIAL_CHANNELS.map(({ name, icon }) => <span key={name} title={name}><BrandLogo icon={icon} className="h-4 w-4" /></span>)}
              </div>
            </div>
            <div className="footer-link-group"><p>EXPLORE</p><Link to="/features">Features</Link><Link to="/pricing">Pricing</Link><Link to="/resources">Resources</Link><Link to="/community">Community</Link></div>
            <div className="footer-link-group"><p>FOR YOU</p><Link to="/for-creators">Creators</Link><Link to="/for-businesses">Businesses</Link><Link to="/marketplace">Marketplace</Link></div>
            <div className="footer-link-group"><p>YOUR ACCOUNT</p><Link to="/signup">Create account</Link><Link to="/login">Log in</Link></div>
          </div>
          <div className="footer-bottom"><span>© {new Date().getFullYear()} SocialP</span><span>Make good work. Find your people.</span><Link to="/">Back to top ↑</Link></div>
        </div>
      </footer>
    </div>
  );
}
