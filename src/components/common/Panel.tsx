import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

/** Bordered surface with an optional compact header row. */
export function Panel({
  title,
  aside,
  children,
  className,
  bodyClassName,
}: {
  title?: ReactNode;
  aside?: ReactNode;
  children: ReactNode;
  className?: string;
  bodyClassName?: string;
}) {
  return (
    <section className={cn("rounded-md border border-border bg-card shadow-depth", className)}>
      {(title || aside) && (
        <header className="flex min-h-11 flex-wrap items-center justify-between gap-x-3 gap-y-1 border-b border-border px-4 py-2.5">
          <h2 className="min-w-0 text-sm font-bold tracking-tight text-foreground">{title}</h2>
          {aside}
        </header>
      )}
      <div className={cn("p-3.5", bodyClassName)}>{children}</div>
    </section>
  );
}

export function SectionLabel({ children, className }: { children: ReactNode; className?: string }) {
  return <h3 className={cn("label-caps", className)}>{children}</h3>;
}
