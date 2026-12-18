import { Link, useLocation } from "@tanstack/react-router";
import { ChartLine, Compass, Database, Waypoints } from "lucide-react";
import type { ReactNode } from "react";

import { DemoBadge } from "@/components/common/DemoBadge";

const NAV = [
  { to: "/", label: "Verkennen", icon: Compass, blurb: "Steden en gemeenten verkennen op de kaart" },
  { to: "/statistics", label: "Statistieken", icon: ChartLine, blurb: "Indicatoren vergelijken tussen gemeenten en jaren" },
  { to: "/intelligence", label: "Inzichten", icon: Waypoints, blurb: "Mogelijke verbanden die een nadere blik verdienen" },
  { to: "/database", label: "Databank", icon: Database, blurb: "Catalogus van voorgestelde openbare databronnen" },
] as const;

export function LogoMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden>
      <rect width="32" height="32" rx="7" fill="var(--secondary)" />
      <path d="M16 5.5 26.5 16 16 26.5 5.5 16Z" fill="none" stroke="var(--primary)" strokeWidth="1.6" />
      <path d="M16 5.5v21M5.5 16h21" stroke="var(--primary)" strokeOpacity="0.35" strokeWidth="1" />
      <circle cx="16" cy="16" r="3" fill="var(--primary)" />
    </svg>
  );
}

function NavLinks({ variant }: { variant: "rail" | "bar" }) {
  return (
    <>
      {NAV.map(({ to, label, icon: Icon }) => (
        <Link
          key={to}
          to={to}
          activeOptions={{ exact: true, includeSearch: false }}
          className={
            variant === "rail"
              ? "group relative flex flex-col items-center gap-1 rounded-md px-1 py-2.5 text-[0.6875rem] text-muted-foreground transition-colors hover:bg-sidebar-accent hover:text-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring data-[status=active]:bg-primary/10 data-[status=active]:text-primary"
              : "flex flex-1 flex-col items-center gap-0.5 py-2 text-[0.6875rem] text-muted-foreground transition-colors data-[status=active]:text-primary"
          }
        >
          <Icon className="size-[1.125rem]" strokeWidth={1.6} aria-hidden />
          {label}
        </Link>
      ))}
    </>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = useLocation({ select: (l) => l.pathname });
  const current = NAV.find((n) => n.to === pathname) ?? NAV[0];

  return (
    <div className="flex h-dvh overflow-hidden bg-background text-foreground">
      <aside className="hidden w-[5.25rem] shrink-0 flex-col border-r border-sidebar-border bg-sidebar md:flex">
        <Link to="/" className="flex h-12 items-center justify-center border-b border-sidebar-border" aria-label="Belgium Insight, naar de startpagina">
          <LogoMark className="size-7" />
        </Link>
        <nav aria-label="Hoofdnavigatie" className="flex flex-1 flex-col gap-1 p-2">
          <NavLinks variant="rail" />
        </nav>
        <div className="border-t border-sidebar-border p-2 text-center">
          <p className="label-caps">Bronnen</p>
          <p className="mt-0.5 tabular-nums text-[0.6875rem] text-muted-foreground">0 / 3 actief</p>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-12 shrink-0 items-center gap-3 border-b border-border bg-sidebar px-3 md:px-4">
          <LogoMark className="size-6 md:hidden" />
          <div className="flex min-w-0 flex-1 items-baseline gap-3">
            <p className="min-w-0 truncate text-[0.9375rem] font-extrabold tracking-tight lg:shrink-0">
              Belgium Insight
              <span className="mx-2 text-subtle">/</span>
              <span className="text-primary">{current.label}</span>
            </p>
            <p className="hidden truncate text-xs text-subtle lg:block">{current.blurb}</p>
          </div>
          <DemoBadge label="Illustratieve voorbeelddata" className="hidden sm:inline-flex" />
          <DemoBadge className="sm:hidden" />
          <span className="hidden tabular-nums text-[0.625rem] uppercase tracking-wider text-subtle sm:inline">
            Prototype
          </span>
        </header>

        <main className="min-h-0 flex-1 overflow-y-auto">{children}</main>

        <nav aria-label="Hoofdnavigatie" className="flex shrink-0 border-t border-border bg-sidebar md:hidden">
          <NavLinks variant="bar" />
        </nav>
      </div>
    </div>
  );
}
