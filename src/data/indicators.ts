import { clamp, hash01 } from "./demo";
import { getMunicipalities, getMunicipality } from "./municipalities";
import fiscalIncome from "./generated/statbel-fiscal-income-2024.json";
import populationData from "./generated/statbel-population-1992-2026.json";
import ageStructureData from "./generated/statbel-age-structure-2026.json";
import rvaData from "./generated/rva-unemployment-2017-2026.json";
import { getCensusLabourMarket } from "./census";
import type { Indicator, IndicatorId, Metric, MetricId, Municipality, SeriesPoint } from "./types";

export const YEARS = [2019, 2020, 2021, 2022, 2023, 2024] as const;
export const POPULATION_YEARS = Array.from({ length: 35 }, (_, index) => 1992 + index);
export const RVA_YEARS = Array.from({ length: 10 }, (_, index) => 2017 + index);
export const FIRST_YEAR = 2019;
export const LATEST_YEAR = 2024;

type FiscalIncomeRecord = (typeof fiscalIncome.municipalities)[number];
type PopulationRecord = (typeof populationData.municipalities)[number];
type AgeStructureRecord = (typeof ageStructureData.municipalities)[number];
type RvaRecord = (typeof rvaData.municipalities)[number];
const INCOME_BY_MUNICIPALITY = new Map(fiscalIncome.municipalities.map((row) => [row.id, row] as const));
const POPULATION_BY_MUNICIPALITY = new Map(populationData.municipalities.map((row) => [row.id, row] as const));
const AGE_BY_MUNICIPALITY = new Map(ageStructureData.municipalities.map((row) => [row.id, row] as const));
const RVA_BY_MUNICIPALITY = new Map(rvaData.municipalities.map((row) => [row.id, row] as const));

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
    label: "RVA-werkzoekende werklozen",
    shortLabel: "RVA-werklozen",
    unit: "personen (jaargem.)",
    decimals: 1,
    description: "Gemiddeld aantal uitkeringsgerechtigde volledig werklozen die als werkzoekend geregistreerd staan (UVW-WZ). Dit is geen ILO-werkloosheidsgraad en omvat niet alle werkzoekenden. RVA, jaargemiddelden 2017–2026; 2026 t/m oktober.",
    proposedSource: "rva",
  },
  {
    id: "employmentRate",
    label: "Werkgelegenheidsgraad (20-64)",
    shortLabel: "Werkgelegenheidsgraad",
    unit: "%",
    decimals: 1,
    description: "Aandeel van de bevolking van 20 tot en met 64 jaar dat werkt, volgens de Statbel Census 2021.",
    proposedSource: "statbel",
  },
  {
    id: "censusUnemploymentRate",
    label: "Werkloosheidsgraad (15-64)",
    shortLabel: "Werkloosheidsgraad",
    unit: "%",
    decimals: 1,
    description: "Aandeel van de beroepsbevolking van 15 tot en met 64 jaar dat werkloos is, volgens de Statbel Census 2021.",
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
    description: "Berekend uit de Statbel-leeftijdsverdeling op 1 januari 2026. Alle nationaliteits- en burgerlijke-staatcategorieën zijn per leeftijdsjaar opgeteld; bij een even inwonertal is het gemiddelde van de twee middelste leeftijden genomen.",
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
    id: "leadingListShare",
    label: "Aandeel grootste lijst",
    shortLabel: "Grootste lijst",
    unit: "%",
    decimals: 1,
    description: "Aandeel van de geldige stemmen voor de grootste lijst bij de Kamerverkiezingen van 2024.",
    proposedSource: "elections",
  },
];

/** Two hidden demo factors so indicators relate to each other in a plausible way. */
export function latent(m: Municipality): { urban: number; wealth: number } {
  const urban = clamp(((m.sizeClass - 1) / 4) * 0.7 + 0.3 * hash01(`${m.id}:u`), 0, 1);
  const wealth = hash01(`${m.id}:w`);
  return { urban, wealth };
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
  if (id === "unemployment") {
    const record = RVA_BY_MUNICIPALITY.get(m.id);
    return record
      ? RVA_YEARS.flatMap((year, index) => {
          const value = record.jobSeekingFullUnemployedByYear[index];
          return value === undefined || value === null ? [] : [{ year, value }];
        })
      : [];
  }
  if (id === "income") {
    const record = INCOME_BY_MUNICIPALITY.get(m.id);
    return record ? [{ year: 2024, value: record.wealthIndex }] : [];
  }
  if (id === "employmentRate") {
    const record = getCensusLabourMarket(m.id);
    return record ? [{ year: 2021, value: record.age20to64.employmentRate }] : [];
  }
  if (id === "censusUnemploymentRate") {
    const record = getCensusLabourMarket(m.id);
    return record && record.age15to64.unemploymentRate !== null
      ? [{ year: 2021, value: record.age15to64.unemploymentRate }]
      : [];
  }
  if (id === "medianAge") {
    const record = AGE_BY_MUNICIPALITY.get(m.id);
    return record ? [{ year: 2026, value: record.medianAge }] : [];
  }
  return [];
}

const SERIES = new Map<string, SeriesPoint[]>();
for (const m of getMunicipalities()) {
  for (const ind of INDICATORS) SERIES.set(`${m.id}:${ind.id}`, buildSeries(m, ind.id));
}

export function getIndicatorYears(indicator: IndicatorId): number[] {
  if (indicator === "population") return [...POPULATION_YEARS];
  if (indicator === "unemployment") return [...RVA_YEARS];
  if (indicator === "income") return [2024];
  if (indicator === "employmentRate" || indicator === "censusUnemploymentRate") return [2021];
  if (indicator === "medianAge") return [2026];
  return [...YEARS];
}

export function isRealIndicator(indicator: IndicatorId): boolean {
  return indicator === "income" || indicator === "population" || indicator === "unemployment" || indicator === "employmentRate" || indicator === "censusUnemploymentRate" || indicator === "medianAge";
}

export function getFiscalIncome(municipalityId: string): FiscalIncomeRecord | undefined {
  return INCOME_BY_MUNICIPALITY.get(municipalityId);
}

export function getPopulation(municipalityId: string): PopulationRecord | undefined {
  return POPULATION_BY_MUNICIPALITY.get(municipalityId);
}

export function getAgeStructure(municipalityId: string): AgeStructureRecord | undefined {
  return AGE_BY_MUNICIPALITY.get(municipalityId);
}

export function getRvaUnemployment(municipalityId: string): RvaRecord | undefined {
  return RVA_BY_MUNICIPALITY.get(municipalityId);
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
