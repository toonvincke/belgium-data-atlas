import { createFileRoute } from "@tanstack/react-router";
import { useEffect } from "react";
import { Plus, X } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, Line, LineChart, Tooltip, XAxis, YAxis } from "recharts";
import { z } from "zod";

import { AsylumNationalContext } from "@/components/common/AsylumNationalContext";
import { NationalityAcquisitionContext } from "@/components/common/NationalityAcquisitionContext";
import { NationalityPopulationContext } from "@/components/common/NationalityPopulationContext";
import { PopulationOriginContext } from "@/components/common/PopulationOriginContext";
import { PopulationMovementContext } from "@/components/common/PopulationMovementContext";
import { AXIS_TICK, ChartFrame, GRID_STROKE, SERIES_COLORS, TOOLTIP_STYLE } from "@/components/charts/ChartFrame";
import { Chip } from "@/components/common/Chip";
import { SourceTag } from "@/components/common/SourceTag";
import { Sparkline } from "@/components/common/Sparkline";
import { Panel, SectionLabel } from "@/components/common/Panel";
import { PageHeader } from "@/components/layout/PageHeader";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Input } from "@/components/ui/input";
import {
  clamp,
  formatValue,
  getIndicator,
  getTheme,
  getThemes,
  getThemeForMetric,
  getFirstPreferredTheme,
  THEME_PREFERENCES_STORAGE_KEY,
  getIndicatorYears,
  getIndicators,
  isRealIndicator,
  getMunicipalities,
  getMunicipality,
  getSeries,
  getValue,
  getFiscalIncomeContext,
  FISCAL_INCOME_METADATA,
  ADI_METADATA,
  LABOUR_MARKET_METADATA,
  LABOUR_MARKET_METRICS,
  getLabourMarketSeries,
  getBusinessSurvivalContext,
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
  getStatbelEducationMunicipality,
  getStatbelNeetSeries,
  getStatbelLifelongLearningSeries,
  STATBEL_EDUCATION_METADATA,
  getRoadSafetyContext,
  getRoadSafetySeries,
  getRoadSafetyLatest,
  ROAD_SAFETY_METADATA,
  getSafetyMonitorContext,
  getSafetyMonitorLatest,
  SAFETY_MONITOR_METADATA,
  type Municipality,
} from "@/data";
import { cn } from "@/lib/utils";

const MAX_COMPARE = 4;
const DEFAULT_COMPARE = ["21004", "11002", "62063"];

const searchSchema = z.object({
  ind: z.string().optional(),
  from: z.number().optional(),
  to: z.number().optional(),
  cmp: z.array(z.string()).optional(),
  theme: z.string().optional(),
  q: z.string().optional(),
});

