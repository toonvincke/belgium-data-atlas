import { Panel } from "@/components/common/Panel";
import { SourceTag } from "@/components/common/SourceTag";
import { Sparkline } from "@/components/common/Sparkline";
import {
  getPopulationOriginContext,
  getPopulationOriginLatest,
  getPopulationOriginSeries,
  POPULATION_ORIGIN_METADATA,
  type PopulationOriginMetric,
  type Municipality,
} from "@/data";

const count = (value: number | undefined) => value === undefined ? "–" : value.toLocaleString("nl-BE");
const share = (value: number | undefined) => value === undefined
  ? "–"
  : \`${value.toLocaleString("nl-BE", { minimumFractionDigits: 1, maximumFractionDigits: 1 })}%\`;

const metrics: {
  label: string;
  countMetric: PopulationOriginMetric;
  shareMetric: PopulationOriginMetric;
}[] = [
  { label: "Belgische achtergrond", countMetric: "belgianBackground", shareMetric: "belgianBackgroundShare" },
  { label: "Belgische buitenlandse achtergrond", countMetric: "belgianForeignBackground", shareMetric: "belgianForeignBackgroundShare" },
  { label: "Geboren buiten België", countMetric: "bornAbroad", shareMetric: "bornAbroadShare" },
];

export function PopulationOriginContext({ municipalities }: { municipalities: Municipality[] }) {
  if (municipalities.length === 0) return null;

  return (
    <Panel title="Herkomst en geboorteland" aside={<SourceTag source="statbel" status="actual" />}>
      <p className="mb-3 text-xs leading-relaxed text-muted-foreground">
        Statbel bepaalt herkomst op basis van de huidige en eerst geregistreerde nationaliteit en de eerst geregistreerde nationaliteit van beide ouders. Bij ontbrekende oudergegevens wordt Belgische achtergrond toegekend tenzij er aanwijzingen zijn voor een buitenlandse achtergrond. Geboorteland is een afzonderlijke maatstaf.
      </p>
      <div className="grid gap-3 md:grid-cols-2">
        {municipalities.map((municipality) => {
          const context = getPopulationOriginContext(municipality.id, municipality.province, municipality.region);
          const comparisonGeographies = [
            { label: municipality.region === "Brussel" ? "Provincie (n.v.t.)" : \`Provincie \${municipality.province}\`, record: context.province },
            { label: \`Gewest \${municipality.region}\`, record: context.region },
            ...(context.community ? [{ label: "Duitstalige Gemeenschap", record: context.community }] : []),
            { label: "België", record: context.belgium },
          ];

          return (
            <div key={municipality.id} className="rounded-sm border border-border bg-background p-3">
              <p className="mb-3 text-[0.6875rem] text-muted-foreground">{municipality.name} · 2026</p>
              <div className="grid gap-3 sm:grid-cols-3">
                {metrics.map((metric) => {
                  const localCount = getPopulationOriginLatest(context.municipality, metric.countMetric);
                  const localShare = getPopulationOriginLatest(context.municipality, metric.shareMetric);
                  return (
                    <div key={metric.countMetric} className="min-w-0">
                      <p className="text-[0.625rem] leading-tight text-muted-foreground">{metric.label}</p>
                      <p className="mt-1 text-base font-bold tabular-nums">{count(localCount?.value)}</p>
                      <p className="text-xs font-semibold tabular-nums text-muted-foreground">{share(localShare?.value)}</p>
                      <div className="mt-1">
                        <Sparkline series={getPopulationOriginSeries(context.municipality, metric.shareMetric)} />
                      </div>
                    </div>
                  );
                })}
              </div>
              <div className="mt-3 grid grid-cols-2 gap-x-3 gap-y-2 border-t border-border pt-2">
                {comparisonGeographies.map((geography) => (
                  <div key={geography.label}>
                    <p className="text-[0.5625rem] text-muted-foreground">{geography.label}</p>
                    {metrics.map((metric) => {
                      const latest = getPopulationOriginLatest(geography.record, metric.shareMetric);
                      return (
                        <p key={metric.shareMetric} className="text-[0.625rem] tabular-nums">
                          {metric.label}: <span className="font-semibold">{share(latest?.value)}</span>
                        </p>
                      );
                    })}
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>
      <p className="mt-3 text-[0.625rem] leading-relaxed text-muted-foreground">
        Dit is een administratieve herkomstindeling, geen rechtstreekse maat voor migratie, etniciteit of identiteit. De buitenlandse achtergrond omvat ook personen met de Belgische nationaliteit en personen die in België geboren zijn. De historische gemeentecijfers zijn geharmoniseerd naar de huidige 565 gemeenten.
      </p>
      <a
        href={POPULATION_ORIGIN_METADATA.sourceUrl}
        target="_blank"
        rel="noreferrer"
        className="mt-2 inline-flex text-[0.625rem] font-medium text-primary underline underline-offset-2"
      >
        Statbel · bevolking naar herkomst en geboorteland 2000–2026
      </a>
    </Panel>
  );
}
