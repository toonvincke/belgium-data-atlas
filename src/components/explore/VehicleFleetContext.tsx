import type { Municipality } from "@/data";
import {
  VEHICLE_FLEET_LATEST_YEAR,
  VEHICLE_FLEET_METADATA,
  getPassengerCarsPer1000Series,
  getVehicleFleetMunicipalSummary,
  getVehicleFleetNationalUnknownPassengerCars,
  HOUSEHOLD_CAR_OWNERSHIP_LATEST_YEAR,
  HOUSEHOLD_CAR_OWNERSHIP_METADATA,
  HOUSEHOLD_CAR_OWNERSHIP_TYPES,
  getHouseholdCarOwnershipMunicipalSummary,
  getHouseholdCarOwnershipSeries,
} from "@/data";
import { SourceTag } from "@/components/common/SourceTag";
import { Sparkline } from "@/components/common/Sparkline";

const integerFormat = new Intl.NumberFormat("nl-BE", { maximumFractionDigits: 0 });
const decimalFormat = new Intl.NumberFormat("nl-BE", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const decimalTwoFormat = new Intl.NumberFormat("nl-BE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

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
  const householdYear = HOUSEHOLD_CAR_OWNERSHIP_LATEST_YEAR;
  const household = getHouseholdCarOwnershipMunicipalSummary(municipality.id, householdYear);
  const noCarSeries = getHouseholdCarOwnershipSeries(municipality.id, "householdsWithoutCarPct");
  const firstNoCar = noCarSeries[0];
  const lastNoCar = noCarSeries[noCarSeries.length - 1];
  const noCarChange = firstNoCar && lastNoCar ? lastNoCar.value - firstNoCar.value : undefined;
  const householdWorkbook = HOUSEHOLD_CAR_OWNERSHIP_METADATA.sourceWorkbooks.find((workbook) => workbook.name === "municipal");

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

      {household && (
        <div className="rounded-lg border border-border/60 bg-card/40 p-3">
          <div className="mb-3 flex items-baseline justify-between gap-2">
            <h4 className="text-xs font-semibold tracking-wide text-foreground">Autobezit van huishoudens</h4>
            <div className="flex items-center gap-2 text-[11px]">
              <span className="text-muted-foreground">Statbel DataLab · {householdYear} · experimenteel</span>
              <SourceLink href={HOUSEHOLD_CAR_OWNERSHIP_METADATA.sourcePageUrl}>Bron</SourceLink>
              {householdWorkbook && (
                <>
                  <span className="text-muted-foreground">·</span>
                  <SourceLink href={householdWorkbook.url}>Excel</SourceLink>
                </>
              )}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-x-3 gap-y-3">
            <SummaryMetric
              label="Huishoudens zonder wagen"
              value={`${rate(household.householdsWithoutCarPct)}%`}
              detail={`${count(household.householdsWithoutCar)} van ${count(household.totalHouseholds)} huishoudens`}
            />
            <SummaryMetric
              label="Gemiddeld aantal wagens"
              value={decimalTwoFormat.format(household.carsPerHousehold)}
              detail="per huishouden"
            />
          </div>

          <div className="mt-3 flex items-center justify-between gap-3 border-t border-border/50 pt-2">
            <div className="min-w-0">
              <div className="text-xs font-semibold">Ontwikkeling 2017–{householdYear}</div>
              <div className="text-[11px] text-muted-foreground">
                {firstNoCar && lastNoCar
                  ? `${rate(firstNoCar.value)}% → ${rate(lastNoCar.value)}% zonder wagen`
                  : "Geen volledige tijdreeks"}
                {typeof noCarChange === "number" ? ` · ${noCarChange > 0 ? "+" : ""}${rate(noCarChange)} procentpunt` : ""}
              </div>
            </div>
            <Sparkline series={noCarSeries} className="shrink-0" />
          </div>

          <details className="mt-3 border-t border-border/50 pt-2">
            <summary className="cursor-pointer text-xs font-semibold text-foreground">Wagenbezit naar huishoudtype</summary>
            <div className="mt-2 space-y-2">
              {HOUSEHOLD_CAR_OWNERSHIP_TYPES.map((type) => {
                const summary = household.byHouseholdType[type.id];
                return (
                  <div key={type.id} className="flex items-start justify-between gap-3 text-xs">
                    <span className="min-w-0 text-muted-foreground">{type.label}</span>
                    <span className="shrink-0 text-right font-medium tabular-nums">
                      {summary && typeof summary.householdsWithoutCarPct === "number"
                        ? `${rate(summary.householdsWithoutCarPct)}% zonder wagen · ${decimalTwoFormat.format(summary.carsPerHousehold ?? 0)} wagens/huishouden`
                        : "Geen gepubliceerde huishoudens"}
                    </span>
                  </div>
                );
              })}
            </div>
          </details>

          <p className="mt-3 text-[11px] leading-relaxed text-muted-foreground">
            {HOUSEHOLD_CAR_OWNERSHIP_METADATA.methodologyNote}
          </p>
          <p className="mt-2 text-[11px] leading-relaxed text-muted-foreground">
            {HOUSEHOLD_CAR_OWNERSHIP_METADATA.interpretationNote}
          </p>
          <p className="mt-2 text-[11px] leading-relaxed text-muted-foreground">
            De categorieën zijn 0, 1, 2 en meer dan 2 wagens. Ontbrekende combinaties zijn als nul behandeld nadat de gemeentelijke sommen exact aansloten op de Statbel-totalen per provincie en gewest.
            <SourceLink href={HOUSEHOLD_CAR_OWNERSHIP_METADATA.methodologyUrl}> Methodologie</SourceLink>
          </p>
          <SourceTag source="statbel" status="actual" className="mt-2 block" />
        </div>
      )}
    </section>
  );
}

