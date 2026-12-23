"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  BarChart3,
  BookOpen,
  Clock,
  ExternalLink,
  FileText,
  FlaskConical,
  LayoutGrid,
  Menu,
  Settings,
  X,
} from "lucide-react";
import { GitHubMark, LabLogo } from "./BrandMarks";

const GITHUB_REPO_URL = "https://github.com/SusmitChoudhury/Python-Engineering-Lab";

const NAV_GROUPS = [
  {
    title: "Explore",
    items: [
      { href: "/", label: "Overview", icon: LayoutGrid },
      { href: "/experiments/", label: "Experiment Library", icon: FlaskConical },
      { href: "/benchmarks/", label: "Speed Benchmarks", icon: BarChart3 },
    ],
  },
  {
    title: "Live Engine",
    items: [
      { href: "/automation/", label: "Automation Schedule", icon: Clock },
      { href: "/reports/", label: "Generated Reports", icon: FileText },
      { href: "/history/", label: "Run History", icon: Activity },
    ],
  },
  {
    title: "Guide & Setup",
    items: [
      { href: "/docs/", label: "How It Works", icon: BookOpen },
      { href: "/settings/", label: "Settings", icon: Settings },
    ],
  },
];

function isRouteActive(pathname: string, href: string): boolean {
  const normPath = pathname.endsWith("/") ? pathname : `${pathname}/`;
  const normHref = href.endsWith("/") ? href : `${href}/`;
  if (normHref === "/") return normPath === "/";
  return normPath.startsWith(normHref);
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  const sidebarContent = (
    <div className="flex h-full flex-col bg-ivory border-r border-hairline">
      {/* Top Brand Identity */}
      <div className="border-b border-hairline px-5 py-5 bg-ivory">
        <Link href="/" onClick={() => setMobileOpen(false)} className="flex items-center gap-3.5">
          <LabLogo className="h-12 w-12 shrink-0" />
          <div className="min-w-0">
            <div className="text-[16px] font-bold leading-snug tracking-tight text-charcoal">
              Python Eng. Lab
            </div>
            <div className="mt-0.5 inline-flex items-center gap-1.5 rounded-full bg-sky-soft px-2 py-0.5 font-mono text-[10.5px] font-bold uppercase tracking-[0.06em] text-sky">
              372 Modules · Live
            </div>
          </div>
        </Link>
      </div>

      {/* Big Readable Navigation Links */}
      <nav className="flex-1 overflow-y-auto px-3.5 py-5 space-y-6" aria-label="Primary">
        {NAV_GROUPS.map((group) => (
          <div key={group.title}>
            <div className="px-3 pb-2 font-mono text-[11px] font-bold uppercase tracking-[0.12em] text-stone">
              {group.title}
            </div>
            <ul className="space-y-1">
              {group.items.map((item) => {
                const Icon = item.icon;
                const active = isRouteActive(pathname || "/", item.href);
                return (
                  <li key={item.href}>
                    <Link
                      href={item.href}
                      onClick={() => setMobileOpen(false)}
                      className={`flex items-center gap-3 rounded-lg px-3.5 py-2.5 text-[15px] transition-colors ${
                        active
                          ? "bg-forest text-white font-semibold shadow-sm"
                          : "text-graphite font-medium hover:bg-panel hover:text-charcoal"
                      }`}
                    >
                      <Icon
                        className={`h-5 w-5 shrink-0 ${active ? "text-white" : "text-stone"}`}
                        strokeWidth={2}
                      />
                      <span>{item.label}</span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>

      {/* Bottom GitHub Link & Daily Status */}
      <div className="border-t border-hairline p-4 bg-canvas/80 space-y-3">
        <a
          href={GITHUB_REPO_URL}
          target="_blank"
          rel="noopener noreferrer"
          className="flex items-center justify-between rounded-lg border border-hairline bg-ivory px-3.5 py-2.5 text-[13.5px] font-semibold text-charcoal hover:border-sky hover:bg-sky-soft/40 transition-colors"
        >
          <span className="flex items-center gap-2.5">
            <GitHubMark className="h-5 w-5 text-charcoal" />
            <span>GitHub Repo</span>
          </span>
          <ExternalLink className="h-4 w-4 text-sky" />
        </a>

        <div className="rounded-lg bg-forest-soft/75 border border-forest/20 px-3.5 py-2.5">
          <div className="flex items-center gap-2">
            <span className="h-2.5 w-2.5 rounded-full bg-forest animate-pulse" aria-hidden="true" />
            <span className="font-mono text-[12px] font-bold text-forest">
              Daily Auto · 09:17 IST
            </span>
          </div>
          <div className="mt-1 font-mono text-[11px] text-graphite">
            Mon–Sun GitHub Actions
          </div>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-canvas text-charcoal">
      {/* Mobile Header */}
      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-hairline bg-ivory px-4 py-3 lg:hidden shadow-sm">
        <Link href="/" className="flex items-center gap-2.5">
          <LabLogo className="h-9 w-9 shrink-0" />
          <span className="text-[16px] font-bold text-charcoal">Python Engineering Lab</span>
        </Link>
        <div className="flex items-center gap-2">
          <a
            href={GITHUB_REPO_URL}
            target="_blank"
            rel="noopener noreferrer"
            aria-label="Open GitHub Repository"
            className="rounded-lg border border-hairline p-2 text-charcoal hover:bg-panel"
          >
            <GitHubMark className="h-5 w-5" />
          </a>
          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            aria-label="Toggle navigation"
            className="rounded-lg border border-hairline p-2 text-charcoal hover:bg-panel"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </header>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div
            className="absolute inset-0 bg-charcoal/40"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative h-full w-72 max-w-[85vw]">{sidebarContent}</aside>
        </div>
      )}

      {/* Desktop Fixed Rail */}
      <aside className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:block lg:w-72">
        {sidebarContent}
      </aside>

      {/* Main Content */}
      <main className="lg:pl-72">
        <div className="mx-auto max-w-[1300px] px-5 py-7 md:px-10 md:py-9">{children}</div>
      </main>
    </div>
  );
}
