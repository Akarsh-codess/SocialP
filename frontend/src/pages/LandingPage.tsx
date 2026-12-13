import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { animate, motion, useInView, useReducedMotion } from "framer-motion";
import { gsap } from "gsap";
import {
  ArrowDownRight,
  ArrowRight,
  Check,
} from "lucide-react";
import { PhoneArtwork } from "@/components/PhoneArtwork";
import { FocusWorkflowScene } from "@/components/FocusWorkflowScene";
import { BrandLogo, SOCIAL_CHANNELS } from "@/components/BrandLogo";
import { PublicLayout } from "@/layouts/PublicLayout";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { apiRequest } from "@/lib/api";
import type { PublicStats } from "@/types/api";

const PILLARS = [
  { title: "Social Media Management", description: "Plan and manage Reels, Shorts, feed posts, and carousels from one connected workspace.", number: "01", category: "PLAN & PUBLISH", workflow: "Calendar / Reels / Carousels" },
  { title: "AI Content Studio", description: "Build platform-aware captions, hooks, hashtags, scripts, and content calendars with AI.", number: "02", category: "WRITE & REFINE", workflow: "Captions / Hooks / Scripts" },
  { title: "Creator Growth Intelligence", description: "Research keywords, improve titles, and understand performance with source-labelled insights.", number: "03", category: "RESEARCH & LEARN", workflow: "Keywords / Titles / Insights" },
  { title: "SocialP Hire", description: "Find specialist editors, thumbnail designers, and social media managers for your next brief.", number: "04", category: "FIND YOUR PEOPLE", workflow: "Editors / Designers / Managers" },
  { title: "Creator Communities", description: "Meet people in your niche, build a public profile, and open new collaboration paths.", number: "05", category: "MEET & COLLABORATE", workflow: "Profiles / Interests / Projects" },
  { title: "Built for Trust", description: "Thoughtful account security, privacy controls, and transparent platform reporting.", number: "06", category: "PRIVACY & CONTROL", workflow: "Account / Privacy / Safety" },
];

function AnimatedMetric({ value, delay, reduceMotion }: { value: number; delay: number; reduceMotion: boolean }) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true, amount: 0.65 });
  const [displayValue, setDisplayValue] = useState(reduceMotion ? value : 0);

  useEffect(() => {
    if (!inView) return;
    if (reduceMotion) {
      setDisplayValue(value);
      return;
    }
    const controls = animate(0, value, {
      duration: 1.15,
      delay,
      ease: [0.16, 1, 0.3, 1],
      onUpdate: (latest) => setDisplayValue(Math.round(latest)),
    });
    return () => controls.stop();
  }, [delay, inView, reduceMotion, value]);

  return <span ref={ref}>{displayValue.toLocaleString()}</span>;
}

