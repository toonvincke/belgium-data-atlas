import { getSource } from "@/data/datasets";
import type { SourceId } from "@/data/types";
import { cn } from "@/lib/utils";

/** Compact, directly navigable provenance link for a dataset-backed indicator. */
export function SourceTag({ source, className, status = "proposed" }: { source: SourceId; className?: string; status?: "proposed" | "actual" }) {
  const sourceRecord = getSource(source);
  return (
    <a
      href={sourceRecord.url}
      target="_blank"
      rel="noopener noreferrer"
      aria-label={`${status === "actual" ? "Bron" : "Voorgestelde bron"}: ${sourceRecord.name} (opent in een nieuw tabblad)`}
      className={cn("tabular-nums text-[0.625rem] uppercase tracking-wider text-subtle underline-offset-2 hover:text-primary hover:underline focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring", className)}
    >
      {status === "actual" ? "Bron" : "Voorgestelde bron"} · <span className="text-muted-foreground">{sourceRecord.name}</span>
    </a>
  );
}
