import { Panel } from "@/components/common/Panel";
import { SourceTag } from "@/components/common/SourceTag";
import { Sparkline } from "@/components/common/Sparkline";
import {
  getPopulationMovementContext,
  getPopulationMovementLatest,
  getPopulationMovementSeries,
  POPULATION_MOVEMENT_METADATA,
  type PopulationMovementGeography,
  type PopulationMovementMetric,
  type Municipality,
} from "@/data";

const count = (value: number | undefined) => value === undefined ? "–" : value.toLocaleString("nl-BE");

const internalMetrics: { label: string; metric: PopulationMovementMetric }[] = [
  { label: "Instroom", metric: "internalIn" },
  { label: "Uitstroom", metric: "internalOut" },
  { label: "Saldo", metric: "internalBalance" },
];

const internationalMetrics: { label: string; metric: PopulationMovementMetric }[] = [
  { label: "Immigratie", metric: "internationalIn" },
  { label: "Emigratie", metric: "internationalOut" },
  { label: "Saldo", metric: "internationalBalance" },
];

function MetricGroup({
  title,
  geography,
  metrics,
}: {
  title: string;
  geography: PopulationMovementGeography | undefined;
  metrics: { label: string; metric: PopulationMovementMetric }[];
}) {
  return (
    <div>
      <p className="text-[0.625rem] font-semibold text-muted-foreground">{title}</p>
      <div className="mt-1 grid grid-cols-3 gap-2">
        {metrics.map((item) => (
          <div key={item.metric}>
            <p className="text-[0.5625rem] text-muted-foreground">{item.label}</p>
            <p className="text-xs font-semibold tabular-nums">
              {count(getPopulationMovementLatest(geography, item.metric)?.value)}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}

export function PopulationMovementContext({ municipalities }: { municipalities: Municipality[] }) {
  if (municipalities.length === 0) return null;

  return (
    <Panel title="Migratiestromen" aside={<SourceTag source="statbel" status="actual" />}>
      <p className="mb-3 text-xs leading-relaxed text-muted-foreground">
        Jaarlijkse geregistreerde verhuisbewegingen in 2025. Het gaat om bewegingen, niet noodzakelijk om unieke personen.
        Internationale immigratie omvat ook wijzigingen van register en herinschrijvingen; internationale emigratie omvat ook
        wijzigingen van register en ambtshalve schrappingen.
      </p>
      <div className="grid gap-3 md:grid-cols-2">
        {municipalities.map((municipality) => {
          const context = getPopulationMovementContext(municipality.id, municipality.province, municipality.region);
          const geographies = [
            { label: municipality.name, record: context.municipality, isMunicipality: true },
            { label: municipality.region === "Brussel" ? "Provincie (n.v.t.)" : \`Provincie \${municipality.province}\`, record: context.province, isMunicipality: false },
            { label: \`Gewest \${municipality.region}\`, record: context.region, isMunicipality: false },
            ...(context.community ? [{ label: "Duitstalige Gemeenschap", record: context.community, isMunicipality: false }] : []),
            { label: "België", record: context.belgium, isMunicipality: false },
          ];

          return (
            <div key={municipality.id} className="rounded-sm border border-border bg-background p-3">
              <p className="mb-3 text-[0.6875rem] font-semibold text-muted-foreground">{municipality.name} · 2025</p>
              <div className="grid gap-3 sm:grid-cols-2">
                <MetricGroup title="Binnenlandse verhuisbewegingen" geography={context.municipality} metrics={internalMetrics} />
                <MetricGroup title="Internationale migratie" geography={context.municipality} metrics={internationalMetrics} />
              </div>
              <div className="mt-3 grid gap-2 sm:grid-cols-2">
                <div>
                  <p className="text-[0.5625rem] text-muted-foreground">Saldo binnenlandse migratie · 1992–2025</p>
                  <Sparkline series={getPopulationMovementSeries(context.municipality, "internalBalance")} />
                </div>
                <div>
                  <p className="text-[0.5625rem] text-muted-foreground">Saldo internationale migratie · 1992–2025</p>
                  <Sparkline series={getPopulationMovementSeries(context.municipality, "internationalBalance")} />
                </div>
              </div>
              <div className="mt-3 grid gap-2 border-t border-border pt-3 sm:grid-cols-2">
                {geographies.slice(1).map((geography) => (
                  <div key={geography.label} className="rounded-sm bg-muted/30 p-2">
                    <p className="mb-2 text-[0.625rem] font-semibold text-muted-foreground">{geography.label}</p>
                    <div className="grid gap-2">
                      <MetricGroup title="Binnenlands" geography={geography.record} metrics={internalMetrics} />
                      <MetricGroup title="Internationaal" geography={geography.record} metrics={internationalMetrics} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>
      <p className="mt-3 text-[0.625rem] leading-relaxed text-muted-foreground">
        Instroom en uitstroom op gewest-, provincie- en nationaal niveau tellen enkel bewegingen die de grens van dat gebied overschrijden.
        Ze zijn dus niet gelijk aan de som van de gemeentelijke instroom en uitstroom. De Duitstalige Gemeenschap toont alleen het netto
        binnenlandse saldo en internationale stromen; interne instroom/uitstroom kan zonder herkomst-bestemmingsmatrix niet correct worden berekend.
      </p>
      <p className="mt-1 text-[0.625rem] leading-relaxed text-muted-foreground">
        Provinciale bronreeksen vóór 2024 volgen de historische provinciegrenzen. De gegevens voor 2024–2025 volgen de huidige gemeentegrenzen.
        In 2025 bevat de bron kleine afwijkingen van één à twee bewegingen tussen gemeentelijke totalen en sommige gewestelijke, provinciale en nationale aggregaten. De gepubliceerde waarden zijn zonder correctie overgenomen.
      </p>
      <a
        href={POPULATION_MOVEMENT_METADATA.sourceUrl}
        target="_blank"
        rel="noreferrer"
        className="mt-2 inline-flex text-[0.625rem] font-medium text-primary underline underline-offset-2"
      >
        Statbel · bevolkingsstromen per gemeente 1992–2025
      </a>
    </Panel>
  );
}
