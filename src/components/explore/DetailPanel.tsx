import { Link } from "@tanstack/react-router";
import { ArrowUpRight, MapPin, MousePointerClick, TrainFront, X } from "lucide-react";

import { AsylumNationalContext } from "@/components/common/AsylumNationalContext";
import { NationalityAcquisitionContext } from "@/components/common/NationalityAcquisitionContext";
import { NationalityPopulationContext } from "@/components/common/NationalityPopulationContext";
import { PopulationOriginContext } from "@/components/common/PopulationOriginContext";
import { PopulationMovementContext } from "@/components/common/PopulationMovementContext";
import HousingContext from "@/components/explore/HousingContext";
import CadastralLandAreaContext from "@/components/explore/CadastralLandAreaContext";
import VehicleFleetContext from "@/components/explore/VehicleFleetContext";
import { SourceTag } from "@/components/common/SourceTag";
import { TransitAttribution } from "@/components/common/TransitAttribution";
import { SectionLabel } from "@/components/common/Panel";
import { Sparkline } from "@/components/common/Sparkline";
import {
  ELECTION_LABEL,
  LATEST_YEAR,
  formatValue,
  getElectionResult,
  getElectionResultByType,
  getElectionListColor,
  getIndicators,
  getLayer,
  getLayerRows,
  getLeadingListCounts,
  getLeadingListCountsByType,
  getMunicipalities,
  getMunicipality,
  getSeries,
  getRailStationCount,
  getTransitStopCounts,
  getAgeComposition,
  getRegionalAgeComposition,
  getProvinceAgeComposition,
  getBelgiumAgeComposition,
  getHouseholdComposition,
  getProvinceHouseholdComposition,
  getRegionalHouseholdComposition,
  getBelgiumHouseholdComposition,
  HOUSEHOLD_METADATA,
  getFiscalIncomeContext,
  FISCAL_INCOME_METADATA,
  getADIProfileContext,
  ADI_METADATA,
  getLabourMarketContext,
  LABOUR_MARKET_METADATA,
  LABOUR_MARKET_METRICS,
  getBusinessSurvivalContext,
  ACTIVE_VAT_ENTERPRISES_METADATA,
  getBusinessSurvivalSeries,
  BUSINESS_SURVIVAL_HORIZONS,
  BUSINESS_SURVIVAL_METADATA,
  getRegionalWageSeries,
  getRegionalWageLatest,
  REGIONAL_WAGE_METADATA,
  getPovertyContext,
  getPovertySeries,
  getPovertyLatest,
  POVERTY_INDICATORS,
  POVERTY_METADATA,
  getEducationContext,
  getEducationLatest,
  getEducationSeriesWithRegionFallback,
  EDUCATION_AGE_BANDS,
  EDUCATION_LEVELS,
  EDUCATION_METADATA,
  EDUCATION_ORIENTATION_LABELS,
  getStatbelEducationContext,
  getStatbelNeetSeries,
  getStatbelLifelongLearningSeries,
  STATBEL_EDUCATION_METADATA,
  STATBEL_EDUCATION_REGIONAL_METADATA,
  getRoadSafetyContext,
  getRoadSafetySeries,
  getRoadSafetyLatest,
  ROAD_SAFETY_METADATA,
  getSafetyMonitorContext,
  getSafetyMonitorSeries,
  getSafetyMonitorLatest,
  SAFETY_MONITOR_METADATA,
  AGE_COMPOSITION_METADATA,
  getValue,
  type LayerId,
  type LayerRow,
  type Municipality,
} from "@/data";


function RankList({ title, rows, onSelect }: { title: string; rows: LayerRow[]; onSelect: (id: string) => void }) {
  return (
    <div>
      <SectionLabel className="mb-1.5">{title}</SectionLabel>
      <ol className="divide-y divide-border border-y border-border">
        {rows.map(({ municipality: m, value }, i) => (
          <li key={m.id}>
            <button
              type="button"
              onClick={() => onSelect(m.id)}
              className="grid w-full grid-cols-[1.25rem_minmax(0,1fr)_auto] items-baseline gap-2 px-2 py-2 text-left text-sm transition-colors hover:bg-accent/60 focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring"
            >
              <span className="tabular-nums text-xs text-subtle">{i + 1}</span>
              <span className="truncate font-medium">{m.name}</span>
              <span className="tabular-nums font-semibold">{value}</span>
            </button>
          </li>
        ))}
      </ol>
    </div>
  );
}

function Overview({ fillLayer, onSelect }: { fillLayer: LayerId | undefined; onSelect: (id: string) => void }) {
  const isElectionLayer = fillLayer === "elections" || fillLayer === "electionsEuropean" || fillLayer === "electionsRegional";
  const theme = fillLayer === "density" ? "density" : fillLayer === "medianAge" ? "medianAge" : fillLayer === "unemployment" ? "unemployment" : fillLayer === "income" ? "income" : fillLayer === "carsPer1000" ? "carsPer1000" : "population";
  const label = fillLayer === "electionsEuropean"
    ? "Europese verkiezingen 2024"
    : fillLayer === "electionsRegional"
      ? "Regionale verkiezingen 2024"
      : isElectionLayer ? "Kamerverkiezingen 2024" : getLayer(theme)?.label ?? "";
  const ranked = getLayerRows(theme).sort((x, y) => y.sortValue - x.sortValue);
  const counts = fillLayer === "electionsEuropean"
    ? getLeadingListCountsByType("european")
    : fillLayer === "electionsRegional"
      ? getLeadingListCountsByType("regional")
      : getLeadingListCounts(2024);
  const total = getMunicipalities().length;

  return (
    <div className="flex flex-col gap-6 p-5">
      <div>
        <div className="flex size-10 items-center justify-center rounded-sm bg-primary text-primary-foreground">
          <MousePointerClick className="size-5" aria-hidden />
        </div>
        <h2 className="mt-4 text-2xl font-extrabold leading-tight tracking-[-0.035em]">Kies een plaats om te beginnen</h2>
        <p className="mt-1 text-[0.8125rem] leading-relaxed text-muted-foreground">
          Klik op een stad of gemeente op de kaart of in de lijst om het profiel te zien. De kleur van de kaart volgt het
          thema dat je links aanzet.
        </p>
      </div>

      {isElectionLayer && (
        <div>
          <SectionLabel className="mb-1.5">{`Grootste lijst · ${label} · aantal gemeenten`}</SectionLabel>
          <ul className="flex flex-col gap-1.5 rounded-md border border-border bg-card p-3 text-xs">
            {counts.map((item) => (
              <li key={item.id} className="grid grid-cols-[minmax(0,1fr)_4rem_2rem] items-center gap-2">
                <span className="truncate text-muted-foreground">{item.label}</span>
                <span className="h-2 overflow-hidden rounded-full bg-muted" aria-hidden>
                  <span className="block h-full rounded-full" style={{ width: `${(item.count / total) * 100}%`, background: item.color }} />
                </span>
                <span className="text-right font-semibold tabular-nums">{item.count}</span>
              </li>
            ))}
          </ul>
          <SourceTag source="elections" status="actual" className="mt-2 block" />
        </div>
      )}

      {!isElectionLayer && (
        <>
          <div className="flex items-center justify-between gap-2">
            <SectionLabel>{`${label} · ${theme === "income" ? "2024" : theme === "carsPer1000" ? "2026" : "2026"}`}</SectionLabel>
            <SourceTag source={theme === "unemployment" ? "rva" : "statbel"} status="actual" />
          </div>
          <RankList title="Hoogste" rows={ranked.slice(0, 5)} onSelect={onSelect} />
          <RankList title="Laagste" rows={ranked.slice(-5).reverse()} onSelect={onSelect} />
          <p className="border-l-2 border-primary bg-primary/5 p-3 text-xs leading-relaxed text-muted-foreground">
            {theme === "population" ? (
              <><span className="font-medium text-primary">Officiële Statbel-cijfers.</span> De rangschikking gebruikt de bevolking op 1 januari 2026.</>
            ) : theme === "density" ? (
              <><span className="font-medium text-primary">Statbel 1992–2026.</span> Bevolkingsdichtheid is het aantal inwoners per km² op 1 januari. De berekening gebruikt de officiële bevolking en de oppervlakte van dat jaar.</>
            ) : theme === "medianAge" ? (
              <><span className="font-medium text-primary">Statbel 2026.</span> De mediane leeftijd is berekend uit de verdeling per leeftijdsjaar, nadat nationaliteits- en burgerlijke-staatcategorieën zijn samengevoegd.</>
            ) : theme === "income" ? (
              <><span className="font-medium text-primary">Officiële Statbel-cijfers.</span> De welvaartsindex vergelijkt het gemiddeld fiscaal inkomen per inwoner met het Belgische gemiddelde (België = 100), inkomstenjaar 2024.</>
            ) : theme === "carsPer1000" ? (
              <><span className="font-medium text-primary">Statbel 2016–2026.</span> Personenwagens volgens gemeente van inschrijving op 1 augustus, gedeeld door de bevolking op 1 januari. Voertuigen van leasingmaatschappijen kunnen aan de gemeente van hun maatschappelijke zetel zijn toegewezen.</>
            ) : (
              <><span className="font-medium text-primary">Officiële RVA-cijfers.</span> De rangschikking toont het jaargemiddelde van werkzoekende uitkeringsgerechtigde volledig werklozen in 2026 (t/m oktober). Dit is een administratieve telling, geen werkloosheidsgraad.</>
            )}
          </p>
        </>
      )}

      {isElectionLayer && (
        <p className="border-l-2 border-primary bg-primary/5 p-3 text-xs leading-relaxed text-muted-foreground">
          <span className="font-medium text-primary">Officiële IBZ-resultaten.</span> {fillLayer === "electionsEuropean"
            ? "De kaart toont per huidige gemeente de grootste lijst bij de Europese verkiezingen van 2024."
            : fillLayer === "electionsRegional"
              ? "De kaart toont per gemeente de grootste lijst voor het bevoegde regionale parlement in 2024: Vlaams, Waals of Brussels Hoofdstedelijk Parlement."
              : "De kaart toont per huidige gemeente de grootste lijst bij de Kamerverkiezingen van 2024. Het profiel bevat ook de resultaten van 2019."}
        </p>
      )}
    </div>
  );
}

