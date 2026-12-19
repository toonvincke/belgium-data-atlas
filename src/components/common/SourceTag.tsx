import { getSource } from "@/data/datasets";
import type { SourceId } from "@/data/types";
import { cn } from "@/lib/utils";

/** Compact provenance line for a dataset-backed indicator. */
export function SourceTag({ source, className, status = "proposed" }: { source: SourceId; className?: string; status?: "proposed" | "actual" }) {
  return (
    <span className={cn("tabular-nums text-[0.625rem] uppercase tracking-wider text-subtle", className)}>
      {status === "actual" ? "Bron" : "Voorgestelde bron"} · <span className="text-muted-foreground">{getSource(source).name}</span>
    </span>
  );
}
