import { FlaskConical } from "lucide-react";

import { DEMO_NOTICE, getSource, type SourceId } from "@/data";
import { cn } from "@/lib/utils";

/** Amber marker that keeps every sample value visibly labelled as illustrative. */
export function DemoBadge({ label = "Voorbeelddata", className }: { label?: string; className?: string }) {
  return (
    <span
      title={DEMO_NOTICE}
      className={cn(
        "inline-flex shrink-0 items-center gap-1 rounded-sm border border-demo/30 bg-demo/10 px-1.5 py-0.5 tabular-nums text-[0.625rem] uppercase tracking-wider text-demo",
        className,
      )}
    >
      <FlaskConical className="size-3" aria-hidden />
      {label}
    </span>
  );
}

/** Provenance line: where real values are expected to come from. */
export function SourceTag({ source, className, status = "proposed" }: { source: SourceId; className?: string; status?: "proposed" | "actual" }) {
  return (
    <span className={cn("tabular-nums text-[0.625rem] uppercase tracking-wider text-subtle", className)}>
      {status === "actual" ? "Bron" : "Voorgestelde bron"} · <span className="text-muted-foreground">{getSource(source).name}</span>
    </span>
  );
}
