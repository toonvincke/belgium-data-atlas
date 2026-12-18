import { clamp, hash01, round } from "./demo";
import { getMunicipalities, getMunicipality } from "./municipalities";
import fiscalIncome from "./generated/statbel-fiscal-income-2024.json";
import populationData from "./generated/statbel-population-1992-2026.json";
import type { Indicator, IndicatorId, Metric, MetricId, Municipality, SeriesPoint } from "./types";

export const YEARS = [2019, 2020, 2021, 2022, 2023, 2024] as const;
export const POPULATION_YEARS = Array.from({ length: 35 }, (_, index) => 1992 + index);
export const FIRST_YEAR = 2019;
export const LATEST_YEAR = 2024;

type FiscalIncomeRecord = (typeof fiscalIncome.municipalities)[number];
type PopulationRecord = (typeof populationData.municipalities)[number];
const INCOME_BY_MUNICIPALITY = new Map(fiscalIncome.municipalities.map((row) => [row.id, row] as const));
const POPULATION_BY_MUNICIPALITY = new Map(populationData.municipalities.map((row) => [row.id, row] as const));

const INDICATORS: Indicator[] = [
  {
    id: "population",
    label: "Bevolking",
    shortLabel: "Bevolking",
    unit: "inwoners",
    decimals: 0,
    description: "Inwoners ingeschreven in de gemeente op 1 januari.",
    proposedSource: "statbel",
  },
  {
    id: "unemployment",
    label: "Werkloosheidsgraad",
    shortLabel: "Werkloosheid",
    unit: "%",
    decimals: 1,
    description: "Aandeel van de beroepsbevolking zonder werk.",
    proposedSource: "statbel",
  },
  {
    id: "income",
    label: "Welvaartsindex",
    shortLabel: "Welvaartsindex",
    unit: "index",
    decimals: 1,
    description: "Gemiddeld fiscaal inkomen per inwoner vergeleken met het Belgische gemiddelde (België = 100). Statbel, inkomstenjaar 2024.",
    proposedSource: "statbel",
  },
  {
    id: "medianAge",
    label: "Mediane leeftijd",
    shortLabel: "Mediane leeftijd",
    unit: "jaar",
    decimals: 1,
    description: "Leeftijd die de bevolking in twee gelijke helften verdeelt.",
    proposedSource: "statbel",
  },
];

const DERIVED_METRICS: Metric[] = [
  {
    id: "density",
    label: "Bevolkingsdichtheid",
    shortLabel: "Dichtheid",
    unit: "inw./km²",
    decimals: 0,
    description: "Inwoners per vierkante kilometer.",
    proposedSource: "statbel",
  },
  {
    id: "railAccess",
    label: "Score spoorbereikbaarheid",
    shortLabel: "Spoorbereikbaarheid",
    unit: "/ 100",
    decimals: 0,
    description: "Voorlopige score voor hoe goed een gemeente per spoor bereikbaar is.",
    proposedSource: "infrabel",
  },
  {
    id: "listAShare",
    label: "Stemaandeel Lijst A",
    shortLabel: "Aandeel Lijst A",
    unit: "%",
    decimals: 1,
    description: "Aandeel geldige stemmen voor de fictieve Lijst A.",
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

function latestValue(m: Municipality, id: Exclude<IndicatorId, "income" | "population">): number {
  const { urban, wealth } = latent(m);
  const n = hash01(`${m.id}:${id}`);
  switch (id) {
    case "unemployment":
      return round(3 + 5.5 * urban + 4.5 * (1 - wealth) + 1.6 * (n - 0.5), 1);
    case "medianAge":
      return round(45.5 - 6.5 * urban + 2.4 * (n - 0.5), 1);
  }
}

function buildSeries(m: Municipality, id: IndicatorId): SeriesPoint[] {
  if (id === "population") {
    const record = POPULATION_BY_MUNICIPALITY.get(m.id);
    return record
      ? POPULATION_YEARS.flatMap((year, index) => {
          const value = record.populationByYear[index];
          return value === undefined ? [] : [{ year, value }];
        })
      : [];
  }
  if (id === "income") {
    const record = INCOME_BY_MUNICIPALITY.get(m.id);
    return record ? [{ year: 2024, value: record.wealthIndex }] : [];
  }
  const latest = latestValue(m, id);
  const t = hash01(`${m.id}:${id}:trend`);
  return YEARS.map((year) => {
    const back = LATEST_YEAR - year;
    const wobble = back === 0 ? 0 : hash01(`${m.id}:${id}:${year}`) - 0.5;
    switch (id) {
      case "unemployment":
        return { year, value: round(Math.max(1.5, latest + (t - 0.4) * 0.5 * back + 0.5 * wobble), 1) };
      case "medianAge":
        return { year, value: round(latest - 0.12 * (0.5 + t) * back + 0.1 * wobble, 1) };
    }
  });
}

const SERIES = new Map<string, SeriesPoint[]>();
for (const m of getMunicipalities()) {
  for (const ind of INDICATORS) SERIES.set(`${m.id}:${ind.id}`, buildSeries(m, ind.id));
}

export function getIndicatorYears(indicator: IndicatorId): number[] {
  if (indicator === "population") return [...POPULATION_YEARS];
  return indicator === "income" ? [2024] : [...YEARS];
}

export function isRealIndicator(indicator: IndicatorId): boolean {
  return indicator === "income" || indicator === "population";
}

export function getFiscalIncome(municipalityId: string): FiscalIncomeRecord | undefined {
  return INCOME_BY_MUNICIPALITY.get(municipalityId);
}

export function getPopulation(municipalityId: string): PopulationRecord | undefined {
  return POPULATION_BY_MUNICIPALITY.get(municipalityId);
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
  year?: number,
): number | undefined {
  const availableYears = getIndicatorYears(indicator);
  const targetYear = year ?? availableYears[availableYears.length - 1] ?? LATEST_YEAR;
  return getSeries(municipalityId, indicator).find((p) => p.year === targetYear)?.value;
}

/** Latest demo value for any metric, including the derived ones. */
export function getDerivedValue(municipalityId: string, metric: "density" | "railAccess"): number {
  const m = getMunicipality(municipalityId);
  if (!m) return 0;
  const { urban } = latent(m);
  const n = hash01(`${m.id}:${metric}`);
  if (metric === "density") return Math.round(180 + 2900 * urban ** 1.6 + 250 * n);
  const score = Math.round(clamp(22 + 62 * urban + 14 * (n - 0.5), 0, 100));
  return m.id === "82039" ? Math.min(score, 18) : score;
}

export function formatValue(metric: Pick<Metric, "decimals">, value: number | undefined): string {
  if (value === undefined) return "–";
  return new Intl.NumberFormat("nl-BE", {
    minimumFractionDigits: metric.decimals,
    maximumFractionDigits: metric.decimals,
  }).format(value);
}
