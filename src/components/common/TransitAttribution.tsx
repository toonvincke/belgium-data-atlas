import { TRANSIT_SOURCE_METADATA, type TransitOperator } from "@/data/transit";
import { cn } from "@/lib/utils";

const LICENSE_URLS: Record<TransitOperator, string> = {
  delijn: "https://portal.delijn.be/content/Licentie%20voor%20gratis%20hergebruik%20_opendata%20portaal_2024.pdf",
  stibmivb: "https://data.stib-mivb.be/terms/terms-and-conditions.pdf",
  tec: "https://data.belgianmobility.io/en/terms.html",
} as const;

function formatDate(value: string): string {
  return value.split("-").reverse().join("/");
}

/** Operator-specific attribution required by the source terms, including feed update dates. */
export function TransitAttribution({ compact = false, className }: { compact?: boolean; className?: string }) {
  return (
    <div className={cn("flex flex-col gap-1 text-xs leading-relaxed text-muted-foreground", className)}>
      {!compact && <span className="font-medium text-foreground">Bronvermelding en laatste update per operator</span>}
      <ul className={cn("flex flex-col gap-1", compact && "flex-row flex-wrap gap-x-3 gap-y-1")}>
        {TRANSIT_SOURCE_METADATA.operators.map((operator) => {
          const date = formatDate(operator.feedUpdateDate);
          const attribution = operator.operator === "stibmivb"
            ? `Deze toepassing gebruikt gegevens van MIVB/STIB. Laatste update brondata: ${date}.`
            : `Bron: ${operator.operatorLabel} – Open Data – ${date}.`;
          return (
            <li key={operator.operator}>
              <a
                href={LICENSE_URLS[operator.operator]}
                target="_blank"
                rel="noopener noreferrer"
                className="underline decoration-border underline-offset-2 hover:text-primary focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
                aria-label={`${attribution} Open licentievoorwaarden.`}
              >
                {attribution}
              </a>
            </li>
          );
        })}
      </ul>
      {!compact && (
        <span className="text-subtle">
          Feed-snapshot ingelezen op {formatDate(TRANSIT_SOURCE_METADATA.retrievedAt.slice(0, 10))}. Alleen halteposities worden gebruikt; geen dienstregelingen of reistijden.
        </span>
      )}
    </div>
  );
}
