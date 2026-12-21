import type { Municipality } from "@/data";
import {
  HOUSING_BUILDING_TYPE_LABELS,
  HOUSING_PROPERTY_TYPE_LABELS,
  HOUSING_SOURCE_METADATA,
  getBuildingPermitAnnual,
  getBuildingPermitYtd,
  getBuildingStockSummary,
  getHousingCensusSummary,
  getHousingComparisonGeographies,
  getLatestRealEstate,
  getRealEstateLatestPeriod,
  type PricePropertyType,
} from "@/data";

const numberFormat = new Intl.NumberFormat("nl-BE", { maximumFractionDigits: 0 });
const percentFormat = new Intl.NumberFormat("nl-BE", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const euroFormat = new Intl.NumberFormat("nl-BE", { style: "currency", currency: "EUR", maximumFractionDigits: 0 });

function count(value: number | null | undefined): string {
  return typeof value === "number" ? numberFormat.format(value) : "—";
}

function percent(value: number | null | undefined): string {
  return typeof value === "number" ? `${percentFormat.format(value)}%` : "—";
}

function euro(value: number | null | undefined): string {
  return typeof value === "number" ? euroFormat.format(value) : "Niet gepubliceerd";
}

function SourceLink({ href, children }: { href: string; children: string }) {
  return (
    <a href={href} target="_blank" rel="noreferrer" className="font-medium text-primary underline-offset-2 hover:underline">
      {children}
    </a>
  );
}

function ComparisonRows({
  rows,
  renderValue,
}: {
  rows: { code: string; label: string }[];
  renderValue: (code: string) => string;
}) {
  return (
    <div className="mt-2 space-y-1">
      {rows.map((row) => (
        <div key={row.code} className="flex items-center justify-between gap-3 text-xs">
          <span className="min-w-0 truncate text-muted-foreground">{row.label}</span>
          <span className="shrink-0 font-medium tabular-nums">{renderValue(row.code)}</span>
        </div>
      ))}
    </div>
  );
}

function Subheading({ children }: { children: string }) {
  return <h4 className="mb-1 text-xs font-semibold tracking-wide text-foreground">{children}</h4>;
}

export default function HousingContext({ municipality }: { municipality: Municipality }) {
  const geographies = getHousingComparisonGeographies(municipality.id);
  const aggregateGeographies = geographies.filter((geo) => geo.level !== "community");
  const stock = getBuildingStockSummary(municipality.id, 2026);
  const stock2023 = getBuildingStockSummary(municipality.id, 2023);
  const census = getHousingCensusSummary(municipality.id, 2021);
  const census2011 = getHousingCensusSummary(municipality.id, 2011);
  const permits2025 = getBuildingPermitAnnual(municipality.id, 2025);
  const permitsYtd = getBuildingPermitYtd(municipality.id);
  const latestPeriod = getRealEstateLatestPeriod();
  const propertyTypes: PricePropertyType[] = ["allHouses", "apartments", "attachedHouses", "detachedHouses"];
  const latestPrices = propertyTypes.map((propertyType) => ({
    propertyType,
    record: getLatestRealEstate(municipality.id, propertyType),
  }));
  const hasData = Boolean(stock || census || permits2025 || permitsYtd || latestPrices.some((item) => item.record));

  if (!hasData) return null;

  const stockComparison = geographies.filter((geo) => geo.level !== "municipality" && getBuildingStockSummary(geo.code, 2026));
  const censusComparison = geographies.filter((geo) => geo.level !== "municipality" && getHousingCensusSummary(geo.code, 2021));
  const permitComparison = geographies.filter((geo) => geo.level !== "municipality" && getBuildingPermitAnnual(geo.code, 2025));
  const priceComparison = aggregateGeographies.filter((geo) => geo.level !== "municipality" && getLatestRealEstate(geo.code, "allHouses"));

  return (
    <section className="space-y-3">
      <div className="flex items-center justify-between gap-3">
        <h3 className="text-sm font-semibold">Wonen en vastgoed</h3>
        <span className="text-[11px] text-muted-foreground">Statbel</span>
      </div>

      <div className="rounded-lg border border-border/60 bg-card/40 p-3">
        <div className="flex items-baseline justify-between gap-2">
          <Subheading>Woningvoorraad · 2026</Subheading>
          <SourceLink href={HOUSING_SOURCE_METADATA.buildingStock.sourceUrls[3]}>Bron</SourceLink>
        </div>
        {stock ? (
          <>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <div className="text-lg font-semibold tabular-nums">{count(stock.dwellings)}</div>
                <div className="text-[11px] text-muted-foreground">Kadastrale woongelegenheden</div>
              </div>
              <div>
                <div className="text-lg font-semibold tabular-nums">{count(stock.buildings)}</div>
                <div className="text-[11px] text-muted-foreground">Gebouwen</div>
              </div>
            </div>
            <ComparisonRows
              rows={stockComparison}
              renderValue={(code) => {
                const value = getBuildingStockSummary(code, 2026);
                return value ? `${count(value.dwellings)} · ${percent(value.apartmentShare)} appartementen` : "—";
              }}
            />
            <div className="mt-3 border-t border-border/50 pt-2">
              <Subheading>Woongelegenheden naar gebouwtype</Subheading>
              <div className="grid grid-cols-2 gap-x-3 gap-y-1">
                {Object.entries(stock.dwellingsByType).map(([type, value]) => (
                  <div key={type} className="flex items-center justify-between gap-2 text-[11px]">
                    <span className="min-w-0 truncate text-muted-foreground">{HOUSING_BUILDING_TYPE_LABELS[type] ?? type}</span>
                    <span className="shrink-0 font-medium tabular-nums">{count(value)}</span>
                  </div>
                ))}
              </div>
            </div>
            <div className="mt-3 grid grid-cols-2 gap-x-3 gap-y-2 border-t border-border/50 pt-2 text-xs">
              <div><span className="text-muted-foreground">Gebouwen vóór 1946</span><div className="font-medium tabular-nums">{percent(stock.pre1946Share)}</div></div>
              <div><span className="text-muted-foreground">Gebouwen na 2011</span><div className="font-medium tabular-nums">{percent(stock.post2011Share)}</div></div>
              <div><span className="text-muted-foreground">Centrale verwarming of airco</span><div className="font-medium tabular-nums">{percent(stock.centralHeatingOrAirConditioningShare)}</div></div>
              <div><span className="text-muted-foreground">Gebouwen met badkamer</span><div className="font-medium tabular-nums">{percent(stock.bathroomShare)}</div></div>
              <div><span className="text-muted-foreground">Gebouwen met garage/parking</span><div className="font-medium tabular-nums">{percent(stock.garageOrParkingShare)}</div></div>
              {stock2023 && (
                <div><span className="text-muted-foreground">Evolutie woongelegenheden sinds 2023</span><div className="font-medium tabular-nums">{count(stock.dwellings - stock2023.dwellings)}</div></div>
              )}
            </div>
          </>
        ) : <p className="text-xs text-muted-foreground">Geen gemeentelijke woningvoorraad beschikbaar.</p>}
        <p className="mt-2 text-[11px] text-muted-foreground">
          Kadastrale woongelegenheden zijn niet hetzelfde als bewoonde woningen. Het aandeel appartementen is berekend op basis van woongelegenheden in gebouwen met appartementen.
        </p>
      </div>

      <div className="rounded-lg border border-border/60 bg-card/40 p-3">
        <div className="flex items-baseline justify-between gap-2">
          <Subheading>Eigendom en bewoning · Census 2021</Subheading>
          <div className="flex items-center gap-2 text-[11px]">
            <SourceLink href={HOUSING_SOURCE_METADATA.census.ownershipSourceUrl}>Woningbezit</SourceLink>
            <span className="text-muted-foreground">·</span>
            <SourceLink href={HOUSING_SOURCE_METADATA.census.occupancySourceUrl}>Bewoning</SourceLink>
          </div>
        </div>
        {census ? (
          <>
            <div className="grid grid-cols-3 gap-2">
              <div>
                <div className="text-lg font-semibold tabular-nums">{percent(census.ownerShare)}</div>
                <div className="text-[11px] text-muted-foreground">Eigenaar-bewoond</div>
              </div>
              <div>
                <div className="text-lg font-semibold tabular-nums">{percent(census.renterShare)}</div>
                <div className="text-[11px] text-muted-foreground">Huurwoning</div>
              </div>
              <div>
                <div className="text-lg font-semibold tabular-nums">{percent(census.unoccupiedShare)}</div>
                <div className="text-[11px] text-muted-foreground">Niet-bewoond</div>
              </div>
            </div>
            <ComparisonRows
              rows={censusComparison}
              renderValue={(code) => {
                const value = getHousingCensusSummary(code, 2021);
                return value ? `${percent(value.ownerShare)} eigenaar · ${percent(value.renterShare)} huur · ${percent(value.unoccupiedShare)} niet-bewoond` : "—";
              }}
            />
            {census2011 && (
              <p className="mt-2 text-[11px] text-muted-foreground">
                Eigenaar-bewoond: {percent(census2011.ownerShare)} in 2011, tegenover {percent(census.ownerShare)} in 2021.
              </p>
            )}
          </>
        ) : <p className="text-xs text-muted-foreground">Geen Census-gegevens beschikbaar.</p>}
        <p className="mt-2 text-[11px] text-muted-foreground">
          Eigenaar- en huurpercentages hebben betrekking op bewoonde conventionele woningen. Niet-bewoonde conventionele woningen zijn geen zuivere leegstandscijfers: tweede verblijven en seizoenswoningen kunnen meetellen.
        </p>
      </div>

      <div className="rounded-lg border border-border/60 bg-card/40 p-3">
        <div className="flex items-baseline justify-between gap-2">
          <Subheading>Bouwvergunningen</Subheading>
          <div className="flex items-center gap-2 text-[11px]">
            <SourceLink href={HOUSING_SOURCE_METADATA.buildingPermits.annualSourceUrl}>Jaarbron</SourceLink>
            <span className="text-muted-foreground">·</span>
            <SourceLink href={HOUSING_SOURCE_METADATA.buildingPermits.monthlySourceUrl}>Maandbron</SourceLink>
          </div>
        </div>
        {permits2025 ? (
          <>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <div className="text-lg font-semibold tabular-nums">{count(permits2025.residentialNewDwellings)}</div>
                <div className="text-[11px] text-muted-foreground">Nieuwe woongelegenheden vergund · 2025</div>
              </div>
              <div>
                <div className="text-lg font-semibold tabular-nums">{count(permits2025.residentialRenovations)}</div>
                <div className="text-[11px] text-muted-foreground">Renovatievergunningen · 2025</div>
              </div>
            </div>
            <ComparisonRows
              rows={permitComparison}
              renderValue={(code) => {
                const value = getBuildingPermitAnnual(code, 2025);
                return value ? count(value.residentialNewDwellings) : "—";
              }}
            />
          </>
        ) : <p className="text-xs text-muted-foreground">Geen jaarlijkse vergunningencijfers beschikbaar.</p>}
        {permitsYtd && (
          <p className="mt-2 border-t border-border/50 pt-2 text-xs">
            <strong>2026 tot en met maand {permitsYtd.throughMonth}:</strong> {count(permitsYtd.metrics.residentialNewDwellings)} nieuwe woongelegenheden en {count(permitsYtd.metrics.residentialRenovations)} renovatievergunningen.
          </p>
        )}
        <p className="mt-2 text-[11px] text-muted-foreground">
          Vergunningen meten geplande of toegelaten werken, niet het aantal effectief voltooide woningen. {HOUSING_SOURCE_METADATA.buildingPermits.municipalityReconciliationNote}
        </p>
      </div>

      <div className="rounded-lg border border-border/60 bg-card/40 p-3">
        <div className="flex items-baseline justify-between gap-2">
          <Subheading>Vastgoedprijzen · {latestPeriod.period} {latestPeriod.year}</Subheading>
          <SourceLink href={HOUSING_SOURCE_METADATA.realEstate.sourceUrl}>Bron</SourceLink>
        </div>
        <div className="space-y-2">
          {latestPrices.map(({ propertyType, record }) => (
            <div key={propertyType} className="flex items-start justify-between gap-3 border-b border-border/40 pb-2 last:border-0 last:pb-0">
              <div className="min-w-0">
                <div className="text-xs font-medium">{HOUSING_PROPERTY_TYPE_LABELS[propertyType]}</div>
                <div className="text-[11px] text-muted-foreground">{count(record?.transactions)} transacties</div>
              </div>
              <div className="shrink-0 text-right text-sm font-semibold tabular-nums">{euro(record?.median)}</div>
            </div>
          ))}
        </div>
        {priceComparison.length > 1 && (
          <div className="mt-3 border-t border-border/50 pt-2">
            <div className="text-[11px] font-semibold text-muted-foreground">Mediaanprijs alle huizen · vergelijking</div>
            <ComparisonRows
              rows={priceComparison}
              renderValue={(code) => euro(getLatestRealEstate(code, "allHouses")?.median)}
            />
          </div>
        )}
        <p className="mt-2 text-[11px] text-muted-foreground">
          Mediaanprijzen worden niet gepubliceerd bij minder dan {HOUSING_SOURCE_METADATA.realEstate.medianSuppressionThreshold} geldige transacties. Een ontbrekende prijs is dus geen nulwaarde.
        </p>
      </div>
    </section>
  );
}
