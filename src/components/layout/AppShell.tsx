import { Link } from "@tanstack/react-router";
import { ChartLine, Compass, Database, Waypoints } from "lucide-react";
import type { ReactNode } from "react";

import { InterestPreferences } from "@/components/layout/InterestPreferences";


const NAV = [
  { to: "/", label: "Verkennen", icon: Compass },
  { to: "/statistics", label: "Statistieken", icon: ChartLine },
  { to: "/intelligence", label: "Inzichten", icon: Waypoints },
  { to: "/database", label: "Databank", icon: Database },
] as const;

export function LogoMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden>
      <rect width="32" height="32" rx="5" fill="var(--sidebar-primary)" />
      <path d="M16 5.5 26.5 16 16 26.5 5.5 16Z" fill="none" stroke="var(--sidebar-primary-foreground)" strokeWidth="1.8" />
      <path d="M16 5.5v21M5.5 16h21" stroke="var(--sidebar-primary-foreground)" strokeOpacity="0.35" strokeWidth="1" />
      <circle cx="16" cy="16" r="3" fill="var(--sidebar-primary-foreground)" />
    </svg>
  );
}

function NavLinks({ variant }: { variant: "top" | "bar" }) {
  return (
    <>
      {NAV.map(({ to, label, icon: Icon }) => (
        <Link
          key={to}
          to={to}
          activeOptions={{ exact: true, includeSearch: false }}
          className={
            variant === "top"
              ? "relative flex h-full items-center border-b-[3px] border-transparent px-4 text-sm font-semibold text-sidebar-foreground/75 transition-colors hover:text-sidebar-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-sidebar-ring data-[status=active]:border-sidebar-primary data-[status=active]:text-sidebar-foreground"
              : "flex flex-1 flex-col items-center gap-1 py-2.5 text-[0.6875rem] font-semibold text-sidebar-foreground/70 transition-colors data-[status=active]:text-sidebar-foreground"
          }
        >
          {variant === "bar" && <Icon className="size-[1.125rem]" strokeWidth={1.8} aria-hidden />}
          {label}
        </Link>
      ))}
    </>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="flex h-dvh flex-col overflow-hidden bg-background text-foreground">
      <header className="flex h-[4.5rem] shrink-0 items-center border-b border-sidebar-border bg-sidebar px-4 text-sidebar-foreground md:px-6 lg:px-8">
        <Link
          to="/"
          className="flex shrink-0 items-center gap-3 rounded-sm focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
          aria-label="Belgium Insight, naar de startpagina"
        >
          <LogoMark className="size-9" />
          <span className="text-xl font-extrabold tracking-[-0.04em]">
            Belgium <span className="text-sidebar-primary">Insight</span>
          </span>
        </Link>

        <nav aria-label="Hoofdnavigatie" className="ml-8 hidden h-full items-stretch md:flex lg:ml-14">
          <NavLinks variant="top" />
        </nav>

        <div className="ml-auto flex items-center gap-3 pl-4">
          <InterestPreferences />
          <span className="hidden rounded-sm border border-sidebar-foreground/30 bg-sidebar-foreground/10 px-1.5 py-0.5 text-[0.625rem] font-semibold uppercase tracking-wider text-sidebar-foreground lg:inline-flex">Officiële data</span>
          <span className="rounded-sm border border-sidebar-foreground/30 bg-sidebar-foreground/10 px-1.5 py-0.5 text-[0.625rem] font-semibold uppercase tracking-wider text-sidebar-foreground sm:hidden">Officiële data</span>
          <span className="hidden border-l border-sidebar-border pl-3 text-[0.6875rem] font-bold uppercase tracking-[0.16em] text-sidebar-foreground/70 sm:inline lg:hidden">
            Prototype
          </span>
          <span className="hidden text-[0.6875rem] font-bold uppercase tracking-[0.16em] text-sidebar-foreground/70 lg:inline">Prototype · 2026</span>
        </div>
      </header>

      <main className="min-h-0 flex-1 overflow-y-auto">{children}</main>

      <nav aria-label="Hoofdnavigatie" className="flex shrink-0 border-t border-sidebar-border bg-sidebar md:hidden">
        <NavLinks variant="bar" />
      </nav>
    </div>
  );
}