function Profile({ m, onSelect, onClear }: { m: Municipality; onSelect: (id: string) => void; onClear: () => void }) {
  const election2019 = getElectionResult(m.id, 2019);
  const election2024 = getElectionResult(m.id, 2024);
  const european2024 = getElectionResultByType(m.id, "european");
  const regional2024 = getElectionResultByType(m.id, "regional");
  const germanCommunity2024 = getElectionResultByType(m.id, "germanCommunity");
  const railPointCount = getRailStationCount(m.id);
  const transitStopCounts = getTransitStopCounts(m.id);
  const ageComposition = getAgeComposition(m.id);
  const regionalAgeComposition = getRegionalAgeComposition(m.region);
  const provinceAgeComposition = m.region === "Brussel" ? undefined : getProvinceAgeComposition(m.province);
  const belgiumAgeComposition = getBelgiumAgeComposition();
  const householdComposition = getHouseholdComposition(m.id);
  const provinceHouseholds = m.region === "Brussel" ? undefined : getProvinceHouseholdComposition(m.province);
  const regionalHouseholds = getRegionalHouseholdComposition(m.region);
  const belgiumHouseholds = getBelgiumHouseholdComposition();
  const fiscalIncomeContext = getFiscalIncomeContext(m.id);
  const adiContext = getADIProfileContext(m.id);
  const labourMarketContext = getLabourMarketContext(m.region);
  const businessSurvivalContext = getBusinessSurvivalContext(m.province, m.region);
  const regionalWageSeries = getRegionalWageSeries(m.region);
  const regionalWageLatest = getRegionalWageLatest(m.region);
  const povertyContext = getPovertyContext(m.province, m.region);
  const educationContext = getEducationContext(m.province, m.region);
  const educationGeography = educationContext.province ?? educationContext.region;
  const statbelEducationContext = getStatbelEducationContext(m.id, m.province, m.region);
  const statbelAttainment = statbelEducationContext.municipality?.values ?? [];
  const statbelAttainmentLatest = statbelAttainment.at(-1);
  const statbelHighShareSeries = statbelAttainment.map((point) => ({ year: point.year, value: point.highShare }));
  const statbelRegionAttainmentLatest = statbelEducationContext.region.values.at(-1);
  const neetSeries = getStatbelNeetSeries(m.region);
  const roadSafetyContext = getRoadSafetyContext(m.id, m.province, m.region);
  const roadSafetyMunicipality = roadSafetyContext.municipality;
  const roadSafetyLatestPoint = roadSafetyMunicipality?.values.at(-1);
  const roadSafetyAccidents = getRoadSafetySeries(roadSafetyMunicipality, "accidentsPer100Km");
  const roadSafetyCasualties = getRoadSafetySeries(roadSafetyMunicipality, "seriousCasualtiesPer100Km");
  const roadSafetyAccidentsLatest = getRoadSafetyLatest(roadSafetyMunicipality, "accidentsPer100Km");
  const roadSafetyCasualtiesLatest = getRoadSafetyLatest(roadSafetyMunicipality, "seriousCasualtiesPer100Km");
  const roadSafetyRegionAccidents = getRoadSafetyLatest(roadSafetyContext.region, "accidentsPer100Km");
  const roadSafetyRegionCasualties = getRoadSafetyLatest(roadSafetyContext.region, "seriousCasualtiesPer100Km");
  const safetyMonitorContext = getSafetyMonitorContext(m.province, m.region);
  const safetyFeelingLatest = getSafetyMonitorLatest(safetyMonitorContext, "feelingUnsafe");
  const safetyAvoidLatest = getSafetyMonitorLatest(safetyMonitorContext, "avoidPlaces");
  const safetyFeelingTrend = getSafetyMonitorSeries(m.region, "feelingUnsafe");
  const safetyAvoidTrend = getSafetyMonitorSeries(m.region, "avoidPlaces");
  const earlyLeavers = getEducationSeriesWithRegionFallback(
    educationContext.province?.earlyLeavers ?? [],
    educationContext.region.earlyLeavers,
  );
  const lifelongLearning = getEducationSeriesWithRegionFallback(
    educationContext.province?.lifelongLearning ?? [],
    educationContext.region.lifelongLearning,
  );

  return (
    <div className="flex flex-col gap-6 p-5">
      <header className="grid grid-cols-[minmax(0,1fr)_auto] items-start gap-2">
        <div className="min-w-0">
          <p className="label-caps flex items-center gap-1">
            <MapPin className="size-3" aria-hidden />
            {m.region}
          </p>
          <h2 className="mt-1.5 break-words text-3xl font-extrabold leading-none tracking-[-0.04em]">{m.name}</h2>
          <p className="text-[0.8125rem] text-muted-foreground">{m.province}</p>
        </div>
        <button
          type="button"
          onClick={onClear}
          aria-label="Selectie wissen"
          className="flex size-7 items-center justify-center rounded-md text-subtle transition-colors hover:bg-accent hover:text-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
        >
          <X className="size-4" aria-hidden />
        </button>
      </header>

      <section>
        <div className="mb-2 flex items-center justify-between gap-2">
          <SectionLabel>Indicatoren</SectionLabel>
        </div>
        <dl className="grid grid-cols-2 gap-2">
          {getIndicators().map((ind) => {
            const series = getSeries(m.id, ind.id);
            const periodLabel = series.length === 1
              ? String(series[0]?.year ?? LATEST_YEAR)
              : series.length > 1
                ? `${series[0]?.year}–${series[series.length - 1]?.year ?? LATEST_YEAR}`
                : "Geen data";
            return (
            <div key={ind.id} className="rounded-sm border border-border bg-card p-3">
              <div className="flex items-center justify-between gap-1">
                <dt className="truncate text-xs text-muted-foreground">{ind.shortLabel}</dt>
                <SourceTag source={ind.proposedSource} status="actual" />
              </div>
              <dd className="mt-1.5 text-xl font-extrabold tabular-nums">
                {formatValue(ind, getValue(m.id, ind.id))}
                <span className="ml-1 text-[0.625rem] font-normal text-subtle">{ind.unit}</span>
              </dd>
              <div className="mt-1.5 flex items-center justify-between">
                <Sparkline series={series} />
                <span className="tabular-nums text-[0.5625rem] text-subtle">{periodLabel}</span>
              </div>
            </div>
          );
          })}
        </dl>
        <p className="mt-3 border-l-2 border-primary bg-primary/5 p-3 text-xs leading-relaxed text-muted-foreground">
          <span className="font-medium text-primary">Over de RVA-cijfers.</span> Dit is het jaargemiddelde van volledig werklozen die een uitkering ontvangen en als werkzoekend geregistreerd zijn (UVW-WZ). Het is een administratieve telling, geen algemeen werkloosheidspercentage. Het omvat dus niet noodzakelijk alle mensen zonder werk of alle werkzoekenden. Voor 2026 zijn de cijfers beschikbaar tot en met oktober.
        </p>
        {getValue(m.id, "activeVatEnterprises") !== undefined && (
          <p className="mt-2 border-l-2 border-primary bg-primary/5 p-3 text-xs leading-relaxed text-muted-foreground">
            <span className="font-medium text-primary">Over de ondernemingscijfers.</span> Dit is een momentopname van actieve btw-plichtige eenheden op 31 december 2025, ingedeeld naar de locatie van de hoofdzetel. Het telt geen afzonderlijke vestigingen of werkplekken en is geen jaarlijkse tijdreeks. De Belgische totalen bevatten ook buitenlandse en onbekende hoofdzetels die niet aan gemeenten worden toegewezen.{" "}
            <a href={ACTIVE_VAT_ENTERPRISES_METADATA.sourceUrl} target="_blank" rel="noreferrer" className="font-medium text-primary underline underline-offset-2">Statbel · btw-plichtige ondernemingen</a>
          </p>
        )}
      </section>

      {labourMarketContext && (
        <section>
          <div className="mb-2 flex items-center justify-between gap-2">
            <SectionLabel>Arbeidsmarktcontext · {m.region}</SectionLabel>
            <span className="text-[0.625rem] tabular-nums text-subtle">{LABOUR_MARKET_METADATA.latestYear}</span>
          </div>
          <div className="grid grid-cols-2 gap-2">
            {LABOUR_MARKET_METRICS.map((metric) => {
              const regionSeries = labourMarketContext.region[metric.id];
              const belgiumSeries = labourMarketContext.belgium[metric.id];
              const regionValue = regionSeries.at(-1)?.value;
              const belgiumValue = belgiumSeries.at(-1)?.value;
              const difference = regionValue !== undefined && belgiumValue !== undefined
                ? regionValue - belgiumValue
                : undefined;
              return (
                <div key={metric.id} className="rounded-sm border border-border bg-card p-3">
                  <p className="text-xs text-muted-foreground">{metric.label} · {metric.ageLabel}</p>
                  <p className="mt-1 text-xl font-extrabold tabular-nums">
                    {formatValue({ decimals: 1 }, regionValue)}%
                  </p>
                  <p className="mt-0.5 text-xs text-muted-foreground">
                    België: {formatValue({ decimals: 1 }, belgiumValue)}%
                    {difference !== undefined && (
                      <span> · {difference > 0 ? "+" : ""}{formatValue({ decimals: 1 }, difference)} pp</span>
                    )}
                  </p>
                  <div className="mt-2 flex items-center justify-between gap-2">
                    <Sparkline series={regionSeries} />
                    <span className="text-[0.5625rem] tabular-nums text-subtle">2021–2025</span>
                  </div>
                  <p className="mt-2 text-[0.625rem] leading-relaxed text-muted-foreground">{metric.definition}</p>
                </div>
              );
            })}
          </div>
          <p className="mt-2 text-[0.6875rem] leading-relaxed text-muted-foreground">
            Dit zijn gewestelijke EAK/LFS-steekproefschattingen, geen gemeentecijfers. De ILO-werkloosheidsgraad is niet vergelijkbaar met de administratieve RVA-telling hierboven. {LABOUR_MARKET_METADATA.geographyNote} {LABOUR_MARKET_METADATA.surveyNote}
          </p>
          <p className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-xs">
            <a href={LABOUR_MARKET_METADATA.employmentSourceUrl} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 font-medium text-primary underline underline-offset-2">
              Statbel · werkzaamheid <ArrowUpRight className="size-3" aria-hidden />
            </a>
            <a href={LABOUR_MARKET_METADATA.unemploymentActivitySourceUrl} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 font-medium text-primary underline underline-offset-2">
              Statbel · werkloosheid en activiteit <ArrowUpRight className="size-3" aria-hidden />
            </a>
          </p>
          <SourceTag source="statbel" status="actual" className="mt-2 block" />
        </section>
      )}

      {businessSurvivalContext && (
        <section>
          <div className="mb-2 flex items-center justify-between gap-2">
            <SectionLabel>Bedrijfsoverleving</SectionLabel>
            <span className="text-[0.625rem] text-subtle">Statbel</span>
          </div>
          <div className="grid grid-cols-2 gap-2">
            {BUSINESS_SURVIVAL_HORIZONS.map((horizon) => {
              const geography = businessSurvivalContext.province ?? businessSurvivalContext.region;
              const series = getBusinessSurvivalSeries(horizon.id, geography);
              const latest = series.at(-1);
              const regionSeries = getBusinessSurvivalSeries(horizon.id, businessSurvivalContext.region);
              const regionLatest = regionSeries.at(-1);
              return (
                <div key={horizon.id} className="rounded-sm border border-border bg-card p-3">
                  <p className="text-xs text-muted-foreground">{horizon.label}</p>
                  <p className="mt-1 text-xl font-extrabold tabular-nums">
                    {formatValue({ decimals: 1 }, latest?.value)}%
                  </p>
                  <p className="mt-0.5 text-xs text-muted-foreground">
                    {geography.name} · cohort {latest?.year}
                  </p>
                  {geography.level === "province" && regionLatest && (
                    <p className="mt-0.5 text-xs text-muted-foreground">
                      Gewest {businessSurvivalContext.region.name}: {formatValue({ decimals: 1 }, regionLatest.value)}%
                    </p>
                  )}
                  <div className="mt-2 flex items-center justify-between gap-2">
                    <Sparkline series={series} />
                    <span className="text-[0.5625rem] tabular-nums text-subtle">
                      {series[0]?.year}–{latest?.year}
                    </span>
                  </div>
                  <p className="mt-2 text-[0.625rem] leading-relaxed text-muted-foreground">{horizon.definition}</p>
                </div>
              );
            })}
          </div>
          <p className="mt-2 text-[0.6875rem] leading-relaxed text-muted-foreground">
            {BUSINESS_SURVIVAL_METADATA.geographyNote} {BUSINESS_SURVIVAL_METADATA.unitNote} {BUSINESS_SURVIVAL_METADATA.classificationNote}
          </p>
          <p className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-xs">
            <a href={BUSINESS_SURVIVAL_METADATA.sourceUrl} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 font-medium text-primary underline underline-offset-2">
              Statbel · bedrijfsoverleving <ArrowUpRight className="size-3" aria-hidden />
            </a>
          </p>
          <SourceTag source="statbel" status="actual" className="mt-2 block" />
        </section>
      )}

      {regionalWageLatest && (
        <section>
          <div className="mb-2 flex items-center justify-between gap-2">
            <SectionLabel>Gemiddeld bruto maandloon</SectionLabel>
            <span className="text-[0.625rem] tabular-nums text-subtle">Laatste jaar: {regionalWageLatest.year}</span>
          </div>
          <div className="rounded-sm border border-border bg-card p-3">
            <p className="text-xs text-muted-foreground">{m.region} · voltijdse werknemers</p>
            <p className="mt-1 text-2xl font-extrabold tabular-nums">€{formatValue({ decimals: 0 }, regionalWageLatest.value)}</p>
            <div className="mt-2 flex items-center justify-between gap-2">
              <Sparkline series={regionalWageSeries} />
              <span className="text-[0.5625rem] tabular-nums text-subtle">1999–2022</span>
            </div>
          </div>
          <p className="mt-2 text-[0.6875rem] leading-relaxed text-muted-foreground">
            {REGIONAL_WAGE_METADATA.definition} {REGIONAL_WAGE_METADATA.populationNote} {REGIONAL_WAGE_METADATA.wageNote} {REGIONAL_WAGE_METADATA.nominalNote} {REGIONAL_WAGE_METADATA.geographyNote}
          </p>
          <a href={REGIONAL_WAGE_METADATA.sourceUrl} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-primary underline underline-offset-2">
            Statbel · lonen <ArrowUpRight className="size-3" aria-hidden />
          </a>
          <SourceTag source="statbel" status="actual" className="mt-2 block" />
        </section>
      )}

      <section>
        <div className="mb-2 flex items-center justify-between gap-2">
          <SectionLabel>Armoede en ongelijkheid</SectionLabel>
          <span className="text-[0.625rem] tabular-nums text-subtle">EU-SILC · 2025</span>
        </div>
        <details className="group rounded-sm border border-border bg-card">
          <summary className="cursor-pointer list-none px-3 py-2.5 text-xs font-semibold text-primary">
            Bekijk de 6 indicatoren en de tijdreeksen
          </summary>
          <div className="grid grid-cols-2 gap-2 border-t border-border p-2">
            {POVERTY_INDICATORS.map((indicator) => {
              const geography = indicator.provinceAvailable && povertyContext.province
                ? povertyContext.province
                : povertyContext.region;
              const series = getPovertySeries(indicator.id, geography);
              const latest = series.at(-1);
              const regionLatest = getPovertyLatest(indicator.id, povertyContext.region);
              const belgiumLatest = getPovertyLatest(indicator.id, povertyContext.belgium);
              const suffix = indicator.unit === "%" ? "%" : indicator.unit === "×" ? "×" : " pt";
              return (
                <div key={indicator.id} className="rounded-sm border border-border bg-background p-2.5">
                  <p className="text-[0.6875rem] leading-snug text-muted-foreground">{indicator.label}</p>
                  <p className="mt-1 text-lg font-extrabold tabular-nums">
                    {formatValue({ decimals: 1 }, latest?.value)}{suffix}
                  </p>
                  <p className="text-[0.625rem] text-muted-foreground">
                    {geography.name} · {latest?.year}
                  </p>
                  {geography.level === "province" && regionLatest && (
                    <p className="mt-0.5 text-[0.625rem] text-muted-foreground">
                      Gewest: {formatValue({ decimals: 1 }, regionLatest.value)}{suffix}
                    </p>
                  )}
                  {belgiumLatest && (
                    <p className="mt-0.5 text-[0.625rem] text-muted-foreground">
                      België: {formatValue({ decimals: 1 }, belgiumLatest.value)}{suffix}
                    </p>
                  )}
                  <div className="mt-2">
                    <Sparkline series={series} />
                  </div>
                  <p className="mt-1 text-[0.5625rem] leading-relaxed text-muted-foreground">{indicator.definition}</p>
                </div>
              );
            })}
          </div>
        </details>
        <p className="mt-2 text-[0.6875rem] leading-relaxed text-muted-foreground">
          {POVERTY_METADATA.surveyNote} {POVERTY_METADATA.methodologyNote} {POVERTY_METADATA.aggregationNote} {POVERTY_METADATA.geographyNote}
        </p>
        <a href={POVERTY_METADATA.sourceUrl} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-primary underline underline-offset-2">
          Statbel · EU-SILC <ArrowUpRight className="size-3" aria-hidden />
        </a>
        <SourceTag source="statbel" status="actual" className="mt-2 block" />
      </section>

      <section>
        <div className="mb-2 flex items-center justify-between gap-2">
          <SectionLabel>Onderwijs</SectionLabel>
          <span className="text-[0.625rem] tabular-nums text-subtle">Statbel · 2023–2025 / Eurostat · 2024–2025</span>
        </div>
        <div className="grid grid-cols-2 gap-2">
          <div className="col-span-2 rounded-sm border border-border bg-card p-3">
            <p className="text-xs font-semibold">Hoogst behaald onderwijsniveau · gemeente · 25–64 jaar</p>
            <div className="mt-2 grid grid-cols-3 gap-2">
              {([
                { id: "lowShare", label: "Laag" },
                { id: "mediumShare", label: "Gemiddeld" },
                { id: "highShare", label: "Hoog" },
              ] as const).map(({ id, label }) => (
                <div key={id} className="rounded-sm bg-background p-2">
                  <p className="text-[0.625rem] text-muted-foreground">{label}</p>
                  <p className="mt-1 text-lg font-extrabold tabular-nums">
                    {formatValue({ decimals: 1 }, statbelAttainmentLatest?.[id])}%
                  </p>
                </div>
              ))}
            </div>
            <p className="mt-2 text-[0.625rem] text-muted-foreground">
              {m.name} · {statbelAttainmentLatest?.year} · Statbel-registerstatistiek
            </p>
            <p className="mt-1 text-[0.625rem] text-muted-foreground">
              Gewest {statbelEducationContext.region.name}: {formatValue({ decimals: 1 }, statbelRegionAttainmentLatest?.highShare)}% hoogopgeleid
            </p>
            <div className="mt-2"><Sparkline series={statbelHighShareSeries} /></div>
          </div>
          {[
            {
              label: "Vroegtijdige schoolverlaters · 18–24 jaar",
              selected: earlyLeavers,
              unit: "%",
            },
            {
              label: "Deelname aan levenslang leren · 25–64 jaar",
              selected: lifelongLearning,
              unit: "%",
            },
            {
              label: "NEET · 15–29 jaar (geen werk of opleiding)",
              selected: { series: neetSeries, geography: "region" as const },
              unit: "%",
            },
            {
              label: "Levenslang leren · afgelopen 12 maanden · 25–64 jaar",
              selected: { series: getStatbelLifelongLearningSeries(m.region), geography: "region" as const },
              unit: "%",
            },
          ].map(({ label, selected, unit }) => {
            const latest = getEducationLatest(selected.series);
            return (
              <div key={label} className="rounded-sm border border-border bg-card p-3">
                <p className="text-xs leading-snug text-muted-foreground">{label}</p>
                <p className="mt-1 text-xl font-extrabold tabular-nums">{formatValue({ decimals: 1 }, latest?.value)}{unit}</p>
                <p className="text-[0.625rem] text-muted-foreground">{selected.geography === "province" ? educationContext.province?.name : educationContext.region.name} · {latest?.year}</p>
                <div className="mt-2"><Sparkline series={selected.series} /></div>
              </div>
            );
          })}
          <div className="rounded-sm border border-border bg-card p-3">
            <p className="text-xs leading-snug text-muted-foreground">Concentratie tertiaire studenten</p>
            <p className="mt-1 text-xl font-extrabold tabular-nums">{formatValue({ decimals: 2 }, getEducationLatest(educationGeography.tertiaryStudentConcentration)?.value)}×</p>
            <p className="text-[0.625rem] text-muted-foreground">{educationGeography.name} · {getEducationLatest(educationGeography.tertiaryStudentConcentration)?.year}</p>
            <div className="mt-2"><Sparkline series={educationGeography.tertiaryStudentConcentration} /></div>
          </div>
        </div>
        <details className="group mt-2 rounded-sm border border-border bg-card">
          <summary className="cursor-pointer list-none px-3 py-2.5 text-xs font-semibold text-primary">
            Bekijk inschrijvingen, leeftijd, studierichtingen en participatie
          </summary>
          <div className="space-y-3 border-t border-border p-3">
            <div>
              <p className="mb-2 text-xs font-semibold">Leerlingen en studenten naar onderwijsniveau · {getEducationLatest(educationGeography.enrolmentByLevel.prePrimaryToTertiary)?.year}</p>
              <div className="grid grid-cols-2 gap-2">
                {EDUCATION_LEVELS.map(({ id, label }) => {
                  const latest = getEducationLatest(educationGeography.enrolmentByLevel[id]);
                  return (
                    <div key={id} className="rounded-sm border border-border bg-background p-2">
                      <p className="text-[0.625rem] leading-snug text-muted-foreground">{label}</p>
                      <p className="mt-1 text-sm font-bold tabular-nums">{latest ? formatValue({ decimals: 0 }, latest.value) : "n.b."}</p>
                    </div>
                  );
                })}
              </div>
            </div>
            <div>
              <p className="mb-2 text-xs font-semibold">Ingeschreven leerlingen en studenten naar leeftijd · {getEducationLatest(educationGeography.enrolmentByAge.age6to11)?.year}</p>
              <div className="grid grid-cols-2 gap-2">
                {EDUCATION_AGE_BANDS.map(({ id, label }) => {
                  const latest = getEducationLatest(educationGeography.enrolmentByAge[id]);
                  return (
                    <div key={id} className="flex items-center justify-between gap-2 border-b border-border py-1">
                      <span className="text-[0.6875rem] text-muted-foreground">{label}</span>
                      <span className="text-xs font-semibold tabular-nums">{latest ? formatValue({ decimals: 0 }, latest.value) : "n.b."}</span>
                    </div>
                  );
                })}
              </div>
            </div>
            <div>
              <p className="mb-2 text-xs font-semibold">Algemene en beroepsgerichte studierichtingen · hoger secundair</p>
              <div className="grid grid-cols-2 gap-2">
                {(["upperSecondaryGeneral", "upperSecondaryVocational"] as const).map((id) => {
                  const latest = getEducationLatest(educationGeography.orientation[id]);
                  return (
                    <div key={id} className="rounded-sm border border-border bg-background p-2">
                      <p className="text-[0.625rem] text-muted-foreground">{EDUCATION_ORIENTATION_LABELS[id]}</p>
                      <p className="mt-1 text-base font-bold tabular-nums">{latest ? `${formatValue({ decimals: 1 }, latest.value)}%` : "n.b."}</p>
                      <p className="text-[0.5625rem] text-muted-foreground">{latest?.year}</p>
                    </div>
                  );
                })}
              </div>
            </div>
            <div>
              <p className="mb-2 text-xs font-semibold">Participatiegraad naar leeftijd · gewestniveau</p>
              <div className="grid grid-cols-2 gap-2">
                {([
                  { id: "age4", label: "4 jaar" },
                  { id: "age15to24", label: "15–24 jaar" },
                  { id: "age17", label: "17 jaar" },
                  { id: "age20to24", label: "20–24 jaar" },
                ] as const).map(({ id, label }) => {
                  const latest = getEducationLatest(educationContext.region.participationByAge[id]);
                  return (
                    <div key={id} className="rounded-sm border border-border bg-background p-2">
                      <p className="text-[0.625rem] text-muted-foreground">{label}</p>
                      <p className="mt-1 text-base font-bold tabular-nums">{latest ? `${formatValue({ decimals: 1 }, latest.value)}%` : "n.b."}</p>
                      <p className="text-[0.5625rem] text-muted-foreground">{latest?.year}</p>
                    </div>
                  );
                })}
              </div>
            </div>
            <div>
              <p className="mb-2 text-xs font-semibold">Participatiegraad naar onderwijsniveau · gewestniveau</p>
              <div className="grid grid-cols-2 gap-2">
                {([
                  { id: "prePrimaryToTertiary", label: "Preprimair tot tertiair" },
                  { id: "primaryLowerSecondary", label: "Primair en lager secundair" },
                  { id: "tertiary", label: "Tertiair" },
                ] as const).map(({ id, label }) => {
                  const latest = getEducationLatest(educationContext.region.participationByLevel[id]);
                  return (
                    <div key={id} className="rounded-sm border border-border bg-background p-2">
                      <p className="text-[0.625rem] text-muted-foreground">{label}</p>
                      <p className="mt-1 text-base font-bold tabular-nums">{latest ? `${formatValue({ decimals: 1 }, latest.value)}%` : "n.b."}</p>
                      <p className="text-[0.5625rem] text-muted-foreground">{latest?.year}</p>
                    </div>
                  );
                })}
              </div>
            </div>
            <p className="text-[0.625rem] leading-relaxed text-muted-foreground">
              {STATBEL_EDUCATION_METADATA.attainmentDenominator} {STATBEL_EDUCATION_METADATA.attainmentGeography}
            </p>
            <p className="text-[0.625rem] leading-relaxed text-muted-foreground">
              {STATBEL_EDUCATION_REGIONAL_METADATA.neet15to29.definition} Levenslang leren gebruikt de deelname in de afgelopen 12 maanden; door een methodologische breuk in 2024 wordt alleen 2024–2025 getoond.
            </p>
            <p className="text-[0.625rem] leading-relaxed text-muted-foreground">
              {EDUCATION_METADATA.residenceNote} {EDUCATION_METADATA.lfsNote} {EDUCATION_METADATA.uoeNote}
            </p>
            <p className="text-[0.625rem] leading-relaxed text-muted-foreground">
              {EDUCATION_METADATA.ageBandNote} {EDUCATION_METADATA.levelNote} {EDUCATION_METADATA.orientationNote} {EDUCATION_METADATA.participationNote}
            </p>
            <p className="text-[0.625rem] leading-relaxed text-muted-foreground">
              {EDUCATION_METADATA.flagLabels.b} · {EDUCATION_METADATA.flagLabels.d} {EDUCATION_METADATA.concentrationNote} {EDUCATION_METADATA.capacityNote}
            </p>
          </div>
        </details>
        <a href={STATBEL_EDUCATION_METADATA.attainmentSourcePage} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-primary underline underline-offset-2">
          Statbel · onderwijsniveau <ArrowUpRight className="size-3" aria-hidden />
        </a>
        <SourceTag source="statbel" status="actual" className="mt-2 block" />
        <a href={EDUCATION_METADATA.sourceUrl} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-primary underline underline-offset-2">
          Eurostat · onderwijs en opleiding <ArrowUpRight className="size-3" aria-hidden />
        </a>
        <SourceTag source="eurostat" status="actual" className="mt-2 block" />
      </section>

      {roadSafetyMunicipality && roadSafetyLatestPoint && (
        <section>
          <div className="mb-2 flex items-center justify-between gap-2">
            <SectionLabel>Verkeersveiligheid</SectionLabel>
            <span className="text-[0.625rem] tabular-nums text-subtle">Statbel · {roadSafetyLatestPoint.year}</span>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div className="rounded-sm border border-border bg-card p-3">
              <p className="text-xs text-muted-foreground">Ongevallen met letsels per 100 km weg</p>
              <p className="mt-1 text-xl font-extrabold tabular-nums">{formatValue({ decimals: 1 }, roadSafetyAccidentsLatest?.value)}</p>
              <p className="mt-0.5 text-[0.625rem] text-muted-foreground">{roadSafetyLatestPoint.accidents.toLocaleString("nl-BE")} ongevallen</p>
              <p className="mt-1 text-[0.625rem] text-muted-foreground">Gewest: {formatValue({ decimals: 1 }, roadSafetyRegionAccidents?.value)}</p>
              <div className="mt-2"><Sparkline series={roadSafetyAccidents} /></div>
            </div>
            <div className="rounded-sm border border-border bg-card p-3">
              <p className="text-xs text-muted-foreground">Doden en zwaargewonden per 100 km weg</p>
              <p className="mt-1 text-xl font-extrabold tabular-nums">{formatValue({ decimals: 1 }, roadSafetyCasualtiesLatest?.value)}</p>
              <p className="mt-0.5 text-[0.625rem] text-muted-foreground">{roadSafetyLatestPoint.seriousCasualties.toLocaleString("nl-BE")} slachtoffers</p>
              <p className="mt-1 text-[0.625rem] text-muted-foreground">Gewest: {formatValue({ decimals: 1 }, roadSafetyRegionCasualties?.value)}</p>
              <div className="mt-2"><Sparkline series={roadSafetyCasualties} /></div>
            </div>
          </div>
          <p className="mt-2 text-[0.625rem] leading-relaxed text-muted-foreground">
            {ROAD_SAFETY_METADATA.accidentDefinition} {ROAD_SAFETY_METADATA.seriousCasualtyDefinition}
          </p>
          <p className="mt-1 text-[0.625rem] leading-relaxed text-muted-foreground">
            {ROAD_SAFETY_METADATA.denominatorDefinition} {ROAD_SAFETY_METADATA.methodologyNote}
          </p>
          <a href={ROAD_SAFETY_METADATA.sourceUrl} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-primary underline underline-offset-2">
            Statbel · verkeersongevallen <ArrowUpRight className="size-3" aria-hidden />
          </a>
          <SourceTag source="statbel" status="actual" className="mt-2 block" />
        </section>
      )}

      {safetyFeelingLatest && safetyAvoidLatest && (
        <section>
          <div className="mb-2 flex items-center justify-between gap-2">
            <SectionLabel>Veiligheidsbeleving</SectionLabel>
            <span className="text-[0.625rem] text-subtle">Veiligheidsmonitor · 2024</span>
          </div>
          <p className="mb-2 text-[0.625rem] text-muted-foreground">
            {safetyMonitorContext.geographyLevel === "province" ? `Provincie ${safetyMonitorContext.geography.name}` : `Gewest ${safetyMonitorContext.geography.name}`}
          </p>
          <div className="grid grid-cols-2 gap-2">
            <div className="rounded-sm border border-border bg-card p-3">
              <p className="text-xs text-muted-foreground">Voelt zich vaak of altijd onveilig</p>
              <p className="mt-1 text-xl font-extrabold tabular-nums">{formatValue({ decimals: 1 }, safetyFeelingLatest.oftenOrAlways)}%</p>
              <p className="mt-0.5 text-[0.625rem] text-muted-foreground">n = {safetyFeelingLatest.sampleN.toLocaleString("nl-BE")}</p>
              <p className="mt-1 text-[0.5625rem] text-muted-foreground">Gewesttrend · 2018–2024</p>
              <div className="mt-2"><Sparkline series={safetyFeelingTrend} /></div>
            </div>
            <div className="rounded-sm border border-border bg-card p-3">
              <p className="text-xs text-muted-foreground">Mijdt vaak of altijd bepaalde plekken</p>
              <p className="mt-1 text-xl font-extrabold tabular-nums">{formatValue({ decimals: 1 }, safetyAvoidLatest.oftenOrAlways)}%</p>
              <p className="mt-0.5 text-[0.625rem] text-muted-foreground">n = {safetyAvoidLatest.sampleN.toLocaleString("nl-BE")}</p>
              <p className="mt-1 text-[0.5625rem] text-muted-foreground">Gewesttrend · 2018–2024</p>
              <div className="mt-2"><Sparkline series={safetyAvoidTrend} /></div>
            </div>
          </div>
          <p className="mt-2 text-[0.625rem] leading-relaxed text-muted-foreground">
            {SAFETY_MONITOR_METADATA.methodologyNote} {SAFETY_MONITOR_METADATA.geographyNote}
          </p>
          <a href={SAFETY_MONITOR_METADATA.sourceUrl} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-primary underline underline-offset-2">
            Federale Politie · Veiligheidsmonitor 2024 <ArrowUpRight className="size-3" aria-hidden />
          </a>
          <SourceTag source="federalPolice" status="actual" className="mt-2 block" />
        </section>
      )}

      {fiscalIncomeContext && (
        <section>
          <div className="mb-2 flex items-center justify-between gap-2">
            <SectionLabel>Fiscaal inkomen</SectionLabel>
            <span className="text-[0.625rem] tabular-nums text-subtle">Inkomstenjaar {FISCAL_INCOME_METADATA.incomeYear}</span>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div className="rounded-sm border border-border bg-card p-3">
              <p className="text-xs text-muted-foreground">Gemiddeld netto belastbaar inkomen per inwoner</p>
              <p className="mt-1 text-xl font-extrabold tabular-nums">€{formatValue({ decimals: 0 }, fiscalIncomeContext.municipality.averageNetTaxableIncomePerResident)}</p>
            </div>
            <div className="rounded-sm border border-border bg-card p-3">
              <p className="text-xs text-muted-foreground">Welvaartsindex · België = 100</p>
              <p className="mt-1 text-xl font-extrabold tabular-nums">{formatValue({ decimals: 1 }, fiscalIncomeContext.municipality.wealthIndex)}</p>
            </div>
          </div>
          <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
            Aanslagjaar {FISCAL_INCOME_METADATA.assessmentYear}; noemer: de officiële residentiële bevolking op {FISCAL_INCOME_METADATA.residentPopulationReferenceDate}.
          </p>
          <div className="mt-3">
            <SectionLabel className="mb-1.5">Vergelijking met hogere niveaus</SectionLabel>
            <div className="grid grid-cols-2 gap-2">
              {[
                ...(fiscalIncomeContext.province ? [{ label: fiscalIncomeContext.province.name, value: fiscalIncomeContext.province }] : []),
                { label: m.region, value: fiscalIncomeContext.region },
                ...(fiscalIncomeContext.community ? [{ label: fiscalIncomeContext.community.name, value: fiscalIncomeContext.community }] : []),
                { label: "België", value: fiscalIncomeContext.belgium },
              ].map(({ label, value }) => (
                <div key={label} className="rounded-sm border border-border bg-card p-2.5">
                  <p className="text-xs font-semibold">{label}</p>
                  <p className="mt-1 text-sm font-bold tabular-nums">€{formatValue({ decimals: 0 }, value.averageNetTaxableIncomePerResident)} per inwoner</p>
                  <p className="text-xs text-muted-foreground">Welvaartsindex: {formatValue({ decimals: 1 }, value.wealthIndex)}</p>
                </div>
              ))}
            </div>
          </div>
          <p className="mt-2 text-[0.6875rem] leading-relaxed text-muted-foreground">
            {FISCAL_INCOME_METADATA.definition} {FISCAL_INCOME_METADATA.wealthIndex} {FISCAL_INCOME_METADATA.limitation}
          </p>
          <a href={FISCAL_INCOME_METADATA.sourceUrl} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-primary underline underline-offset-2">
            Statbel-bron <ArrowUpRight className="size-3" aria-hidden />
          </a>
          <SourceTag source="statbel" status="actual" className="mt-2 block" />
        </section>
      )}

      {adiContext && (
        <section>
          <div className="mb-2 flex items-center justify-between gap-2">
            <SectionLabel>Inkomen en armoederisico (ADI)</SectionLabel>
            <span className="text-[0.625rem] tabular-nums text-subtle">2024</span>
          </div>
          {adiContext.noSeparateRecord ? (
            <p className="rounded-sm border border-border bg-muted/40 p-3 text-xs leading-relaxed text-muted-foreground">
              {ADI_METADATA.herstappeNote}
            </p>
          ) : adiContext.municipality?.qualityStatus === "suppressed" ? (
            <p className="rounded-sm border border-border bg-muted/40 p-3 text-xs leading-relaxed text-muted-foreground">
              Statbel publiceert voor deze gemeente geen ADI-inkomenswaarde omdat één van de kwaliteitscontroles boven 15% ligt. De ruwe waarde wordt daarom niet getoond.
            </p>
          ) : adiContext.municipality ? (
            <>
              <div className="grid grid-cols-2 gap-2">
                <div className="rounded-sm border border-border bg-card p-3">
                  <p className="text-xs text-muted-foreground">Mediaan equivalent administratief beschikbaar inkomen</p>
                  <p className="mt-1 text-xl font-extrabold tabular-nums">€{formatValue({ decimals: 0 }, adiContext.municipality.medianIncome ?? undefined)}</p>
                </div>
                <div className="rounded-sm border border-border bg-card p-3">
                  <p className="text-xs text-muted-foreground">Administratief armoederisico</p>
                  <p className="mt-1 text-xl font-extrabold tabular-nums">{formatValue({ decimals: 1 }, adiContext.municipality.administrativePovertyRisk ?? undefined)}%</p>
                </div>
              </div>
              {adiContext.municipality.qualityStatus === "warning" && (
                <p className="mt-2 rounded-sm border border-amber-500/30 bg-amber-500/5 p-2 text-xs leading-relaxed text-foreground">
                  <span className="font-semibold">Statbel-waarschuwing.</span> Ontbrekend/niet-bruikbaar inkomen: {formatValue({ decimals: 1 }, adiContext.municipality.notEligibleShare)}%; imputatie internationale tewerkstelling: {formatValue({ decimals: 1 }, adiContext.municipality.internationalEmploymentImputationShare)}%.
                </p>
              )}
              {adiContext.municipality.includesHerstappe && (
                <p className="mt-2 text-xs text-muted-foreground">{ADI_METADATA.herstappeNote}</p>
              )}
            </>
          ) : (
            <p className="text-xs text-muted-foreground">Geen afzonderlijk ADI-cijfer beschikbaar.</p>
          )}
          <div className="mt-3">
            <SectionLabel className="mb-1.5">ADI-benchmark op hogere niveaus</SectionLabel>
            <p className="mb-2 text-[0.6875rem] leading-relaxed text-muted-foreground">
              Dit zijn benchmarkwaarden, geen officiële SILC-armoedecijfers.
            </p>
            <div className="grid grid-cols-2 gap-2">
              {[
                ...(adiContext.benchmarks?.province ? [{ label: adiContext.benchmarks.province.name, value: adiContext.benchmarks.province }] : []),
                ...(adiContext.benchmarks?.region ? [{ label: m.region, value: adiContext.benchmarks.region }] : []),
                ...(adiContext.benchmarks?.community ? [{ label: adiContext.benchmarks.community.name, value: adiContext.benchmarks.community }] : []),
                ...(adiContext.benchmarks?.belgium ? [{ label: "België", value: adiContext.benchmarks.belgium }] : []),
              ].map(({ label, value }) => (
                <div key={label} className="rounded-sm border border-border bg-card p-2.5">
                  <p className="text-xs font-semibold">{label}</p>
                  <p className="mt-1 text-sm font-bold tabular-nums">€{formatValue({ decimals: 0 }, value.medianIncome)}</p>
                  <p className="text-xs text-muted-foreground">Armoederisico: {formatValue({ decimals: 1 }, value.administrativePovertyRisk)}%</p>
                </div>
              ))}
            </div>
          </div>
          <p className="mt-2 text-[0.6875rem] leading-relaxed text-muted-foreground">
            {ADI_METADATA.medianDefinition} {ADI_METADATA.povertyDefinition} Armoededrempel 2024: €{formatValue({ decimals: 0 }, ADI_METADATA.administrativePovertyThreshold2024)}. {ADI_METADATA.qualityDefinition} {ADI_METADATA.limitation} {ADI_METADATA.benchmarkNote} {ADI_METADATA.communityNote}
          </p>
          <a href={ADI_METADATA.sourceUrl} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-primary underline underline-offset-2">
            Statbel ADI-bron <ArrowUpRight className="size-3" aria-hidden />
          </a>
          <SourceTag source="statbel" status="actual" className="mt-2 block" />
        </section>
      )}

      {ageComposition && (
        <section>
          <div className="mb-2 flex items-center justify-between gap-2">
            <SectionLabel>Leeftijdsopbouw</SectionLabel>
            <span className="text-[0.625rem] tabular-nums text-subtle">{AGE_COMPOSITION_METADATA.referenceDate}</span>
          </div>
          <div className="grid grid-cols-2 gap-2">
            {[
              {
                label: "Jonger dan 18",
                count: ageComposition.under18,
                share: ageComposition.under18Share,
                explanation: "Inwoners van 0 tot en met 17 jaar, als aandeel van de totale bevolking.",
              },
              {
                label: "18–64 jaar",
                count: ageComposition.age18to64,
                share: ageComposition.age18to64Share,
                explanation: "Inwoners van 18 tot en met 64 jaar, als aandeel van de totale bevolking.",
              },
              {
                label: "65 jaar en ouder",
                count: ageComposition.age65plus,
                share: ageComposition.age65plusShare,
                explanation: "Inwoners van 65 jaar en ouder, als aandeel van de totale bevolking.",
              },
              {
                label: "80 jaar en ouder",
                count: ageComposition.age80plus,
                share: ageComposition.age80plusShare,
                explanation: "Inwoners van 80 jaar en ouder, als aandeel van de totale bevolking.",
              },
            ].map((item) => (
              <div key={item.label} className="rounded-sm border border-border bg-card p-3">
                <dt className="text-xs text-muted-foreground">{item.label}</dt>
                <dd className="mt-1 text-lg font-extrabold tabular-nums">
                  {formatValue({ decimals: 0 }, item.count)}
                  <span className="ml-1 text-[0.625rem] font-normal text-subtle">inwoners</span>
                </dd>
                <p className="mt-0.5 text-xs font-medium tabular-nums">{formatValue({ decimals: 1 }, item.share)}%</p>
                <p className="mt-1.5 text-[0.625rem] leading-relaxed text-muted-foreground">{item.explanation}</p>
              </div>
            ))}
            <div className="col-span-2 rounded-sm border border-border bg-card p-3">
              <dt className="text-xs text-muted-foreground">Grijze druk</dt>
              <dd className="mt-1 text-lg font-extrabold tabular-nums">
                {formatValue({ decimals: 1 }, ageComposition.greyPressure)}
                <span className="ml-1 text-[0.625rem] font-normal text-subtle">per 100 inwoners</span>
              </dd>
              <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">
                Aantal inwoners van 65 jaar en ouder per 100 inwoners van 20 tot en met 64 jaar. De noemer is dus 20–64 jaar, niet 18–64 jaar.
              </p>
            </div>
          </div>
          <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
            {AGE_COMPOSITION_METADATA.definition} Percentages gebruiken de totale gemeentelijke bevolking als noemer. De groep 80+ is een deelverzameling van 65+ en mag dus niet bij die groep worden opgeteld.
          </p>
          <p className="mt-1 text-xs text-muted-foreground">
            {AGE_COMPOSITION_METADATA.geography} · <a href={AGE_COMPOSITION_METADATA.sourceUrl} target="_blank" rel="noreferrer" className="font-medium text-primary underline underline-offset-2">Statbel-bron</a>
          </p>
          <SourceTag source="statbel" status="actual" className="mt-2 block" />
        </section>
      )}

      {regionalAgeComposition && belgiumAgeComposition && (
        <section>
          <SectionLabel className="mb-1.5">Regionale en nationale context</SectionLabel>
          <p className="mb-2 text-xs leading-relaxed text-muted-foreground">
            Geaggregeerde Statbel-cijfers op 1 januari 2026. Aantallen zijn opgeteld; percentages en grijze druk zijn opnieuw berekend met de juiste totale noemers.
          </p>
          <div className="grid grid-cols-2 gap-2">
            {[
              ...(provinceAgeComposition ? [{ label: m.province, value: provinceAgeComposition }] : []),
              { label: m.region, value: regionalAgeComposition },
              { label: "België", value: belgiumAgeComposition },
            ].map(({ label, value }) => (
              <div key={label} className="rounded-sm border border-border bg-card p-3">
                <p className="text-xs font-semibold">{label}</p>
                <p className="mt-1 text-sm font-bold tabular-nums">{formatValue({ decimals: 0 }, value.totalPopulation)} inwoners</p>
                <dl className="mt-2 space-y-1 text-xs">
                  <div className="flex justify-between gap-2"><dt className="text-muted-foreground">Jonger dan 18</dt><dd className="tabular-nums">{formatValue({ decimals: 1 }, value.under18Share)}%</dd></div>
                  <div className="flex justify-between gap-2"><dt className="text-muted-foreground">18–64 jaar</dt><dd className="tabular-nums">{formatValue({ decimals: 1 }, value.age18to64Share)}%</dd></div>
                  <div className="flex justify-between gap-2"><dt className="text-muted-foreground">65+</dt><dd className="tabular-nums">{formatValue({ decimals: 1 }, value.age65plusShare)}%</dd></div>
                  <div className="flex justify-between gap-2"><dt className="text-muted-foreground">80+</dt><dd className="tabular-nums">{formatValue({ decimals: 1 }, value.age80plusShare)}%</dd></div>
                  <div className="flex justify-between gap-2 border-t border-border pt-1"><dt className="text-muted-foreground">Grijze druk</dt><dd className="font-semibold tabular-nums">{formatValue({ decimals: 1 }, value.greyPressure)}</dd></div>
                </dl>
              </div>
            ))}
          </div>
          <p className="mt-2 text-[0.6875rem] leading-relaxed text-muted-foreground">
            {AGE_COMPOSITION_METADATA.aggregation} {AGE_COMPOSITION_METADATA.communityAvailability}
          </p>
          <SourceTag source="statbel" status="actual" className="mt-2 block" />
        </section>
      )}

      {householdComposition && regionalHouseholds && (
        <section>
          <div className="mb-2 flex items-center justify-between gap-2">
            <SectionLabel>Huishoudens</SectionLabel>
            <span className="text-[0.625rem] tabular-nums text-subtle">{HOUSEHOLD_METADATA.referenceDate}</span>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div className="rounded-sm border border-border bg-card p-3">
              <p className="text-xs text-muted-foreground">Private huishoudens</p>
              <p className="mt-1 text-xl font-extrabold tabular-nums">{formatValue({ decimals: 0 }, householdComposition.privateHouseholds)}</p>
            </div>
            <div className="rounded-sm border border-border bg-card p-3">
              <p className="text-xs text-muted-foreground">Collectieve huishoudens</p>
              <p className="mt-1 text-xl font-extrabold tabular-nums">{formatValue({ decimals: 0 }, householdComposition.collectiveHouseholds)}</p>
            </div>
          </div>
          <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
            Totaal: {formatValue({ decimals: 0 }, householdComposition.totalHouseholds)} huishoudens. De percentages hieronder zijn berekend op het aantal private huishoudens.
          </p>
          <div className="mt-3">
            <SectionLabel className="mb-1.5">Samenstelling private huishoudens</SectionLabel>
            <dl className="space-y-1.5 text-xs">
              {[
                ["Alleenwonenden", householdComposition.singlePerson, householdComposition.singlePersonShare],
                ["Gehuwde koppels zonder thuiswonende kinderen", householdComposition.marriedCouplesWithoutChildren, householdComposition.marriedCouplesWithoutChildrenShare],
                ["Gehuwde koppels met thuiswonende kinderen", householdComposition.marriedCouplesWithChildren, householdComposition.marriedCouplesWithChildrenShare],
                ["Niet-gehuwd samenwonende koppels zonder kinderen", householdComposition.unmarriedCouplesWithoutChildren, householdComposition.unmarriedCouplesWithoutChildrenShare],
                ["Niet-gehuwd samenwonende koppels met kinderen", householdComposition.unmarriedCouplesWithChildren, householdComposition.unmarriedCouplesWithChildrenShare],
                ["Eenoudergezinnen", householdComposition.singleParent, householdComposition.singleParentShare],
                ["Andere private huishoudens", householdComposition.otherPrivate, householdComposition.otherPrivateShare],
              ].map(([label, count, share]) => (
                <div key={String(label)} className="flex items-start justify-between gap-3 border-b border-border/60 pb-1">
                  <dt className="text-muted-foreground">{label}</dt>
                  <dd className="shrink-0 text-right tabular-nums font-medium">{formatValue({ decimals: 0 }, Number(count))} <span className="text-muted-foreground">({formatValue({ decimals: 1 }, Number(share))}%)</span></dd>
                </div>
              ))}
            </dl>
          </div>
          <div className="mt-3">
            <SectionLabel className="mb-1.5">Vergelijking met hogere niveaus</SectionLabel>
            <div className="grid grid-cols-2 gap-2">
              {[
                ...(provinceHouseholds ? [{ label: m.province, value: provinceHouseholds }] : []),
                { label: m.region, value: regionalHouseholds },
                { label: "België", value: belgiumHouseholds },
              ].map(({ label, value }) => (
                <div key={label} className="rounded-sm border border-border bg-card p-2.5">
                  <p className="text-xs font-semibold">{label}</p>
                  <p className="mt-1 text-sm font-bold tabular-nums">{formatValue({ decimals: 0 }, value.privateHouseholds)} private huishoudens</p>
                  <p className="text-xs text-muted-foreground">Alleenwonenden: {formatValue({ decimals: 1 }, value.singlePersonShare)}%</p>
                </div>
              ))}
            </div>
          </div>
          <p className="mt-2 text-[0.6875rem] leading-relaxed text-muted-foreground">
            {HOUSEHOLD_METADATA.definition} {HOUSEHOLD_METADATA.denominator} {HOUSEHOLD_METADATA.communityAvailability}
          </p>
          <a href={HOUSEHOLD_METADATA.sourceUrl} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-primary underline underline-offset-2">
            Statbel-bron <ArrowUpRight className="size-3" aria-hidden />
          </a>
          <SourceTag source="statbel" status="actual" className="mt-2 block" />
        </section>
      )}

      <HousingContext municipality={m} />
      <CadastralLandAreaContext municipality={m} />
      <VehicleFleetContext municipality={m} />

      <section>
        <SectionLabel className="mb-2">Spoorwegpunten</SectionLabel>
        <div className="rounded-md border border-border bg-card p-3">
          <div className="flex items-center gap-2 text-[0.8125rem]">
            <TrainFront className="size-4 text-primary" aria-hidden />
            <span>{railPointCount === 0 ? "Geen operationeel spoorwegpunt in de telling" : `${railPointCount} stations/stopplaatsen`}</span>
            <span className="ml-auto text-xs text-muted-foreground">Infrabel</span>
          </div>
          <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
            Telling van operationele punten binnen de gemeentegrens. De Infrabel-coördinaten zijn indicatief; bij grote stations kan de positie tot 3 km afwijken.
          </p>
        </div>
        <SourceTag source="infrabel" status="actual" className="mt-2 block" />
      </section>

      <section>
        <div className="mb-2 flex items-center justify-between gap-2">
          <SectionLabel>Openbaar vervoer</SectionLabel>
          <span className="text-xs tabular-nums text-muted-foreground">{formatValue({ decimals: 0 }, transitStopCounts.total)} haltes</span>
        </div>
        <div className="grid grid-cols-3 gap-2">
          {[
            { label: "De Lijn", count: transitStopCounts.delijn },
            { label: "MIVB/STIB", count: transitStopCounts.stibmivb },
            { label: "TEC", count: transitStopCounts.tec },
          ].map((item) => (
            <div key={item.label} className="rounded-md border border-border bg-card p-2">
              <p className="text-[0.6875rem] text-muted-foreground">{item.label}</p>
              <p className="mt-1 text-lg font-bold tabular-nums">{formatValue({ decimals: 0 }, item.count)}</p>
            </div>
          ))}
        </div>
        <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
          Aantal GTFS-stoplocaties binnen de gemeentegrens. Dit zijn halte- en stationslocaties, geen dienstregelingen of reistijden.
        </p>
        <TransitAttribution className="mt-2" />
      </section>

      {election2019 && election2024 && (
        <section>
          <SectionLabel className="mb-2">{ELECTION_LABEL} · 2019 en 2024</SectionLabel>
          <div className="flex flex-col gap-3">
            {[election2019, election2024].map((result) => (
              <div key={result.year} className="rounded-md border border-border bg-card p-3">
                <div className="mb-2 flex items-center justify-between gap-2">
                  <span className="text-sm font-bold">{result.year}</span>
                  <span className="text-xs tabular-nums text-muted-foreground">{formatValue({ decimals: 0 }, result.validVotes)} geldige stemmen</span>
                </div>
                <div className="flex h-2 overflow-hidden rounded-full" aria-hidden>
                  {result.shares.map((share) => (
                    <span key={share.listId} style={{ width: `${share.share}%`, background: getElectionListColor(share.listId) }} />
                  ))}
                </div>
                <ul className="mt-2.5 grid grid-cols-2 gap-x-3 gap-y-1 text-xs">
                  {result.shares.slice(0, 6).map((share) => (
                    <li key={share.listId} className="flex min-w-0 items-center gap-1.5">
                      <span className="size-2 shrink-0 rounded-full" style={{ background: getElectionListColor(share.listId) }} aria-hidden />
                      <span className="truncate text-muted-foreground">{share.label}</span>
                      <span className="ml-auto shrink-0 tabular-nums font-medium">{formatValue({ decimals: 1 }, share.share)}%</span>
                    </li>
                  ))}
                </ul>
                {result.blankShare !== null && (
                  <p className="mt-2 text-[0.6875rem] text-subtle">
                    Blanco/ongeldige stemmen: {formatValue({ decimals: 1 }, result.blankShare)}%
                  </p>
                )}
              </div>
            ))}
          </div>
          <SourceTag source="elections" status="actual" className="mt-2 block" />
        </section>
      )}
      {european2024 && regional2024 && (
        <section>
          <SectionLabel className="mb-2">Europese en regionale verkiezingen · 2024</SectionLabel>
          <div className="flex flex-col gap-3">
            {[
              { title: "Europees Parlement", result: european2024 },
              { title: regional2024.parliament ?? "Regionaal parlement", result: regional2024 },
              ...(germanCommunity2024 ? [{ title: germanCommunity2024.parliament ?? "Parlement van de Duitstalige Gemeenschap", result: germanCommunity2024 }] : []),
            ].map(({ title, result }) => (
              <div key={title} className="rounded-md border border-border bg-card p-3">
                <div className="mb-2 flex items-center justify-between gap-2">
                  <span className="text-sm font-bold">{title}</span>
                  <span className="text-xs tabular-nums text-muted-foreground">{formatValue({ decimals: 0 }, result.validVotes)} geldige stemmen</span>
                </div>
                <div className="flex h-2 overflow-hidden rounded-full" aria-hidden>
                  {result.shares.map((share) => (
                    <span key={share.listId} style={{ width: `${share.share}%`, background: getElectionListColor(share.listId) }} />
                  ))}
                </div>
                <ul className="mt-2.5 grid grid-cols-2 gap-x-3 gap-y-1 text-xs">
                  {result.shares.slice(0, 6).map((share) => (
                    <li key={share.listId} className="flex min-w-0 items-center gap-1.5">
                      <span className="size-2 shrink-0 rounded-full" style={{ background: getElectionListColor(share.listId) }} aria-hidden />
                      <span className="truncate text-muted-foreground">{share.label}</span>
                      <span className="ml-auto shrink-0 tabular-nums font-medium">{formatValue({ decimals: 1 }, share.share)}%</span>
                    </li>
                  ))}
                </ul>
                {result.blankShare !== null && (
                  <p className="mt-2 text-[0.6875rem] text-subtle">
                    Blanco/ongeldige stemmen: {formatValue({ decimals: 1 }, result.blankShare)}%
                  </p>
                )}
              </div>
            ))}
          </div>
          <SourceTag source="elections" status="actual" className="mt-2 block" />
        </section>
      )}
      <NationalityAcquisitionContext municipalities={[m]} />
      <NationalityPopulationContext municipalities={[m]} />
      <PopulationOriginContext municipalities={[m]} />
      <PopulationMovementContext municipalities={[m]} />
      <AsylumNationalContext />
      <Link
        to="/statistics"
        search={{ cmp: [m.id] }}
        className="inline-flex items-center justify-center gap-1.5 rounded-sm bg-primary px-3 py-2.5 text-sm font-bold text-primary-foreground transition-colors hover:bg-primary/90 focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
      >
        Vergelijken in Statistieken
        <ArrowUpRight className="size-4" aria-hidden />
      </Link>
    </div>
  );
}

export function DetailPanel({
  selectedId,
  fillLayer,
  onSelect,
  onClear,
}: {
  selectedId: string | undefined;
  fillLayer: LayerId | undefined;
  onSelect: (id: string) => void;
  onClear: () => void;
}) {
  const m = getMunicipality(selectedId);
  return m ? <Profile m={m} onSelect={onSelect} onClear={onClear} /> : <Overview fillLayer={fillLayer} onSelect={onSelect} />;
}