export function LandingPage() {
  const rootRef = useRef<HTMLDivElement>(null);
  const reduceMotion = useReducedMotion();
  const { data: stats, isLoading: statsLoading, isError: statsError } = useQuery({
    queryKey: ["public-platform-stats"],
    queryFn: async () => (await apiRequest<PublicStats>("/public/stats")).data,
    staleTime: 60_000,
    retry: false,
  });

  useEffect(() => {
    if (reduceMotion || !rootRef.current) return;
    const ctx = gsap.context(() => {
      gsap.fromTo(
        ".hero-title-line",
        { yPercent: 110, autoAlpha: 0 },
        { yPercent: 0, autoAlpha: 1, duration: 0.9, stagger: 0.1, ease: "power3.out", delay: 0.12 },
      );
      gsap.fromTo(
        ".platform-tile",
        { y: 14, autoAlpha: 0 },
        { y: 0, autoAlpha: 1, duration: 0.65, stagger: 0.08, ease: "power2.out", delay: 0.35 },
      );
    }, rootRef);
    return () => ctx.revert();
  }, [reduceMotion]);

  const statItems = stats ? [
    { label: "Registered creators", value: stats.registered_creators, note: "Creator accounts" },
    { label: "Monthly active", value: stats.monthly_active_users_30d, note: "Distinct users · last 30 days" },
    { label: "Page views", value: stats.total_page_views_30d, note: "Valid page views · last 30 days" },
  ] : [];

  return (
    <PublicLayout>
      <div ref={rootRef}>
        <motion.section
          className="showroom-hero"
          initial={reduceMotion ? false : { opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.45, ease: "easeOut" }}
        >
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="showroom-hero-grid">
              <div className="showroom-hero-copy">
                <span className="showroom-kicker"><span className="h-2 w-2 rounded-full bg-black" /> SOCIALP FOR CREATORS &amp; BUSINESSES</span>
                <h1 aria-label="Create. Share. Grow.">
                  <span className="hero-title-clip"><span className="hero-title-line">Create.</span></span>
                  <span className="hero-title-clip"><span className="hero-title-line">Share.</span></span>
                  <span className="hero-title-clip"><span className="hero-title-line">Grow.</span></span>
                </h1>
                <p>Plan your content, find your people, and build a more consistent presence from one clear workspace.</p>
                <div className="hero-actions">
                  <Link to="/signup"><Button size="lg">Build your workspace <ArrowRight className="h-4 w-4" /></Button></Link>
                  <Link to="/features"><Button variant="outline" size="lg">Explore SocialP <ArrowDownRight className="h-4 w-4" /></Button></Link>
                </div>
                <div className="mt-7 flex flex-wrap gap-x-5 gap-y-2 text-xs text-slate-600">
                  <span className="inline-flex items-center gap-1.5"><Check className="h-4 w-4" /> Creator-first tools</span>
                  <span className="inline-flex items-center gap-1.5"><Check className="h-4 w-4" /> Clear, honest analytics</span>
                  <span className="inline-flex items-center gap-1.5"><Check className="h-4 w-4" /> Start free</span>
                </div>
              </div>
              <div className="hero-visual-column">
                <PhoneArtwork />
                <aside className="platform-rail" aria-label="Social platforms supported by SocialP">
                  <span className="eyebrow">YOUR PLATFORM MIX</span>
                  <h2>One plan.<br />Every feed.</h2>
                  <p>Prepare content for all your channels from one SocialP workspace.</p>
                  <div className="platform-grid">
                    {SOCIAL_CHANNELS.map(({ name, icon }) => (
                      <div className={`platform-tile platform-${name.toLowerCase().replace(/[^a-z]/g, "")}`} key={name}>
                        <span className="platform-logo"><BrandLogo icon={icon} /></span>
                        <span>{name === "X" ? "X / Twitter" : name}</span>
                      </div>
                    ))}
                  </div>
                  <span className="platform-rail-caption">FIVE CHANNELS · ONE WORKSPACE</span>
                </aside>
              </div>
            </div>
          </div>
        </motion.section>

        <div className="ticker-band" aria-hidden="true">
          <div className="ticker-track"><div>CREATE WITH INTENTION <b>·</b> GROW WITH CLARITY <b>·</b> FIND YOUR PEOPLE <b>·</b> BUILD WHAT’S NEXT <b>·</b></div><div>CREATE WITH INTENTION <b>·</b> GROW WITH CLARITY <b>·</b> FIND YOUR PEOPLE <b>·</b> BUILD WHAT’S NEXT <b>·</b></div></div>
        </div>

        <motion.section className="editorial-section mx-auto max-w-7xl px-4 sm:px-6 lg:px-8" initial={reduceMotion ? false : { opacity: 0, y: 24 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, amount: 0.12 }} transition={{ duration: 0.65, ease: [0.22, 1, 0.36, 1] }}>
          <div className="section-heading">
            <div><span className="eyebrow">A BETTER WAY TO WORK</span><h2>Everything moves<br />together.</h2></div>
            <p>SocialP brings your everyday creator and business workflows under one roof, so ideas have a clearer path from first draft to real momentum.</p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {PILLARS.map((item) => <Card key={item.title} className="pillar-card feature-card"><div className="feature-card-top"><span className="feature-number">{item.number}</span><span className="feature-category">{item.category}</span></div><div className="feature-card-copy"><h3>{item.title}</h3><p>{item.description}</p></div><div className="feature-card-workflow"><span>IN THE MIX</span><p>{item.workflow}</p></div></Card>)}
          </div>
        </motion.section>

        <motion.section className="focus-workflow-section editorial-section" initial={reduceMotion ? false : { opacity: 0, y: 24 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, amount: 0.08 }} transition={{ duration: 0.65, ease: [0.22, 1, 0.36, 1] }}>
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="focus-workflow-intro">
              <div><span className="showroom-kicker">YOUR WORK, IN FOCUS</span><h2>Less juggling.<br />More making.</h2></div>
              <div><p>Bring your ideas, drafts, collaborators, and channel plans into one clear workspace. Watch the loose ends find their place.</p><Link to="/for-creators" className="focus-workflow-link">See how it works <ArrowRight className="h-4 w-4" /></Link></div>
            </div>
            <FocusWorkflowScene />
          </div>
        </motion.section>

        <motion.section aria-labelledby="platform-metrics-heading" className="metric-section editorial-section mx-auto max-w-7xl px-4 sm:px-6 lg:px-8" initial={reduceMotion ? false : { opacity: 0, y: 24 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, amount: 0.12 }} transition={{ duration: 0.65, ease: [0.22, 1, 0.36, 1] }}>
          <div className="section-heading metric-section-heading">
            <div><span className="eyebrow">THE PLATFORM, AS IT IS</span><h2 id="platform-metrics-heading">Real numbers.<br />No guesswork.</h2><p>Activity counts from the platform, with clear reporting periods and no invented growth claims.</p></div>
            <p className="metric-intro-side">An honest snapshot of the people and activity behind SocialP.</p>
          </div>

          <div className="metrics-console" aria-live="polite">
            <div className="metrics-console-topline"><span>PUBLIC PLATFORM DATA</span>
              {statsLoading ? <span className="metric-data-status"><i className="metric-status-loading" /> CONNECTING TO PLATFORM DATA</span>
                : statsError || !stats ? <span className="metric-data-status metric-status-preview"><i /> SAMPLE WORKSPACE PREVIEW</span>
                  : <span className="metric-data-status"><i className="metric-status-ready" /> UPDATED <time dateTime={stats.last_updated}>{new Date(stats.last_updated).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}</time></span>}
            </div>

            {statsLoading ? (
              <div className="metrics-console-body metrics-loading-state" aria-label="Loading platform metrics">
                <div className="metric-primary"><span className="metric-label">REGISTERED USERS · ALL TIME</span><span className="metric-skeleton metric-skeleton-primary" /><span className="metric-skeleton metric-skeleton-copy" /></div>
                <div className="metric-support-list">{[0, 1, 2].map((item) => <div className="metric-support-row" key={item}><span className="metric-skeleton metric-skeleton-number" /><span className="metric-skeleton metric-skeleton-copy" /></div>)}</div>
              </div>
            ) : statsError || !stats ? (
              <div className="metrics-preview">
                <div className="metrics-preview-copy"><span className="metric-label">PRODUCT PREVIEW · SAMPLE WORKSPACE</span><h3>Your whole social workflow,<br />in one clear view.</h3><p>Plan the week, coordinate every channel, and see what needs your attention next.</p><Link to="/features">Explore the workspace <ArrowRight className="h-4 w-4" /></Link></div>
                <div className="metrics-preview-board" aria-label="Illustrative SocialP workspace preview">
                  <div className="metrics-preview-board-head"><span>THIS WEEK</span><span>WORKSPACE PREVIEW</span></div>
                  <div className="metrics-preview-item"><span className="metrics-preview-icon"><Check size={15} /></span><span><b>Content plan</b><small>Drafts and publishing calendar</small></span><span className="metrics-preview-pill">IN FLOW</span></div>
                  <div className="metrics-preview-item"><span className="metrics-preview-icon"><ArrowRight size={15} /></span><span><b>Channel mix</b><small>One plan across your platforms</small></span><div className="metrics-preview-channels">{SOCIAL_CHANNELS.map(({ name, icon }) => <BrandLogo key={name} icon={icon} />)}</div></div>
                  <div className="metrics-preview-item"><span className="metrics-preview-icon"><Check size={15} /></span><span><b>Next up</b><small>Review a draft with your team</small></span><span className="metrics-preview-pill metrics-preview-pill-muted">READY</span></div>
                </div>
              </div>
            ) : (
              <div className="metrics-console-body">
                <div className="metric-primary"><span className="metric-label">REGISTERED USERS · ALL TIME</span><strong className="metric-primary-number"><AnimatedMetric value={stats.total_registered_users} delay={0} reduceMotion={Boolean(reduceMotion)} /></strong><p>Creators and businesses who have joined SocialP.</p><span className="metric-primary-period">REPORTING PERIOD <b>{stats.reporting_period.accounts}</b></span></div>
                <div className="metric-support-list">
                  {statItems.map((item, index) => <motion.div className="metric-support-row" key={item.label} initial={reduceMotion ? false : { opacity: 0, x: 18 }} whileInView={{ opacity: 1, x: 0 }} viewport={{ once: true, amount: 0.7 }} transition={{ duration: 0.5, delay: reduceMotion ? 0 : 0.16 + index * 0.12, ease: [0.22, 1, 0.36, 1] }}><strong><AnimatedMetric value={item.value} delay={0.15 + index * 0.12} reduceMotion={Boolean(reduceMotion)} /></strong><span><b>{item.label}</b><small>{item.note}</small></span></motion.div>)}
                </div>
              </div>
            )}

            <motion.div className="metrics-console-rule" initial={reduceMotion ? false : { scaleX: 0 }} whileInView={{ scaleX: 1 }} viewport={{ once: true, amount: 0.75 }} transition={{ duration: 0.9, delay: 0.1, ease: [0.22, 1, 0.36, 1] }} />
            <div className="metrics-console-footnote">{statsError || !stats ? "ILLUSTRATIVE WORKSPACE PREVIEW · LIVE PLATFORM COUNTS APPEAR WHEN AVAILABLE." : !stats.has_real_activity ? "SocialP is just getting started. These figures show recorded activity only." : `ACTIVITY PERIOD · ${stats.reporting_period.activity_and_traffic}`}</div>
          </div>
        </motion.section>

        <motion.section className="mx-auto max-w-7xl px-4 pb-20 sm:px-6 lg:px-8" initial={reduceMotion ? false : { opacity: 0, y: 24 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, amount: 0.12 }} transition={{ duration: 0.65, ease: [0.22, 1, 0.36, 1] }}>
          <motion.div className="dark-cta flex flex-col justify-between gap-7 sm:flex-row sm:items-center" whileHover={reduceMotion ? undefined : { y: -4 }} transition={{ duration: 0.28, ease: "easeOut" }}><div><span className="showroom-kicker">START WHERE YOU ARE</span><h2 className="mt-5">Make room for your next idea.</h2><p className="mt-3 max-w-xl">Create your free account and make SocialP your home base for what comes next.</p></div><Link to="/signup" className="cta-account-link shrink-0"><Button size="lg" className="cta-account-button">Create your account <ArrowRight className="h-4 w-4" /></Button></Link></motion.div>
        </motion.section>
      </div>
    </PublicLayout>
  );
}
