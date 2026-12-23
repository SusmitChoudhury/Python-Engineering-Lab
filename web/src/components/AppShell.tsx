"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  BarChart3,
  BookOpen,
  Clock,
  FileText,
  FlaskConical,
  LayoutGrid,
  Menu,
  Settings,
  X,
} from "lucide-react";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: LayoutGrid },
  { href: "/experiments/", label: "Experiment Library", icon: FlaskConical },
  { href: "/automation/", label: "Automation Centre", icon: Clock },
  { href: "/benchmarks/", label: "Benchmark Centre", icon: BarChart3 },
  { href: "/reports/", label: "Reports", icon: FileText },
  { href: "/history/", label: "Execution History", icon: Activity },
  { href: "/docs/", label: "Documentation", icon: BookOpen },
  { href: "/settings/", label: "Settings", icon: Settings },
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
      <div className="border-b border-hairline px-5 py-5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-7 w-7 shrink-0 items-center justify-center bg-forest text-ivory font-mono text-xs font-semibold tracking-tight">
            PY
          </div>
          <div className="min-w-0">
            <div className="text-[13px] font-semibold leading-tight tracking-tight text-charcoal">
              Python Engineering Lab
            </div>
            <div className="font-mono text-[10px] uppercase tracking-[0.1em] text-stone">
              Autonomous Workbench
            </div>
          </div>
        </div>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4" aria-label="Primary">
        <div className="px-2 pb-2 font-mono text-[10px] uppercase tracking-[0.12em] text-stone">
          Workspace
        </div>
        <ul className="space-y-0.5">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = isRouteActive(pathname || "/", item.href);
            return (
              <li key={item.href}>
                <Link
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className={`flex items-center gap-2.5 px-2.5 py-2 text-[13px] transition-colors border-l-2 ${
                    active
                      ? "border-forest bg-panel/70 font-medium text-charcoal"
                      : "border-transparent text-graphite hover:bg-panel/40 hover:text-charcoal"
                  }`}
                >
                  <Icon
                    className={`h-4 w-4 shrink-0 ${active ? "text-forest" : "text-stone"}`}
                    strokeWidth={1.7}
                  />
                  <span>{item.label}</span>
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>

      <div className="border-t border-hairline px-5 py-4 bg-canvas/60">
        <div className="flex items-center gap-2">
          <span className="h-2 w-2 bg-forest" aria-hidden="true" />
          <span className="font-mono text-[11px] font-medium text-charcoal">
            Mon–Fri · 09:17 IST
          </span>
        </div>
        <div className="mt-1 font-mono text-[10px] text-stone">
          cron 47 3 * * 1-5 · static export
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-canvas text-charcoal">
      {/* Mobile Header */}
      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-hairline bg-ivory px-4 py-3 lg:hidden">
        <div className="flex items-center gap-2">
          <div className="flex h-6 w-6 items-center justify-center bg-forest text-ivory font-mono text-[10px] font-semibold">
            PY
          </div>
          <span className="text-[13px] font-semibold text-charcoal">
            Python Engineering Lab
          </span>
        </div>
        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          aria-label="Toggle navigation"
          className="border border-hairline p-1.5 text-graphite hover:bg-panel"
        >
          {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
        </button>
      </header>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div
            className="absolute inset-0 bg-charcoal/25"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative h-full w-64 max-w-[82vw]">{sidebarContent}</aside>
        </div>
      )}

      {/* Desktop Fixed Rail */}
      <aside className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:block lg:w-60">
        {sidebarContent}
      </aside>

      {/* Main Content */}
      <main className="lg:pl-60">
        <div className="mx-auto max-w-[1280px] px-5 py-7 md:px-8 md:py-9">{children}</div>
      </main>
    </div>
  );
}
