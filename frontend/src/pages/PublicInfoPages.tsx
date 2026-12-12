import { Link } from "react-router-dom";
import { PublicLayout } from "@/layouts/PublicLayout";
import { Badge, Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";

interface MarketingPageProps {
  badge: string;
  title: string;
  subtitle: string;
  highlights: { title: string; detail: string; status: string }[];
}

export function MarketingInfoPage({ badge, title, subtitle, highlights }: MarketingPageProps) {
  return (
    <PublicLayout>
      <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 lg:px-8">
        <div className="max-w-3xl">
          <Badge tone="brand">{badge}</Badge>
          <h1 className="mt-4 text-3xl font-extrabold tracking-tight sm:text-4xl">{title}</h1>
          <p className="mt-3 text-base leading-relaxed text-slate-600 dark:text-slate-300">
            {subtitle}
          </p>
        </div>

        <div className="mt-10 grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {highlights.map((h) => (
            <Card key={h.title}>
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-base font-semibold">{h.title}</h2>
                <Badge tone={h.status === "Live" ? "success" : "neutral"}>{h.status}</Badge>
              </div>
              <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
                {h.detail}
              </p>
            </Card>
          ))}
        </div>

        <div className="mt-12 flex flex-wrap gap-3">
          <Link to="/signup">
            <Button>Create Account</Button>
          </Link>
          <Link to="/pricing">
            <Button variant="outline">View Plans</Button>
          </Link>
        </div>
      </div>
    </PublicLayout>
  );
}

export function PricingPage() {
  const plans = [
    {
      name: "Free",
      price: "Free",
      description: "Personalised creator/business workspace, profile, and starter AI credits.",
      features: [
        "Email or mobile OTP account",
        "Personalised cold-start dashboard",
        "25 starter AI credits",
        "Basic community profile",
      ],
      cta: "Start Free",
    },
    {
      name: "Creator Pro",
      price: "Roadmap (Phase 10)",
      description: "Advanced AI Content Studio, growth intelligence, and cross-platform analytics.",
      features: [
        "Higher AI credit allowance",
        "YouTube keyword & SEO intelligence",
        "Multi-platform scheduling",
        "Advanced performance insights",
      ],
      cta: "Join Early Access",
    },
    {
      name: "Business & Agency",
      price: "Roadmap (Phase 10)",
      description: "Multi-brand workspaces, team RBAC, campaign calendars, and SocialP Hire tools.",
      features: [
        "Multi-brand & client workspaces",
        "Team approvals & role permissions",
        "Campaign analytics & reporting",
        "Creator collaboration workflows",
      ],
      cta: "Create Business Account",
    },
  ];

  return (
    <PublicLayout>
      <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl text-center">
          <Badge tone="brand">Transparent Pricing</Badge>
          <h1 className="mt-4 text-3xl font-extrabold tracking-tight sm:text-4xl">
            Plans built for every stage of growth
          </h1>
          <p className="mt-3 text-slate-600 dark:text-slate-300">
            Start free in Phase 1. Paid subscriptions via Telegram Stars and Indian payment gateways
            launch after merchant verification in Phase 10.
          </p>
        </div>

        <div className="mt-12 grid gap-6 lg:grid-cols-3">
          {plans.map((plan) => (
            <Card key={plan.name} className="flex flex-col justify-between">
              <div>
                <h2 className="text-xl font-bold">{plan.name}</h2>
                <p className="mt-2 text-2xl font-extrabold text-brand-600 dark:text-brand-400">
                  {plan.price}
                </p>
                <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
                  {plan.description}
                </p>
                <ul className="mt-6 space-y-2.5 text-sm text-slate-700 dark:text-slate-300">
                  {plan.features.map((f) => (
                    <li key={f} className="flex items-center gap-2">
                      <span className="h-1.5 w-1.5 rounded-full bg-brand-600" />
                      {f}
                    </li>
                  ))}
                </ul>
              </div>
              <Link to="/signup" className="mt-8 block">
                <Button className="w-full" variant={plan.name === "Free" ? "primary" : "outline"}>
                  {plan.cta}
                </Button>
              </Link>
            </Card>
          ))}
        </div>
      </div>
    </PublicLayout>
  );
}
