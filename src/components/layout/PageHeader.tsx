import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

export function PageHeader({
  eyebrow,
  title,
  description,
  aside,
  className,
}: {
  eyebrow: ReactNode;
  title: string;
  description: string;
  aside?: ReactNode;
  className?: string;
}) {
  return (
    <header className={cn("relative shrink-0 overflow-hidden border-b border-border bg-panel px-4 py-5 md:px-8 md:py-6", className)}>
      <div className="grid items-end gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(20rem,34rem)] lg:gap-10">
        <div className="min-w-0">
          <div className="label-caps text-primary">{eyebrow}</div>
          <h1 className="mt-1.5 text-3xl font-extrabold leading-none tracking-[-0.045em] md:text-[2.65rem]">{title}</h1>
        </div>
        <div className="min-w-0 lg:pb-0.5">
          <p className="max-w-2xl text-sm leading-relaxed text-muted-foreground">{description}</p>
          {aside && <div className="mt-3">{aside}</div>}
        </div>
      </div>
      <span className="absolute bottom-0 left-4 h-[3px] w-16 bg-primary md:left-8" aria-hidden />
    </header>
  );
}
