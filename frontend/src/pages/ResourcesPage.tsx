import { Link } from "react-router-dom";
import { PublicLayout } from "@/layouts/PublicLayout";
import { Badge, Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";

const GUIDES = [
  {
    category: "Creator Workflow",
    readTime: "6 min guide",
    title: "Designing a Cross-Platform Short-Form Workflow Without Duplicate Effort",
    summary:
      "How to adapt hooks, captions, aspect ratios, and community posts across YouTube Shorts, Instagram Reels, Facebook, and X while respecting platform-native rules.",
  },
  {
    category: "YouTube SEO",
    readTime: "8 min guide",
    title: "Search Intent vs. Browse CTR: Structuring Titles and Thumbnails for Discovery",
    summary:
      "A practical framework for separating searchable how-to topics from curiosity-driven browse topics, with honest keyword validation practices.",
  },
  {
    category: "Creator Economy",
    readTime: "5 min guide",
    title: "Hiring Your First Video Editor: Scoped Briefs, Turnaround SLAs & Feedback Loops",
    summary:
      "Checklist for creators and businesses onboarding freelance editors and thumbnail designers without messy chat threads or unclear deliverables.",
  },
  {
    category: "Business Marketing",
    readTime: "7 min guide",
    title: "Separating Organic Experiments from Verified Campaign Attribution",
    summary:
      "Why teams should track source-labelled performance separately from AI-generated recommendations when planning seasonal launches.",
  },
];

export function ResourcesPage() {
  return (
    <PublicLayout>
      <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 lg:px-8">
        <div className="max-w-3xl">
          <Badge tone="brand">Knowledge Hub</Badge>
          <h1 className="mt-4 text-3xl font-extrabold tracking-tight sm:text-4xl">
            Creator &amp; Marketing Resources
          </h1>
          <p className="mt-3 text-base leading-relaxed text-slate-600 dark:text-slate-300">
            Original operational guides for creators, freelancers, and marketing teams building
            sustainable audience and business systems.
          </p>
        </div>

        <div className="mt-10 grid gap-6 md:grid-cols-2">
          {GUIDES.map((guide) => (
            <Card key={guide.title} className="flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <Badge tone="neutral">{guide.category}</Badge>
                  <span className="text-xs text-slate-500">{guide.readTime}</span>
                </div>
                <h2 className="mt-3 text-lg font-bold tracking-tight">{guide.title}</h2>
                <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
                  {guide.summary}
                </p>
              </div>
              <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4 text-xs text-slate-500 dark:border-slate-800">
                <span>Editorial Pillar</span>
                <Link
                  to="/signup"
                  className="font-semibold text-brand-600 hover:underline dark:text-brand-400"
                >
                  Apply inside workspace
                </Link>
              </div>
            </Card>
          ))}
        </div>

        <div className="mt-12 rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
          <h2 className="text-lg font-bold">Explore SocialP Modules</h2>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
            Jump directly to platform capabilities tailored to your role.
          </p>
          <div className="mt-4 flex flex-wrap gap-3">
            <Link to="/features">
              <Button variant="outline" size="sm">Features</Button>
            </Link>
            <Link to="/for-creators">
              <Button variant="outline" size="sm">For Creators</Button>
            </Link>
            <Link to="/for-businesses">
              <Button variant="outline" size="sm">For Businesses</Button>
            </Link>
            <Link to="/marketplace">
              <Button variant="outline" size="sm">Marketplace</Button>
            </Link>
          </div>
        </div>
      </div>
    </PublicLayout>
  );
}
