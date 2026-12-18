import { clamp, hash01, round } from "./demo";
import { getMunicipalities, getMunicipality } from "./municipalities";
import type { Indicator, IndicatorId, Metric, MetricId, Municipality, SeriesPoint } from "./types";

export const YEARS = [2019, 2020, 2021, 2022, 2023, 2024] as const;
export const FIRST_YEAR = 2019;
export const LATEST_YEAR = 2024;

const INDICATORS: Indicator[] = [
  {
    id: "population",
    label: "Population",
    shortLabel: "Population",
    unit: "inhabitants",
    decimals: 0,
    description: "Residents registered in the municipality on 1 January.",
    proposedSource: "statbel",
  },
  {
    id: "unemployment",
    label: "Unemployment rate",
    shortLabel: "Unemployment",
    unit: "%",
    decimals: 1,
    description: "Share of the labour force without work.",
    proposedSource: "statbel",
  },
  {
    id: "income",
    label: "Median income index",
    shortLabel: "Income index",
    unit: "index",
    decimals: 1,
    description: "Median net taxable income per declaration, indexed so the sample average is about 100.",
    proposedSource: "statbel",
  },
  {
    id: "medianAge",
    label: "Median age",
    shortLabel: "Median age",
    unit: "years",
    decimals: 1,
    description: "Age that splits the resident population in two equal halves.",
    proposedSource: "statbel",
  },
];

const DERIVED_METRICS: Metric[] = [
  {
    id: "density",
    label: "Population density",
    shortLabel: "Density",
    unit: "inh./km²",
    decimals: 0,
    description: "Residents per square kilometre.",
    proposedSource: "statbel",
  },
  {
    id: "railAccess",
    label: "Rail accessibility score",
    shortLabel: "Rail access",
    unit: "/ 100",
    decimals: 0,
    description: "Prototype score for how well a municipality is served by rail.",
    proposedSource: "infrabel",
  },
  {
    id: "listAShare",
    label: "Vote share, List A",
    shortLabel: "List A share",
    unit: "%",
    decimals: 1,
    description: "Share of valid votes for the fictional List A.",
    proposedSource: "elections",
  },
];

const POPULATION_BASE: Record<Municipality["sizeClass"], number> = {
  1: 16000,
  2: 38000,
  3: 85000,
  4: 190000,
  5: 410000,
};

/** Two hidden demo factors so indicators relate to each other in a plausible way. */
export function latent(m: Municipality): { urban: number; wealth: number } {
  const urban = clamp(((m.sizeClass - 1) / 4) * 0.7 + 0.3 * hash01(`${m.id}:u`), 0, 1);
  const wealth = hash01(`${m.id}:w`);
  return { urban, wealth };
}

function latestValue(m: Municipality, id: IndicatorId): number {
  const { urban, wealth } = latent(m);
  const n = hash01(`${m.id}:${id}`);
  switch (id) {
    case "population":
      return Math.round((POPULATION_BASE[m.sizeClass] * (0.8 + 0.4 * n)) / 100) * 100;
    case "unemployment":
      return round(3 + 5.5 * urban + 4.5 * (1 - wealth) + 1.6 * (n - 0.5), 1);
    case "income":
      return round(82 + 34 * wealth - 5 * urban + 5 * (n - 0.5), 1);
    case "medianAge":
      return round(45.5 - 6.5 * urban + 2.4 * (n - 0.5), 1);
  }
}

function buildSeries(m: Municipality, id: IndicatorId): SeriesPoint[] {
  const latest = latestValue(m, id);
  const t = hash01(`${m.id}:${id}:trend`);
  return YEARS.map((year) => {
    const back = LATEST_YEAR - year;
    const wobble = back === 0 ? 0 : hash01(`${m.id}:${id}:${year}`) - 0.5;
    switch (id) {
      case "population":
        return { year, value: Math.round((latest * (1 - (0.002 + 0.007 * t) * back)) / 10) * 10 };
      case "unemployment":
        return { year, value: round(Math.max(1.5, latest + (t - 0.4) * 0.5 * back + 0.5 * wobble), 1) };
      case "income":
        return { year, value: round(latest - (0.4 + 0.8 * t) * back + 0.8 * wobble, 1) };
      case "medianAge":
        return { year, value: round(latest - 0.12 * (0.5 + t) * back + 0.1 * wobble, 1) };
    }
  });
}

const SERIES = new Map<string, SeriesPoint[]>();
for (const m of getMunicipalities()) {
  for (const ind of INDICATORS) SERIES.set(`${m.id}:${ind.id}`, buildSeries(m, ind.id));
}

export function getIndicators(): Indicator[] {
  return INDICATORS;
}

export function getIndicator(id: string | undefined): Indicator | undefined {
  return INDICATORS.find((i) => i.id === id);
}

export function getMetricInfo(id: MetricId): Metric {
  const found = [...INDICATORS, ...DERIVED_METRICS].find((m) => m.id === id);
  if (!found) throw new Error(`Unknown metric: ${id}`);
  return found;
}

export function getSeries(municipalityId: string, indicator: IndicatorId): SeriesPoint[] {
  return SERIES.get(`${municipalityId}:${indicator}`) ?? [];
}

export function getValue(
  municipalityId: string,
  indicator: IndicatorId,
  year: number = LATEST_YEAR,
): number | undefined {
  return getSeries(municipalityId, indicator).find((p) => p.year === year)?.value;
}

/** Latest demo value for any metric, including the derived ones. */
export function getDerivedValue(municipalityId: string, metric: "density" | "railAccess"): number {
  const m = getMunicipality(municipalityId);
  if (!m) return 0;
  const { urban } = latent(m);
  const n = hash01(`${m.id}:${metric}`);
  if (metric === "density") return Math.round(180 + 2900 * urban ** 1.6 + 250 * n);
  const score = Math.round(clamp(22 + 62 * urban + 14 * (n - 0.5), 0, 100));
  return m.id === "bastogne" ? Math.min(score, 18) : score;
}

export function formatValue(metric: Pick<Metric, "decimals">, value: number | undefined): string {
  if (value === undefined) return "–";
  return new Intl.NumberFormat("en-GB", {
    minimumFractionDigits: metric.decimals,
    maximumFractionDigits: metric.decimals,
  }).format(value);
}