export const Route = createFileRoute("/statistics")({
  validateSearch: searchSchema,
  head: () => ({
    meta: [
      { title: "Statistieken · Belgium Insight" },
      {
        name: "description",
        content: "Vergelijk Belgische gemeenten met officiële bevolkings-, arbeidsmarkt-, onderwijs-, verkeersveiligheids-, inkomens-, armoede- en ondernemingscijfers.",
      },
      { property: "og:title", content: "Statistieken · Belgium Insight" },
      {
        property: "og:description",
        content: "Vergelijk Belgische gemeenten met officiële bevolkings-, arbeidsmarkt-, onderwijs-, verkeersveiligheids-, inkomens-, armoede- en ondernemingscijfers.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: StatisticsPage,
});

function StatisticsPage() {
  const search = Route.useSearch();
  const navigate = Route.useNavigate();

  const indicators = getIndicators();
  const selectedTheme = getTheme(search.theme);
  const filterQuery = (search.q ?? "").trim().toLocaleLowerCase("nl-BE");
  const filteredIndicators = indicators.filter((item) =>
    (!selectedTheme || getThemeForMetric(item.id) === selectedTheme.id) &&
    (!filterQuery || `${item.label} ${item.description}`.toLocaleLowerCase("nl-BE").includes(filterQuery)),
  );
  const defaultIndicator = indicators[1] ?? indicators[0];
  const indicator = filteredIndicators.find((item) => item.id === search.ind)
    ?? filteredIndicators.find((item) => item.id === defaultIndicator?.id)
    ?? filteredIndicators[0];

  useEffect(() => {
    const applyPreferred = () => {
      const preferred = getFirstPreferredTheme(window.localStorage.getItem(THEME_PREFERENCES_STORAGE_KEY));
      const hasStatistics = preferred && getIndicators().some((item) => getThemeForMetric(item.id) === preferred);
      if (hasStatistics || !preferred) navigate({ to: ".", search: (prev) => ({ ...prev, theme: hasStatistics ? preferred : "all" }), replace: true, resetScroll: false });
    };
    if (!search.theme) applyPreferred();
    window.addEventListener("belgium-insight:preferences-updated", applyPreferred);
    return () => window.removeEventListener("belgium-insight:preferences-updated", applyPreferred);
  }, [search.theme, navigate]);

  const applyFilters = (themeId?: string, query = "") => {
    const theme = getTheme(themeId);
    const normalized = query.trim().toLocaleLowerCase("nl-BE");
    const matches = indicators.filter((item) =>
      (!theme || getThemeForMetric(item.id) === theme.id) &&
      (!normalized || `${item.label} ${item.description}`.toLocaleLowerCase("nl-BE").includes(normalized)),
    );
    const nextIndicator = matches.some((item) => item.id === search.ind) ? search.ind : matches[0]?.id;
    navigate({
      to: ".",
      search: (prev) => ({ ...prev, theme: theme?.id ?? "all", q: query || undefined, ind: nextIndicator, from: undefined, to: undefined }),
      replace: true,
      resetScroll: false,
    });
  };

  const filterBar = (
    <div className="flex flex-col gap-3">
      <div className="relative max-w-xl">
        <Input
          type="search"
          value={search.q ?? ""}
          onChange={(event) => applyFilters(selectedTheme?.id, event.target.value)}
          placeholder="Zoek een statistiek, bijvoorbeeld inkomen of migratie"
          aria-label="Zoek statistieken"
          className="h-9 bg-card text-sm"
        />
      </div>
      <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filter statistieken op thema">
        <Chip active={!selectedTheme} onClick={() => applyFilters(undefined, "")}>Alle thema's</Chip>
        {getThemes().filter((theme) => indicators.some((item) => getThemeForMetric(item.id) === theme.id)).map((theme) => (
          <Chip key={theme.id} active={selectedTheme?.id === theme.id} onClick={() => applyFilters(theme.id, "")}>
            {theme.label}
          </Chip>
        ))}
      </div>
      <p className="text-xs text-muted-foreground" aria-live="polite">
        {filteredIndicators.length} van {indicators.length} statistieken{selectedTheme ? ` · ${selectedTheme.label}` : ""}
      </p>
    </div>
  );

  if (!indicator) {
    return (
      <div className="flex w-full flex-col">
        <PageHeader eyebrow="02 — Statistieken" title="Vergelijken, helder en precies." description="Zoek en filter officiële Belgische statistieken per thema." />
        <div className="flex flex-col gap-5 p-4 md:p-6 lg:px-8">
          {filterBar}
          <Panel><p className="text-sm text-muted-foreground">Geen statistieken gevonden. Pas je zoekterm of themakeuze aan.</p></Panel>
        </div>
      </div>
    );
  }

  const availableYears = indicator ? getIndicatorYears(indicator.id) : [2024];
  const minYear = availableYears[0] ?? 2024;
  const maxYear = availableYears[availableYears.length - 1] ?? 2024;
  const from = clamp(search.from ?? minYear, minYear, maxYear);
  const to = clamp(search.to ?? maxYear, from, maxYear);
  const years = availableYears.filter((y) => y >= from && y <= to);

  const compared = (search.cmp ?? DEFAULT_COMPARE)
    .map((id) => getMunicipality(id))
    .filter((m): m is Municipality => Boolean(m))
    .filter((m, i, all) => all.findIndex((x) => x.id === m.id) === i)
    .slice(0, MAX_COMPARE);
  const comparedIds = compared.map((m) => m.id);
  const labourRegions = [...new Set(compared.map((m) => m.region))];
  const labourGeographies = [
    ...labourRegions.map((region) => ({ label: region, geography: region })),
    { label: "België", geography: "België" as const },
  ];
  const businessSurvivalGeographies = [...new Map(compared.map((municipality) => {
    const context = getBusinessSurvivalContext(municipality.province, municipality.region);
    const geography = context.province ?? context.region;
    return [geography.id, { geography, region: context.region }] as const;
  })).values()];
  const safetyMonitorGeographies = [...new Map(compared.map((municipality) => {
    const context = getSafetyMonitorContext(municipality.province, municipality.region);
    return [`${context.geographyLevel}:${context.geography.name}`, { context }] as const;
  })).values()];
  const wageRegions = [...new Set(compared.map((municipality) => municipality.region))];
  const povertyGeographies = [...new Map(compared.map((municipality) => {
    const context = getPovertyContext(municipality.province, municipality.region);
    const geography = context.province ?? context.region;
    return [geography.id, { geography, region: context.region, belgium: context.belgium }] as const;
  })).values()];
  const educationGeographies = [...new Map(compared.map((municipality) => {
    const context = getEducationContext(municipality.province, municipality.region);
    const geography = context.province ?? context.region;
    return [geography.id, { geography, region: context.region }] as const;
  })).values()];
  const educationRegions = [...new Map(compared.map((municipality) => {
    const context = getEducationContext(municipality.province, municipality.region);
    return [context.region.id, context.region] as const;
  })).values()];
  const statbelEducationRegions = labourRegions.map((region) => ({
    name: region,
    neet: getStatbelNeetSeries(region).at(-1),
    lifelongLearning: getStatbelLifelongLearningSeries(region).at(-1),
  }));
  const available = getMunicipalities()
    .filter((m) => !comparedIds.includes(m.id))
    .sort((a, b) => a.name.localeCompare(b.name, "nl"));

  const setCompared = (ids: string[]) =>
    navigate({ to: ".", search: (prev) => ({ ...prev, cmp: ids }), replace: true, resetScroll: false });

  const colorOf = (id: string) => SERIES_COLORS[comparedIds.indexOf(id)] ?? "var(--subtle)";
  const fmt = (v: number | undefined) => formatValue(indicator, v);
  const dataBadge = <SourceTag source={indicator.proposedSource} status="actual" />;

  const trend = years.map((year) => {
    const row: Record<string, number> = { year };
    for (const m of compared) {
      const v = getValue(m.id, indicator.id, year);
      if (v !== undefined) row[m.id] = v;
    }
    return row;
  });

  const ranking = getMunicipalities()
    .flatMap((m) => {
      const value = getValue(m.id, indicator.id, to);
      return value === undefined ? [] : [{ id: m.id, name: m.name, value }];
    })
    .sort((a, b) => b.value - a.value);

  return (
    <div className="flex w-full flex-col">
      <PageHeader
        eyebrow="02 — Statistieken"
        title="Vergelijken, helder en precies."
        description="Zet tot vier steden of gemeenten naast elkaar voor één indicator en periode. Lees de trend, het verschil en de onderliggende waarden in één werkomgeving."
        aside={<div className="flex flex-wrap items-center gap-2"><SourceTag source="statbel" status="actual" /><SourceTag source="rva" status="actual" /></div>}
      />
      <div className="flex flex-col gap-5 p-4 md:p-6 lg:px-8">

      {filterBar}

      <Panel bodyClassName="grid gap-4 md:grid-cols-[14rem_auto_minmax(0,1fr)]">
        <div>
          <SectionLabel className="mb-1.5">Indicator</SectionLabel>
          <Select
            value={indicator.id}
            onValueChange={(ind) => navigate({ to: ".", search: (prev) => ({ ...prev, ind }), replace: true, resetScroll: false })}
          >
            <SelectTrigger aria-label="Indicator" className="h-8 text-[0.8125rem]">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {filteredIndicators.map((i) => (
                <SelectItem key={i.id} value={i.id}>
                  {i.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div>
          <SectionLabel className="mb-1.5">Periode</SectionLabel>
          <div className="flex items-center gap-2">
            {(["from", "to"] as const).map((key) => (
              <Select
                key={key}
                value={String(key === "from" ? from : to)}
                onValueChange={(v) => {
                  const year = Number(v);
                  navigate({
                    to: ".",
                    search: (prev) =>
                      key === "from"
                        ? { ...prev, from: year, to: Math.max(year, to) }
                        : { ...prev, to: year, from: Math.min(year, from) },
                    replace: true,
                    resetScroll: false,
                  });
                }}
              >
                <SelectTrigger aria-label={key === "from" ? "Vanaf jaar" : "Tot en met jaar"} className="h-8 w-24 tabular-nums text-[0.8125rem]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {availableYears.map((y) => (
                    <SelectItem key={y} value={String(y)}>
                      {y}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            ))}
          </div>
        </div>

        <div className="min-w-0">
          <SectionLabel className="mb-1.5">{`Gemeenten · ${compared.length} van ${MAX_COMPARE}`}</SectionLabel>
          <div className="flex flex-wrap items-center gap-1.5">
            {compared.map((m) => (
              <span
                key={m.id}
                className="inline-flex h-8 items-center gap-1.5 rounded-full border border-border bg-background pl-2.5 pr-1 text-[0.8125rem]"
              >
                <span className="size-2 rounded-full" style={{ background: colorOf(m.id) }} aria-hidden />
                {m.name}
                <button
                  type="button"
                  aria-label={`${m.name} verwijderen`}
                  onClick={() => setCompared(comparedIds.filter((id) => id !== m.id))}
                  className="flex size-6 items-center justify-center rounded-full text-subtle transition-colors hover:bg-accent hover:text-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
                >
                  <X className="size-3.5" aria-hidden />
                </button>
              </span>
            ))}
            {compared.length < MAX_COMPARE && (
              <Select key={comparedIds.join(",")} onValueChange={(id) => setCompared([...comparedIds, id])}>
                <SelectTrigger aria-label="Gemeente toevoegen" className="h-8 w-auto gap-1.5 rounded-full border-dashed text-[0.8125rem] text-muted-foreground">
                  <Plus className="size-3.5" aria-hidden />
                  <SelectValue placeholder="Gemeente toevoegen" />
                </SelectTrigger>
                <SelectContent>
                  {available.map((m) => (
                    <SelectItem key={m.id} value={m.id}>
                      {m.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            )}
          </div>
        </div>
      </Panel>

      <p className="text-xs text-subtle">
        <span className="text-muted-foreground">{indicator.label}:</span> {indicator.description}{" "}
        <SourceTag source={indicator.proposedSource} status={isRealIndicator(indicator.id) ? "actual" : "proposed"} className="ml-1" />
      </p>
      {(indicator.id === "adiMedianIncome" || indicator.id === "adiPovertyRisk") && (
        <p className="text-xs leading-relaxed text-muted-foreground">
          {ADI_METADATA.qualityDefinition} {ADI_METADATA.herstappeNote} {ADI_METADATA.benchmarkNote} {ADI_METADATA.communityNote}
        </p>
      )}

      {compared.length === 0 ? (
        <Panel>
          <p className="py-10 text-center text-[0.8125rem] text-muted-foreground">
            Voeg hierboven een gemeente toe om te vergelijken.
          </p>
        </Panel>
      ) : (
        <>
          <div className="grid gap-3 sm:grid-cols-[repeat(auto-fit,minmax(13rem,1fr))]">
            {compared.map((m) => {
              const end = getValue(m.id, indicator.id, to);
              const start = getValue(m.id, indicator.id, from);
              const delta = end !== undefined && start !== undefined ? end - start : undefined;
              const pct = delta !== undefined && start ? (delta / start) * 100 : undefined;
              return (
                <div key={m.id} className="rounded-md border border-border bg-card p-4 shadow-depth" data-testid={`stat-card-${m.id}`}>
                  <div className="flex items-center gap-2">
                    <span className="size-2 shrink-0 rounded-full" style={{ background: colorOf(m.id) }} aria-hidden />
                    <p className="min-w-0 flex-1 truncate text-[0.8125rem] font-medium">{m.name}</p>
                    <span className="tabular-nums text-[0.625rem] uppercase tracking-wider text-subtle">{to}</span>
                  </div>
                  <p className="mt-2 text-3xl font-extrabold tabular-nums tracking-[-0.04em]">
                    {fmt(end)}
                    <span className="ml-1.5 text-xs font-normal text-subtle">{indicator.unit}</span>
                  </p>
                  <p className="mt-1 tabular-nums text-xs tabular-nums text-muted-foreground">
                    {from === to || delta === undefined
                      ? "Eén jaar geselecteerd"
                      : `${delta >= 0 ? "+" : "−"}${fmt(Math.abs(delta))} sinds ${from}${pct !== undefined ? ` (${pct >= 0 ? "+" : "−"}${formatValue({ decimals: 1 }, Math.abs(pct))} %)` : ""}`}
                  </p>
                  {indicator.id === "income" && getFiscalIncomeContext(m.id) && (
                    <p className="mt-2 border-t border-border pt-2 text-xs text-muted-foreground">
                      €{formatValue({ decimals: 0 }, getFiscalIncomeContext(m.id)!.municipality.averageNetTaxableIncomePerResident)} gemiddeld netto belastbaar inkomen per inwoner
                    </p>
                  )}
                </div>
              );
            })}
          </div>

          {indicator.id === "income" && (
            <Panel title="Inkomenscontext per gemeente" aside={<SourceTag source="statbel" status="actual" />}>
              <div className="grid gap-3 md:grid-cols-2">
                {compared.map((m) => {
                  const context = getFiscalIncomeContext(m.id);
                  if (!context) return null;
                  const levels = [
                    { label: m.name, value: context.municipality },
                    ...(context.province ? [{ label: context.province.name, value: context.province }] : []),
                    { label: m.region, value: context.region },
                    ...(context.community ? [{ label: context.community.name, value: context.community }] : []),
                    { label: "België", value: context.belgium },
                  ];
                  return (
                    <div key={m.id} className="rounded-sm border border-border bg-card p-3">
                      <p className="mb-2 text-xs font-semibold">{m.name}</p>
                      <dl className="space-y-1.5 text-xs">
                        {levels.map(({ label, value }) => (
                          <div key={label} className="flex items-start justify-between gap-2">
                            <dt className="text-muted-foreground">{label}</dt>
                            <dd className="shrink-0 text-right tabular-nums font-medium">
                              €{formatValue({ decimals: 0 }, value.averageNetTaxableIncomePerResident)}
                              <span className="block text-[0.625rem] font-normal text-muted-foreground">
                                Index {formatValue({ decimals: 1 }, value.wealthIndex)}
                              </span>
                            </dd>
                          </div>
                        ))}
                      </dl>
                    </div>
                  );
                })}
              </div>
              <p className="mt-3 text-xs leading-relaxed text-muted-foreground">
                Inkomstenjaar {FISCAL_INCOME_METADATA.incomeYear}; aanslagjaar {FISCAL_INCOME_METADATA.assessmentYear}; residentiële bevolking op {FISCAL_INCOME_METADATA.residentPopulationReferenceDate}. {FISCAL_INCOME_METADATA.limitation}
              </p>
            </Panel>
          )}

          <div className="grid gap-4 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
            <Panel title={indicator.id === "income" ? `${indicator.label} · 2024` : indicator.id === "medianAge" ? `${indicator.label} · 2026` : `${indicator.label} doorheen de tijd`} aside={dataBadge}>
              <ChartFrame className="h-72">
                <LineChart data={trend} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
                  <CartesianGrid stroke={GRID_STROKE} vertical={false} />
                  <XAxis dataKey="year" tick={AXIS_TICK} tickLine={false} axisLine={{ stroke: GRID_STROKE }} padding={{ left: 16, right: 16 }} />
                  <YAxis
                    tick={AXIS_TICK}
                    tickLine={false}
                    axisLine={false}
                    width={56}
                    domain={["auto", "auto"]}
                    tickFormatter={(v: number) => new Intl.NumberFormat("nl-BE", { notation: "compact" }).format(v)}
                  />
                  <Tooltip
                    {...TOOLTIP_STYLE}
                    cursor={{ stroke: "var(--input)" }}
                    formatter={(v, key) => [`${fmt(Number(v))} ${indicator.unit}`, getMunicipality(String(key))?.name ?? String(key)]}
                  />
                  {compared.map((m) => (
                    <Line
                      key={m.id}
                      dataKey={m.id}
                      type="monotone"
                      stroke={colorOf(m.id)}
                      strokeWidth={2}
                      dot={{ r: 3, strokeWidth: 0, fill: colorOf(m.id) }}
                      activeDot={{ r: 4.5, strokeWidth: 0 }}
                      isAnimationActive={false}
                    />
                  ))}
                </LineChart>
              </ChartFrame>
              <ul className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
                {compared.map((m) => (
                  <li key={m.id} className="flex items-center gap-1.5">
                    <span className="h-0.5 w-3 rounded-full" style={{ background: colorOf(m.id) }} aria-hidden />
                    {m.name}
                  </li>
                ))}
              </ul>
            </Panel>

            <Panel title={`Alle gemeenten · ${to}`} aside={dataBadge}>
              <ChartFrame className="h-[19.5rem]">
                <BarChart data={ranking} margin={{ top: 8, right: 4, bottom: 0, left: 0 }}>
                  <CartesianGrid stroke={GRID_STROKE} vertical={false} />
                  <XAxis dataKey="name" tick={false} tickLine={false} axisLine={{ stroke: GRID_STROKE }} height={8} />
                  <YAxis
                    tick={AXIS_TICK}
                    tickLine={false}
                    axisLine={false}
                    width={56}
                    tickFormatter={(v: number) => new Intl.NumberFormat("nl-BE", { notation: "compact" }).format(v)}
                  />
                  <Tooltip
                    {...TOOLTIP_STYLE}
                    cursor={{ fill: "var(--accent)", fillOpacity: 0.5 }}
                    formatter={(v) => [`${fmt(Number(v))} ${indicator.unit}`, indicator.shortLabel]}
                  />
                  <Bar dataKey="value" radius={[2, 2, 0, 0]} isAnimationActive={false}>
                    {ranking.map((r) => (
                      <Cell
                        key={r.id}
                        fill={comparedIds.includes(r.id) ? colorOf(r.id) : "var(--foreground)"}
                        fillOpacity={comparedIds.includes(r.id) ? 1 : 0.16}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ChartFrame>
              <p className="mt-2 text-xs text-subtle">Gesorteerd van hoog naar laag. De gekleurde balken zijn de gemeenten die je vergelijkt.</p>
            </Panel>
          </div>

          <Panel title="Waarden per jaar" aside={dataBadge} bodyClassName="p-0">
            <div role="region" aria-label="Waarden per jaar" tabIndex={0} className="overflow-x-auto">
            <table className="w-full min-w-[32rem] text-[0.8125rem]">
              <thead>
                <tr className="border-b border-border text-left">
                  <th className="label-caps px-3.5 py-2 font-normal">Gemeente</th>
                  {years.map((y) => (
                    <th key={y} className="label-caps px-3 py-2 text-right font-normal">
                      {y}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {compared.map((m) => {
                  const series = getSeries(m.id, indicator.id);
                  return (
                    <tr key={m.id} className="border-b border-border last:border-0 hover:bg-accent/30">
                      <td className="px-3.5 py-2">
                        <span className="flex items-center gap-2">
                          <span className="size-2 rounded-full" style={{ background: colorOf(m.id) }} aria-hidden />
                          {m.name}
                        </span>
                      </td>
                      {years.map((y) => (
                        <td key={y} className={cn("px-3 py-2 text-right tabular-nums tabular-nums", y === to ? "text-foreground" : "text-muted-foreground")}>
                          {fmt(series.find((p) => p.year === y)?.value)}
                        </td>
                      ))}
                    </tr>
                  );
                })}
              </tbody>
            </table>
            </div>
          </Panel>

          <Panel title="Arbeidsmarktcontext per gewest" aside={<SourceTag source="statbel" status="actual" />}>
            <p className="mb-3 text-xs leading-relaxed text-muted-foreground">
              Jaarlijkse EAK/LFS-schattingen voor 2021–2025. De geselecteerde gemeenten worden hieronder per gewest gegroepeerd: dit zijn gewestelijke referentiewaarden, geen gemeentelijke cijfers.
            </p>
            <div className="grid gap-3 md:grid-cols-2">
              {labourGeographies.map(({ label, geography }) => (
                <div key={label} className="rounded-sm border border-border bg-card p-3">
                  <p className="mb-2 text-xs font-semibold">{label}</p>
                  <dl className="space-y-2">
                    {LABOUR_MARKET_METRICS.map((metric) => {
                      const series = getLabourMarketSeries(metric.id, geography);
                      const latest = series.at(-1)?.value;
                      return (
                        <div key={metric.id} className="space-y-0.5">
                          <dt className="text-xs text-muted-foreground">{metric.label} · {metric.ageLabel}</dt>
                          <dd className="mt-0.5 flex items-center justify-between gap-2">
                            <span className="text-sm font-bold tabular-nums">{formatValue({ decimals: 1 }, latest)}%</span>
                            <Sparkline series={series} />
                          </dd>
                        </div>
                      );
                    })}
                  </dl>
                </div>
              ))}
            </div>
            <p className="mt-3 text-[0.6875rem] leading-relaxed text-muted-foreground">
              {LABOUR_MARKET_METADATA.geographyNote} {LABOUR_MARKET_METADATA.surveyNote} ILO-werkloosheid is niet vergelijkbaar met RVA-werkzoekendentellingen.
            </p>
          </Panel>

          <Panel title="Bedrijfsoverleving per provincie" aside={<SourceTag source="statbel" status="actual" />}>
            <p className="mb-3 text-xs leading-relaxed text-muted-foreground">
              Overlevingsgraad van btw-plichtige juridische eenheden. De geselecteerde gemeenten worden gegroepeerd naar provincie; Brussel wordt op gewestniveau getoond.
            </p>
            <div className="grid gap-3 md:grid-cols-2">
              {businessSurvivalGeographies.map(({ geography, region }) => (
                <div key={geography.id} className="rounded-sm border border-border bg-card p-3">
                  <p className="mb-2 text-xs font-semibold">{geography.name}</p>
                  <dl className="space-y-3">
                    {BUSINESS_SURVIVAL_HORIZONS.map((horizon) => {
                      const series = getBusinessSurvivalSeries(horizon.id, geography);
                      const latest = series.at(-1);
                      const regionSeries = getBusinessSurvivalSeries(horizon.id, region);
                      const regionLatest = regionSeries.at(-1);
                      return (
                        <div key={horizon.id} className="space-y-0.5">
                          <dt className="text-xs text-muted-foreground">{horizon.label} · cohort {latest?.year}</dt>
                          <dd className="mt-0.5 flex items-center justify-between gap-2">
                            <span className="text-sm font-bold tabular-nums">{formatValue({ decimals: 1 }, latest?.value)}%</span>
                            <Sparkline series={series} />
                          </dd>
                          {geography.level === "province" && regionLatest && (
                            <dd className="text-[0.6875rem] text-muted-foreground">
                              {region.name}: {formatValue({ decimals: 1 }, regionLatest.value)}%
                            </dd>
                          )}
                        </div>
                      );
                    })}
                  </dl>
                </div>
              ))}
            </div>
            <p className="mt-3 text-[0.6875rem] leading-relaxed text-muted-foreground">
              {BUSINESS_SURVIVAL_METADATA.geographyNote} {BUSINESS_SURVIVAL_METADATA.unitNote} {BUSINESS_SURVIVAL_METADATA.classificationNote}
            </p>
          </Panel>

          <Panel title="Gemiddeld bruto maandloon per gewest" aside={<SourceTag source="statbel" status="actual" />}>
            <p className="mb-3 text-xs leading-relaxed text-muted-foreground">
              Gemiddeld bruto maandloon van voltijdse werknemers; laatste beschikbare cohortjaar 2022.
            </p>
            <div className="grid gap-3 md:grid-cols-3">
              {wageRegions.map((region) => {
                const series = getRegionalWageSeries(region);
                const latest = getRegionalWageLatest(region);
                return (
                  <div key={region} className="rounded-sm border border-border bg-card p-3">
                    <p className="text-xs font-semibold">{region}</p>
                    <p className="mt-1 text-xl font-extrabold tabular-nums">€{formatValue({ decimals: 0 }, latest?.value)}</p>
                    <p className="text-[0.6875rem] text-muted-foreground">bruto per maand · {latest?.year}</p>
                    <div className="mt-2"><Sparkline series={series} /></div>
                  </div>
                );
              })}
            </div>
            <p className="mt-3 text-[0.6875rem] leading-relaxed text-muted-foreground">
              {REGIONAL_WAGE_METADATA.populationNote} {REGIONAL_WAGE_METADATA.nominalNote} {REGIONAL_WAGE_METADATA.geographyNote}
            </p>
          </Panel>

          <Panel title="Armoede en ongelijkheid" aside={<SourceTag source="statbel" status="actual" />}>
            <p className="mb-3 text-xs leading-relaxed text-muted-foreground">
              Rechtstreeks gepubliceerde EU-SILC-waarden voor de provincies en gewesten van de geselecteerde gemeenten. Gini en S80/S20 zijn alleen op gewestniveau beschikbaar.
            </p>
            <div className="grid gap-3 md:grid-cols-2">
              {povertyGeographies.map(({ geography, region, belgium }) => (
                <div key={geography.id} className="rounded-sm border border-border bg-card p-3">
                  <p className="mb-2 text-xs font-semibold">{geography.name}</p>
                  <div className="grid grid-cols-2 gap-2">
                    {POVERTY_INDICATORS.map((indicator) => {
                      const target = indicator.provinceAvailable && geography.level === "province" ? geography : region;
                      const series = getPovertySeries(indicator.id, target);
                      const latest = series.at(-1);
                      const regionLatest = getPovertyLatest(indicator.id, region);
                      const belgiumLatest = getPovertyLatest(indicator.id, belgium);
                      const suffix = indicator.unit === "%" ? "%" : indicator.unit === "×" ? "×" : " pt";
                      return (
                        <div key={indicator.id} className="rounded-sm border border-border bg-background p-2">
                          <p className="text-[0.625rem] leading-snug text-muted-foreground">{indicator.label}</p>
                          <p className="mt-1 text-base font-bold tabular-nums">{formatValue({ decimals: 1 }, latest?.value)}{suffix}</p>
                          {target.level === "province" && regionLatest && (
                            <p className="text-[0.5625rem] text-muted-foreground">{region.name}: {formatValue({ decimals: 1 }, regionLatest.value)}{suffix}</p>
                          )}
                          {belgiumLatest && (
                            <p className="text-[0.5625rem] text-muted-foreground">België: {formatValue({ decimals: 1 }, belgiumLatest.value)}{suffix}</p>
                          )}
                          <div className="mt-1"><Sparkline series={series} /></div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>
            <p className="mt-3 text-[0.6875rem] leading-relaxed text-muted-foreground">
              {POVERTY_METADATA.surveyNote} {POVERTY_METADATA.methodologyNote} {POVERTY_METADATA.aggregationNote} {POVERTY_METADATA.geographyNote}
            </p>
          </Panel>

          <Panel title="Opleidingsniveau per gemeente" aside={<SourceTag source="statbel" status="actual" />}>
            <p className="mb-3 text-xs leading-relaxed text-muted-foreground">
              Statbel-registerstatistiek over 25–64-jarigen, rechtstreeks beschikbaar per gemeente. Aandelen laag, gemiddeld en hoog zijn berekend op inwoners met een gekend onderwijsniveau.
            </p>
            <div className="grid gap-3 md:grid-cols-2">
              {compared.map((municipality) => {
                const record = getStatbelEducationMunicipality(municipality.id);
                const latest = record?.values.at(-1);
                const highSeries = (record?.values ?? []).map((point) => ({ year: point.year, value: point.highShare }));
                return (
                  <div key={municipality.id} className="rounded-sm border border-border bg-card p-3">
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-xs font-semibold">{municipality.name}</p>
                      <span className="text-[0.5625rem] text-subtle">{latest?.year}</span>
                    </div>
                    <div className="mt-2 grid grid-cols-3 gap-2">
                      {([
                        { key: "lowShare", label: "Laag" },
                        { key: "mediumShare", label: "Gemiddeld" },
                        { key: "highShare", label: "Hoog" },
                      ] as const).map(({ key, label }) => (
                        <div key={key}>
                          <p className="text-[0.5625rem] text-muted-foreground">{label}</p>
                          <p className="text-sm font-bold tabular-nums">
                            {latest ? `${formatValue({ decimals: 1 }, latest[key])}%` : "n.b."}
                          </p>
                        </div>
                      ))}
                    </div>
                    <div className="mt-2"><Sparkline series={highSeries} /></div>
                    <p className="mt-1 text-[0.5625rem] text-muted-foreground">
                      {record?.province ?? "Brussels Hoofdstedelijk Gewest"} · hoogopgeleid 2011–{latest?.year}
                    </p>
                  </div>
                );
              })}
            </div>
            <p className="mt-3 text-[0.6875rem] leading-relaxed text-muted-foreground">
              {STATBEL_EDUCATION_METADATA.attainmentGeography} {STATBEL_EDUCATION_METADATA.attainmentDenominator}
            </p>
          </Panel>

          <Panel title="Onderwijs" aside={<SourceTag source="eurostat" status="actual" />}>
            <p className="mb-3 text-xs leading-relaxed text-muted-foreground">
              Onderwijsniveau, schoolverlaten en levenslang leren zijn woonplaatsgerichte EU-LFS-schattingen. Inschrijvingen en studierichtingen volgen de locatie van de onderwijsinstelling.
            </p>
            <div className="grid gap-3 md:grid-cols-2">
              {educationGeographies.map(({ geography, region }) => {
                const early = getEducationSeriesWithRegionFallback(geography.earlyLeavers, region.earlyLeavers);
                const learning = getEducationSeriesWithRegionFallback(geography.lifelongLearning, region.lifelongLearning);
                const attainment = (["low", "medium", "high"] as const).map((id) => ({
                  id,
                  label: id === "low" ? "Laag" : id === "medium" ? "Gemiddeld" : "Hoog",
                  value: getEducationLatest(geography.attainment[id]),
                  regionValue: getEducationLatest(region.attainment[id]),
                }));
                const earlyLatest = getEducationLatest(early.series);
                const learningLatest = getEducationLatest(learning.series);
                const regionLearning = getEducationLatest(region.lifelongLearning);
                const enrolment = getEducationLatest(geography.enrolmentByLevel.prePrimaryToTertiary);
                const regionEnrolment = getEducationLatest(region.enrolmentByLevel.prePrimaryToTertiary);
                const general = getEducationLatest(geography.orientation.upperSecondaryGeneral);
                const vocational = getEducationLatest(geography.orientation.upperSecondaryVocational);
                const concentration = getEducationLatest(geography.tertiaryStudentConcentration);
                return (
                  <div key={geography.id} className="rounded-sm border border-border bg-card p-3">
                    <p className="mb-2 text-xs font-semibold">{geography.name}</p>
                    <div className="grid grid-cols-2 gap-2">
                      <div className="col-span-2 rounded-sm border border-border bg-background p-2">
                        <p className="text-[0.625rem] text-muted-foreground">Hoogst behaald onderwijsniveau · 25–64 jaar</p>
                        <div className="mt-1 grid grid-cols-3 gap-2">
                          {attainment.map(({ id, label, value }) => (
                            <div key={id}>
                              <p className="text-[0.5625rem] text-muted-foreground">{label}</p>
                              <p className="text-base font-bold tabular-nums">{value ? `${formatValue({ decimals: 1 }, value.value)}%` : "n.b."}</p>
                            </div>
                          ))}
                        </div>
                        {geography.level === "province" && (
                          <p className="mt-1 text-[0.5625rem] text-muted-foreground">
                            Gewest: {attainment.map(({ label, regionValue }) => `${label.toLowerCase()} ${regionValue ? formatValue({ decimals: 1 }, regionValue.value) + "%" : "n.b."}`).join(" · ")}
                          </p>
                        )}
                      </div>
                      <div className="rounded-sm border border-border bg-background p-2">
                        <p className="text-[0.625rem] text-muted-foreground">Vroegtijdig schoolverlaten · 18–24</p>
                        <p className="mt-1 text-base font-bold tabular-nums">{earlyLatest ? `${formatValue({ decimals: 1 }, earlyLatest.value)}%` : "n.b."}</p>
                        <p className="text-[0.5625rem] text-muted-foreground">{earlyLatest?.year} · {early.geography === "province" ? geography.name : region.name}</p>
                      </div>
                      <div className="rounded-sm border border-border bg-background p-2">
                        <p className="text-[0.625rem] text-muted-foreground">Levenslang leren · 25–64</p>
                        <p className="mt-1 text-base font-bold tabular-nums">{learningLatest ? `${formatValue({ decimals: 1 }, learningLatest.value)}%` : "n.b."}</p>
                        {geography.level === "province" && regionLearning && <p className="text-[0.5625rem] text-muted-foreground">Gewest: {formatValue({ decimals: 1 }, regionLearning.value)}%</p>}
                      </div>
                      <div className="rounded-sm border border-border bg-background p-2">
                        <p className="text-[0.625rem] text-muted-foreground">Inschrijvingen · preprimair–tertiair</p>
                        <p className="mt-1 text-base font-bold tabular-nums">{enrolment ? formatValue({ decimals: 0 }, enrolment.value) : "n.b."}</p>
                        <p className="text-[0.5625rem] text-muted-foreground">{enrolment?.year} · instelling in regio</p>
                        {geography.level === "province" && regionEnrolment && <p className="text-[0.5625rem] text-muted-foreground">Gewest: {formatValue({ decimals: 0 }, regionEnrolment.value)}</p>}
                      </div>
                      <div className="rounded-sm border border-border bg-background p-2">
                        <p className="text-[0.625rem] text-muted-foreground">{EDUCATION_ORIENTATION_LABELS.upperSecondaryGeneral}</p>
                        <p className="mt-1 text-base font-bold tabular-nums">{general ? `${formatValue({ decimals: 1 }, general.value)}%` : "n.b."}</p>
                        <p className="text-[0.5625rem] text-muted-foreground">{general?.year}</p>
                      </div>
                      <div className="rounded-sm border border-border bg-background p-2">
                        <p className="text-[0.625rem] text-muted-foreground">{EDUCATION_ORIENTATION_LABELS.upperSecondaryVocational}</p>
                        <p className="mt-1 text-base font-bold tabular-nums">{vocational ? `${formatValue({ decimals: 1 }, vocational.value)}%` : "n.b."}</p>
                        <p className="text-[0.5625rem] text-muted-foreground">{vocational?.year}</p>
                      </div>
                      <div className="col-span-2 rounded-sm border border-border bg-background p-2">
                        <p className="text-[0.625rem] text-muted-foreground">Concentratie tertiaire studenten (index)</p>
                        <p className="mt-1 text-base font-bold tabular-nums">{concentration ? formatValue({ decimals: 2 }, concentration.value) : "n.b."}</p>
                        <p className="text-[0.5625rem] text-muted-foreground">{concentration?.year} · verhouding studenten- en bevolkingsaandeel</p>
                      </div>
                    </div>
                    <details className="mt-2">
                      <summary className="cursor-pointer text-[0.6875rem] font-semibold text-primary">Inschrijvingen naar niveau en leeftijd</summary>
                      <div className="mt-2 grid grid-cols-2 gap-3">
                        <div>
                          <p className="mb-1 text-[0.625rem] font-semibold">Onderwijsniveau · {getEducationLatest(geography.enrolmentByLevel.primary)?.year}</p>
                          {EDUCATION_LEVELS.map(({ id, label }) => {
                            const latest = getEducationLatest(geography.enrolmentByLevel[id]);
                            return (
                              <div key={id} className="flex items-center justify-between gap-1 border-b border-border py-1">
                                <span className="text-[0.5625rem] text-muted-foreground">{label}</span>
                                <span className="text-[0.625rem] font-semibold tabular-nums">{latest ? formatValue({ decimals: 0 }, latest.value) : "n.b."}</span>
                              </div>
                            );
                          })}
                        </div>
                        <div>
                          <p className="mb-1 text-[0.625rem] font-semibold">Leeftijd · {getEducationLatest(geography.enrolmentByAge.age6to11)?.year}</p>
                          {EDUCATION_AGE_BANDS.map(({ id, label }) => {
                            const latest = getEducationLatest(geography.enrolmentByAge[id]);
                            return (
                              <div key={id} className="flex items-center justify-between gap-1 border-b border-border py-1">
                                <span className="text-[0.5625rem] text-muted-foreground">{label}</span>
                                <span className="text-[0.625rem] font-semibold tabular-nums">{latest ? formatValue({ decimals: 0 }, latest.value) : "n.b."}</span>
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    </details>
                  </div>
                );
              })}
            </div>
            <div className="mt-3 rounded-sm border border-border bg-card p-3">
              <p className="mb-2 text-xs font-semibold">Onderwijsparticipatie · gewestniveau</p>
              <div className="grid gap-3 md:grid-cols-3">
                {educationRegions.map((region) => (
                  <div key={region.id}>
                    <p className="mb-1 text-xs font-semibold">{region.name}</p>
                    <div className="grid grid-cols-2 gap-2">
                      {([
                        { id: "age4", label: "4 jaar" },
                        { id: "age15to24", label: "15–24 jaar" },
                        { id: "age17", label: "17 jaar" },
                        { id: "age20to24", label: "20–24 jaar" },
                      ] as const).map(({ id, label }) => {
                        const latest = getEducationLatest(region.participationByAge[id]);
                        return <div key={id}><p className="text-[0.5625rem] text-muted-foreground">{label}</p><p className="text-xs font-semibold tabular-nums">{latest ? `${formatValue({ decimals: 1 }, latest.value)}%` : "n.b."}</p></div>;
                      })}
                    </div>
                    <p className="mb-1 mt-3 text-[0.625rem] font-semibold">Participatiegraad naar onderwijsniveau</p>
                    <div className="grid grid-cols-3 gap-2">
                      {([
                        { id: "prePrimaryToTertiary", label: "Preprimair–tertiair" },
                        { id: "primaryLowerSecondary", label: "Primair + lager secundair" },
                        { id: "tertiary", label: "Tertiair" },
                      ] as const).map(({ id, label }) => {
                        const latest = getEducationLatest(region.participationByLevel[id]);
                        return <div key={id}><p className="text-[0.5625rem] text-muted-foreground">{label}</p><p className="text-xs font-semibold tabular-nums">{latest ? `${formatValue({ decimals: 1 }, latest.value)}%` : "n.b."}</p></div>;
                      })}
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div className="mt-3 rounded-sm border border-border bg-card p-3">
              <p className="mb-2 text-xs font-semibold">Statbel · NEET en levenslang leren</p>
              <div className="grid gap-3 md:grid-cols-3">
                {statbelEducationRegions.map((region) => (
                  <div key={region.name}>
                    <p className="mb-1 text-xs font-semibold">{region.name}</p>
                    <div className="grid grid-cols-2 gap-2">
                      <div>
                        <p className="text-[0.5625rem] text-muted-foreground">NEET · 15–29 jaar</p>
                        <p className="text-xs font-semibold tabular-nums">{region.neet ? `${formatValue({ decimals: 1 }, region.neet.value)}%` : "n.b."}</p>
                        <p className="text-[0.5625rem] text-muted-foreground">{region.neet?.year}</p>
                      </div>
                      <div>
                        <p className="text-[0.5625rem] text-muted-foreground">Levenslang leren · 12 maanden</p>
                        <p className="text-xs font-semibold tabular-nums">{region.lifelongLearning ? `${formatValue({ decimals: 1 }, region.lifelongLearning.value)}%` : "n.b."}</p>
                        <p className="text-[0.5625rem] text-muted-foreground">{region.lifelongLearning?.year}</p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
              <p className="mt-2 text-[0.5625rem] leading-relaxed text-muted-foreground">
                NEET-reeks vanaf 2021; levenslang leren toont alleen 2024–2025 wegens een methodologische breuk in 2024.
              </p>
            </div>
            <p className="mt-3 text-[0.6875rem] leading-relaxed text-muted-foreground">
              {EDUCATION_METADATA.residenceNote} {EDUCATION_METADATA.lfsNote} {EDUCATION_METADATA.uoeNote} {EDUCATION_METADATA.ageBandNote} {EDUCATION_METADATA.levelNote} {EDUCATION_METADATA.concentrationNote} {EDUCATION_METADATA.capacityNote}
            </p>
          </Panel>
        </>
      )}

        <Panel title="Verkeersveiligheid per gemeente" aside={<SourceTag source="statbel" status="actual" />}>
          <p className="mb-3 text-xs leading-relaxed text-muted-foreground">
            Statbel-cijfers voor verkeersongevallen met lichamelijke letsels en doden/zwaargewonden, genormaliseerd per 100 km weg.
          </p>
          <div className="grid gap-3 md:grid-cols-2">
            {compared.map((municipality) => {
              const context = getRoadSafetyContext(municipality.id, municipality.province, municipality.region);
              const latest = context.municipality?.values.at(-1);
              const accidents = getRoadSafetySeries(context.municipality, "accidentsPer100Km");
              const casualties = getRoadSafetySeries(context.municipality, "seriousCasualtiesPer100Km");
              const regionAccidents = getRoadSafetyLatest(context.region, "accidentsPer100Km");
              const regionCasualties = getRoadSafetyLatest(context.region, "seriousCasualtiesPer100Km");
              return (
                <div key={municipality.id} className="rounded-sm border border-border bg-card p-3">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-xs font-semibold">{municipality.name}</p>
                    <span className="text-[0.5625rem] text-subtle">{latest?.year}</span>
                  </div>
                  <div className="mt-2 grid grid-cols-2 gap-3">
                    <div>
                      <p className="text-[0.5625rem] text-muted-foreground">Ongevallen / 100 km</p>
                      <p className="text-sm font-bold tabular-nums">{formatValue({ decimals: 1 }, latest?.accidentsPer100Km)}</p>
                      <p className="text-[0.5625rem] text-muted-foreground">{latest?.accidents.toLocaleString("nl-BE")} ongevallen</p>
                      <p className="text-[0.5625rem] text-muted-foreground">Gewest: {formatValue({ decimals: 1 }, regionAccidents?.value)}</p>
                      <div className="mt-1"><Sparkline series={accidents} /></div>
                    </div>
                    <div>
                      <p className="text-[0.5625rem] text-muted-foreground">Doden + zwaargewonden / 100 km</p>
                      <p className="text-sm font-bold tabular-nums">{formatValue({ decimals: 1 }, latest?.seriousCasualtiesPer100Km)}</p>
                      <p className="text-[0.5625rem] text-muted-foreground">{latest?.seriousCasualties.toLocaleString("nl-BE")} slachtoffers</p>
                      <p className="text-[0.5625rem] text-muted-foreground">Gewest: {formatValue({ decimals: 1 }, regionCasualties?.value)}</p>
                      <div className="mt-1"><Sparkline series={casualties} /></div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
          <p className="mt-3 text-[0.6875rem] leading-relaxed text-muted-foreground">
            {ROAD_SAFETY_METADATA.accidentDefinition} {ROAD_SAFETY_METADATA.seriousCasualtyDefinition}
          </p>
          <p className="mt-1 text-[0.6875rem] leading-relaxed text-muted-foreground">
            {ROAD_SAFETY_METADATA.denominatorDefinition} {ROAD_SAFETY_METADATA.methodologyNote}
          </p>
        </Panel>

        <Panel title="Veiligheidsbeleving per provincie en gewest" aside={<SourceTag source="federalPolice" status="actual" />}>
          <p className="mb-3 text-xs leading-relaxed text-muted-foreground">
            Gewogen resultaten uit de Veiligheidsmonitor 2024. De provincie- of gewestwaarde is context voor de geselecteerde gemeenten, geen gemeentelijke meting.
          </p>
          <div className="grid gap-3 md:grid-cols-2">
            {safetyMonitorGeographies.map(({ context }) => {
              const feeling = getSafetyMonitorLatest(context, "feelingUnsafe");
              const avoiding = getSafetyMonitorLatest(context, "avoidPlaces");
              return (
                <div key={`${context.geographyLevel}:${context.geography.name}`} className="rounded-sm border border-border bg-card p-3">
                  <p className="mb-2 text-xs font-semibold">
                    {context.geographyLevel === "province" ? "Provincie" : "Gewest"} {context.geography.name}
                  </p>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <p className="text-[0.5625rem] text-muted-foreground">Voelt zich vaak/altijd onveilig</p>
                      <p className="text-sm font-bold tabular-nums">{formatValue({ decimals: 1 }, feeling?.oftenOrAlways)}%</p>
                      <p className="text-[0.5625rem] text-muted-foreground">n = {feeling?.sampleN.toLocaleString("nl-BE")}</p>
                    </div>
                    <div>
                      <p className="text-[0.5625rem] text-muted-foreground">Mijdt vaak/altijd bepaalde plekken</p>
                      <p className="text-sm font-bold tabular-nums">{formatValue({ decimals: 1 }, avoiding?.oftenOrAlways)}%</p>
                      <p className="text-[0.5625rem] text-muted-foreground">n = {avoiding?.sampleN.toLocaleString("nl-BE")}</p>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
          <p className="mt-3 text-[0.6875rem] leading-relaxed text-muted-foreground">
            {SAFETY_MONITOR_METADATA.methodologyNote} {SAFETY_MONITOR_METADATA.geographyNote}
          </p>
        </Panel>

        {indicator.id === "nationalityAcquisitions" && <NationalityAcquisitionContext municipalities={compared} />}
        {(indicator.id === "nonBelgianResidents" || indicator.id === "nonBelgianShare") && <NationalityPopulationContext municipalities={compared} />}
        {(["belgianBackgroundResidents", "belgianBackgroundShare", "belgianForeignBackgroundResidents", "belgianForeignBackgroundShare", "bornAbroadResidents", "bornAbroadShare"] as const).includes(indicator.id as "belgianBackgroundResidents" | "belgianBackgroundShare" | "belgianForeignBackgroundResidents" | "belgianForeignBackgroundShare" | "bornAbroadResidents" | "bornAbroadShare") && <PopulationOriginContext municipalities={compared} />}
        {(["internalMigrationIn", "internalMigrationOut", "internalMigrationBalance", "internationalImmigration", "internationalEmigration", "internationalMigrationBalance"] as const).includes(indicator.id as "internalMigrationIn" | "internalMigrationOut" | "internalMigrationBalance" | "internationalImmigration" | "internationalEmigration" | "internationalMigrationBalance") && <PopulationMovementContext municipalities={compared} />}

        <AsylumNationalContext />

        <div className="flex flex-wrap items-center gap-1.5 pb-2">
          <span className="label-caps mr-1">Snelle keuzes</span>
          <Chip onClick={() => setCompared(["21004", "11002", "44021", "62063"])}>Grootste steden</Chip>
          <Chip onClick={() => setCompared(["63023", "82039", "91034"])}>Kleine gemeenten</Chip>
          <Chip onClick={() => setCompared(["31005", "35013", "34022"])}>West-Vlaanderen</Chip>
        </div>
      </div>
    </div>
  );
}
