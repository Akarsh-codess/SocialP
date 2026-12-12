import { Link } from "react-router-dom";
import { PublicLayout } from "@/layouts/PublicLayout";
import { Button } from "@/components/ui/Button";

export function NotFoundPage() {
  return (
    <PublicLayout>
      <div className="mx-auto flex max-w-2xl flex-col items-center px-4 py-24 text-center sm:px-6">
        <p className="text-sm font-semibold uppercase tracking-widest text-brand-600 dark:text-brand-400">
          404 — Not Found
        </p>
        <h1 className="mt-3 text-3xl font-extrabold tracking-tight sm:text-4xl">
          This page doesn&apos;t exist
        </h1>
        <p className="mt-3 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
          The link you followed may be outdated or mistyped. Explore SocialP&apos;s public pages
          below.
        </p>
        <div className="mt-8 flex flex-wrap justify-center gap-3">
          <Link to="/">
            <Button>Back to Home</Button>
          </Link>
          <Link to="/features">
            <Button variant="outline">Explore Features</Button>
          </Link>
          <Link to="/resources">
            <Button variant="ghost">Resources</Button>
          </Link>
        </div>
      </div>
    </PublicLayout>
  );
}
