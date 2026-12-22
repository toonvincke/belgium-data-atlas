import type { Municipality } from "@/data";
import {
  VEHICLE_FLEET_LATEST_YEAR,
  VEHICLE_FLEET_METADATA,
  getPassengerCarsPer1000Series,
  getVehicleFleetMunicipalSummary,
  getVehicleFleetNationalUnknownPassengerCars,
} from "@/data";
import { SourceTag } from "@/components/common/SourceTag";
import { Sparkline } from "@/components/common/Sparkline";

const integerFormat = new Intl.NumberFormat("nl-BE", { maximumFractionDigits: 0 });
const decimalFormat = new Intl.NumberFormat("nl-BE", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

function count(value: number | undefined): string {
  return typeof value === "number" ? integerFormat.format(value) : "Niet gepubliceerd";
}

function rate(value: number | undefined): string {
  return typeof value === "number" ? decimalFormat.format(value) : "—";
}

function SourceLink({ href, children }: { href: string; children: string }) {
  return (
    <a href={href} target="_blank" rel="noreferrer" className="font-medium text-primary underline-offset-2 hover:underline">
      {children}
    </a>
  );
}

function SummaryMetric({ label, value, detail }: { label: string; value: string; detail?: string }) {
  return (
    <div className="min-w-0">
      <div className="text-lg font-semibold tabular-nums">{value}</div>
      <div className="text-[11px] text-muted-foreground">{label}</div>
      {detail && <div className="mt-0.5 text-[11px] text-muted-foreground">{detail}</div>}
    </div>
  );
}

export default function VehicleFleetContext({ municipality }: { municipality: Municipality }) {
  const year = VEHICLE_FLEET_LATEST_YEAR;
  const latest = getVehicleFleetMunicipalSummary(municipality.id, year);
  if (!latest) return null;

  const series = getPassengerCarsPer1000Series(municipality.id);
  const first = series[0];
  const last = series[series.length - 1];
  const change = first && last ? last.value - first.value : undefined;
  const unknown = getVehicleFleetNationalUnknownPassengerCars(year);
  const latestWorkbook = VEHICLE_FLEET_METADATA.sourceWorkbooks.find((workbook) => workbook.url.includes(String(year)));

  const categories = [
    ["Voertuigen voor goederenvervoer", latest.goodsVehicles],
    ["Landbouwtrekkers", latest.agriculturalTractors],
    ["Speciale voertuigen", latest.specialVehicles],
    ["Motorfietsen", latest.motorcycles],
    ["Aanhangwagens", latest.trailers],
  ] as const;

  return (
    <section className="space-y-3">
      <div className="flex items-center justify-between gap-3">
        <h3 className="text-sm font-semibold">Mobiliteit en voertuigenpark</h3>
        <span className="text-[11px] text-muted-foreground">Statbel · {year}</span>
      </div>

      <div className="rounded-lg border border-border/60 bg-card/40 p-3">
        <div className="mb-3 flex items-baseline justify-between gap-2">
          <h4 className="text-xs font-semibold tracking-wide text-foreground">Personenwagens volgens gemeente van inschrijving</h4>
          <div className="flex items-center gap-2 text-[11px]">
            <SourceLink href={VEHICLE_FLEET_METADATA.sourcePageUrl}>Bron</SourceLink>
            {latestWorkbook && (
              <>
                <span className="text-muted-foreground">·</span>
                <SourceLink href={latestWorkbook.url}>Excel</SourceLink>
              </>
            )}
          </div>
        </div>

        <div className="grid grid-cols-2 gap-x-3 gap-y-3">
          <SummaryMetric label="Ingeschreven personenwagens" value={count(latest.passengerCars)} />
          <SummaryMetric label="Per 1.000 inwoners" value={rate(latest.passengerCarsPer1000)} />
        </div>

        <div className="mt-3 flex items-center justify-between gap-3 border-t border-border/50 pt-2">
          <div className="min-w-0">
            <div className="text-xs font-semibold">Ontwikkeling 2016–{year}</div>
            <div className="text-[11px] text-muted-foreground">
              {first && last
                ? `${rate(first.value)} → ${rate(last.value)} per 1.000 inwoners`
                : "Geen volledige tijdreeks"}
              {typeof change === "number" ? ` · ${change > 0 ? "+" : ""}${rate(change)}` : ""}
            </div>
          </div>
          <Sparkline series={series} className="shrink-0" />
        </div>

        <details className="mt-3 border-t border-border/50 pt-2">
          <summary className="cursor-pointer text-xs font-semibold text-foreground">Andere gepubliceerde voertuigcategorieën · {year}</summary>
          <div className="mt-2 space-y-1.5">
            {categories.map(([label, value]) => (
              <div key={label} className="flex items-center justify-between gap-3 text-xs">
                <span className="min-w-0 truncate text-muted-foreground">{label}</span>
                <span className="shrink-0 font-medium tabular-nums">{count(value)}</span>
              </div>
            ))}
          </div>
        </details>

        <p className="mt-3 text-[11px] leading-relaxed text-muted-foreground">
          {VEHICLE_FLEET_METADATA.methodologyNote}
        </p>
        <p className="mt-2 text-[11px] leading-relaxed text-muted-foreground">
          {VEHICLE_FLEET_METADATA.perCapitaNote}
        </p>
        {typeof unknown === "number" && (
          <p className="mt-2 text-[11px] leading-relaxed text-muted-foreground">
            Nationaal hadden {count(unknown)} personenwagens in {year} geen gepubliceerde gemeentecode. Die registraties zijn niet over gemeenten verdeeld.
          </p>
        )}
        <SourceTag source="statbel" status="actual" className="mt-2 block" />
      </div>
    </section>
  );
}
