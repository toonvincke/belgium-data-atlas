import type { Municipality } from "@/data";
import {
  CADASTRAL_LAND_AREA_LATEST_YEAR,
  CADASTRAL_LAND_AREA_SOURCE_METADATA,
  getCadastralLandAreaCategories,
  getCadastralLandAreaComparisonGeographies,
  getCadastralLandAreaSummary,
} from "@/data";
import { SourceTag } from "@/components/common/SourceTag";

const numberFormat = new Intl.NumberFormat("nl-BE", { maximumFractionDigits: 0 });
const areaFormat = new Intl.NumberFormat("nl-BE", { maximumFractionDigits: 1 });
const percentFormat = new Intl.NumberFormat("nl-BE", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

function count(value: number | null | undefined): string {
  return typeof value === "number" ? numberFormat.format(value) : "—";
}

function area(value: number | null | undefined): string {
  return typeof value === "number" ? areaFormat.format(value) + " ha" : "Niet gepubliceerd";
}

function percentFromPermille(value: number | null | undefined): string {
  return typeof value === "number" ? percentFormat.format(value / 10) + "%" : "—";
}

function SourceLink({ href, children }: { href: string; children: string }) {
  return (
    <a href={href} target="_blank" rel="noreferrer" className="font-medium text-primary underline-offset-2 hover:underline">
      {children}
    </a>
  );
}

function SummaryMetric({
  label,
  value,
  detail,
}: {
  label: string;
  value: string;
  detail?: string;
}) {
  return (
    <div className="min-w-0">
      <div className="text-lg font-semibold tabular-nums">{value}</div>
      <div className="text-[11px] text-muted-foreground">{label}</div>
      {detail && <div className="mt-0.5 text-[11px] text-muted-foreground">{detail}</div>}
    </div>
  );
}

function CategoryRows({
  municipalityId,
  group,
}: {
  municipalityId: string;
  group: "unbuilt" | "built";
}) {
  const categories = getCadastralLandAreaCategories(group);
  return (
    <div className="mt-2 grid grid-cols-1 gap-y-1.5">
      {categories.map((category) => {
        const value = getCadastralLandAreaSummary(municipalityId, CADASTRAL_LAND_AREA_LATEST_YEAR, category.code);
        return (
          <div key={category.code} className="flex items-center justify-between gap-3 text-xs">
            <span className="min-w-0 truncate text-muted-foreground">{category.label}</span>
            <span className="shrink-0 text-right font-medium tabular-nums">
              {area(value?.totalAreaHa)} <span className="text-muted-foreground">· {percentFromPermille(value?.totalAreaPermille)}</span>
            </span>
          </div>
        );
      })}
    </div>
  );
}

export default function CadastralLandAreaContext({ municipality }: { municipality: Municipality }) {
  const year = CADASTRAL_LAND_AREA_LATEST_YEAR;
  const total = getCadastralLandAreaSummary(municipality.id, year, "6TOT");
  if (!total) return null;

  const built = getCadastralLandAreaSummary(municipality.id, year, "2TOT");
  const unbuilt = getCadastralLandAreaSummary(municipality.id, year, "1TOT");
  const cadastral = getCadastralLandAreaSummary(municipality.id, year, "4TOT");
  const nonCadastral = getCadastralLandAreaSummary(municipality.id, year, "5TOT");
  const built2018 = getCadastralLandAreaSummary(municipality.id, 2018, "2TOT");
  const builtShareChange = built?.totalAreaPermille !== null && built?.totalAreaPermille !== undefined
    && built2018?.totalAreaPermille !== null && built2018?.totalAreaPermille !== undefined
    ? (built.totalAreaPermille - built2018.totalAreaPermille) / 10
    : null;

  const comparisons = getCadastralLandAreaComparisonGeographies(municipality.id)
    .filter((geo) => geo.level !== "municipality");

  return (
    <section className="space-y-3">
      <div className="flex items-center justify-between gap-3">
        <h3 className="text-sm font-semibold">Ruimte en bodemgebruik</h3>
        <span className="text-[11px] text-muted-foreground">Statbel · {year}</span>
      </div>

      <div className="rounded-lg border border-border/60 bg-card/40 p-3">
        <div className="mb-3 flex items-baseline justify-between gap-2">
          <h4 className="text-xs font-semibold tracking-wide text-foreground">Kadastrale bodembezetting</h4>
          <div className="flex items-center gap-2 text-[11px]">
            <SourceLink href={CADASTRAL_LAND_AREA_SOURCE_METADATA.sourcePageUrl}>Bron</SourceLink>
            <span className="text-muted-foreground">·</span>
            <SourceLink href={CADASTRAL_LAND_AREA_SOURCE_METADATA.sourceUrl}>Excel</SourceLink>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-x-3 gap-y-3">
          <SummaryMetric label="Totale oppervlakte" value={area(total.totalAreaHa)} />
          <SummaryMetric label="Bebouwde percelen" value={area(built?.totalAreaHa)} detail={percentFromPermille(built?.totalAreaPermille) + " van de gemeente"} />
          <SummaryMetric label="Onbebouwde percelen" value={area(unbuilt?.totalAreaHa)} detail={percentFromPermille(unbuilt?.totalAreaPermille) + " van de gemeente"} />
          <SummaryMetric label="Niet-gekadastreerd" value={area(nonCadastral?.totalAreaHa)} detail={percentFromPermille(nonCadastral?.totalAreaPermille) + " van de gemeente"} />
        </div>

        <div className="mt-3 border-t border-border/50 pt-2">
          <h4 className="mb-1 text-xs font-semibold tracking-wide text-foreground">Vergelijking met hogere geografische niveaus</h4>
          <div className="mt-2 space-y-1">
            {comparisons.map((geo) => {
              const geoBuilt = getCadastralLandAreaSummary(geo.code, year, "2TOT");
              const geoTotal = getCadastralLandAreaSummary(geo.code, year, "6TOT");
              return (
                <div key={geo.code} className="flex items-center justify-between gap-3 text-xs">
                  <span className="min-w-0 truncate text-muted-foreground">{geo.label}</span>
                  <span className="shrink-0 text-right font-medium tabular-nums">
                    {area(geoTotal?.totalAreaHa)} · {percentFromPermille(geoBuilt?.totalAreaPermille)} bebouwd
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        <div className="mt-3 grid grid-cols-2 gap-3 border-t border-border/50 pt-2 text-xs">
          <div>
            <span className="text-muted-foreground">Kadastrale oppervlakte</span>
            <div className="font-medium tabular-nums">{area(cadastral?.totalAreaHa)}</div>
          </div>
          <div>
            <span className="text-muted-foreground">Bebouwd aandeel sinds 2018</span>
            <div className="font-medium tabular-nums">
              {builtShareChange === null ? "—" : (builtShareChange > 0 ? "+" : "") + percentFormat.format(builtShareChange) + " procentpunt"}
            </div>
          </div>
        </div>

        <details className="mt-3 border-t border-border/50 pt-2">
          <summary className="cursor-pointer text-xs font-semibold text-foreground">Volledige verdeling onbebouwde percelen</summary>
          <CategoryRows municipalityId={municipality.id} group="unbuilt" />
        </details>
        <details className="mt-2 border-t border-border/50 pt-2">
          <summary className="cursor-pointer text-xs font-semibold text-foreground">Volledige verdeling bebouwde percelen</summary>
          <CategoryRows municipalityId={municipality.id} group="built" />
        </details>

        <p className="mt-3 text-[11px] leading-relaxed text-muted-foreground">
          Dit is een administratieve kadastrale indeling, geen satellietmeting of rechtstreeks gebouwoppervlak. De vergelijkbare reeks begint in 2018: vanaf dat jaar gebruikt Statbel CADGIS. Voor tien kustgemeenten zit de kuststrook vanaf 2018 in de niet-gekadastreerde oppervlakte.
        </p>
        <p className="mt-2 text-[11px] leading-relaxed text-muted-foreground">
          <SourceTag source="statbel" status="actual" className="inline-flex align-middle" /> De bron bevat ook oudere jaren, maar die zijn wegens de methodologische breuk niet in deze vergelijkbare reeks gemengd.
        </p>
      </div>
    </section>
  );
}
