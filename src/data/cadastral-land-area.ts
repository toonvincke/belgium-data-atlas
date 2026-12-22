import cadastralLandAreaJson from "./generated/statbel-cadastral-land-area-2018-2026.json";
import { getHousingComparisonGeographies, getHousingGeoCodes } from "./housing";

type Numeric = number | null;
type CategoryValues = [Numeric, Numeric, Numeric, Numeric, Numeric];

type CategoryGroup =
  | "unbuilt"
  | "unbuilt-total"
  | "built"
  | "built-total"
  | "non-standardised"
  | "cadastral-total"
  | "non-cadastral-total"
  | "administrative-total"
  | "other";

interface CadastralLandAreaCategory {
  sourceLabel: string;
  group: CategoryGroup;
  parent: string | null;
  isTotal: boolean;
}

interface CadastralLandAreaData {
  metadata: {
    title: string;
    sourcePageUrl: string;
    sourceUrl: string;
    provinceAggregateUrl: string;
    regionAggregateUrl: string;
    sourceUpdatedAt: string;
    retrievedAt: string;
    referenceYears: number[];
    sourceAvailableYears: number[];
    missingSourceYears: number[];
    historicalYearsNotImported: number[];
    methodologyBreakYear: number;
    methodologyNote: string;
    interpretationNote: string;
    license: string;
    measures: Record<string, string>;
    categoryValidation: {
      municipalities: number;
      categories: number;
      rows: number;
      rowsPerMunicipality: number;
      arithmeticChecks: number;
      arithmeticSkippedDueToNullSourceValues: Record<string, number>;
      arithmeticFailures: number;
    };
    reconciliation2026: {
      comparisons: number;
      maxAbsoluteDifferenceHa: number;
      toleranceHa: number;
      differences: {
        level: "province" | "region";
        geography: string;
        category: string;
        publishedAreaHa: number;
        municipalSumAreaHa: number;
        differenceHa: number;
      }[];
    };
  };
  years: number[];
  categories: Record<string, CadastralLandAreaCategory>;
  municipalityGeo: Record<string, {
    name: string;
    province: string | null;
    region: string;
  }>;
  data: Record<string, Record<string, Record<string, CategoryValues>>>;
}

const cadastralData = cadastralLandAreaJson as unknown as CadastralLandAreaData;

export type CadastralLandAreaMetric =
  | "parcelCount"
  | "taxableAreaHa"
  | "nonTaxableAreaHa"
  | "totalAreaHa"
  | "totalAreaPermille";

export interface CadastralLandAreaSummary {
  geographyCode: string;
  year: number;
  categoryCode: string;
  label: string;
  parcelCount: Numeric;
  taxableAreaHa: Numeric;
  nonTaxableAreaHa: Numeric;
  totalAreaHa: Numeric;
  totalAreaPermille: Numeric;
}

export interface CadastralLandAreaSeriesPoint {
  year: number;
  value: Numeric;
}

const CATEGORY_ORDER = [
  "1TOT", "1AE", "1BC", "1DI", "1F", "1G", "1H", "1J", "1K", "1L", "1MNOP",
  "2TOT", "2A1A2", "2B", "2C", "2DEF", "2G", "2H", "2I", "2JK", "2L", "2M", "2N", "2O", "2P", "2Q", "2RST",
  "3TOT", "4TOT", "5TOT", "6TOT",
] as const;

const CATEGORY_LABELS: Record<string, string> = {
  "1TOT": "Onbebouwde percelen",
  "1AE": "Akkerland, niet elders genoemd",
  "1BC": "Grasland",
  "1DI": "Tuinen en parken",
  "1F": "Boomgaarden",
  "1G": "Bos",
  "1H": "Woeste gronden",
  "1J": "Recreatie en sport",
  "1K": "Gekadastreerde wateren",
  "1L": "Gekadastreerde wegen",
  "1MNOP": "Andere onbebouwde percelen",
  "2TOT": "Bebouwde percelen",
  "2A1A2": "Appartementen",
  "2B": "Gebouwen (building)",
  "2C": "Huizen en hoeven",
  "2DEF": "Bijgebouwen en serres",
  "2G": "Ambacht en industriegebouwen",
  "2H": "Opslagruimte",
  "2I": "Banken en kantoren",
  "2JK": "Gebouwen met handelsbestemming",
  "2L": "Openbare gebouwen",
  "2M": "Nutsvoorzieningen",
  "2N": "Sociale en zorggebouwen",
  "2O": "Onderwijs, onderzoek en cultuur",
  "2P": "Gebouwen voor eredienst",
  "2Q": "Recreatie en sport",
  "2RST": "Andere bebouwde percelen",
  "3TOT": "Niet-genormaliseerde percelen",
  "4TOT": "Gekadastreerde oppervlakte",
  "5TOT": "Niet-gekadastreerde oppervlakte",
  "6TOT": "Totale oppervlakte",
};

const aggregateCache = new Map<string, CadastralLandAreaSummary | undefined>();

export const CADASTRAL_LAND_AREA_SOURCE_METADATA = cadastralData.metadata;
export const CADASTRAL_LAND_AREA_YEARS = cadastralData.years;
export const CADASTRAL_LAND_AREA_LATEST_YEAR = Math.max(...cadastralData.years);
export const CADASTRAL_LAND_AREA_CATEGORIES = cadastralData.categories;

function sumStrict(values: Numeric[]): Numeric {
  if (!values.length || values.some((value) => typeof value !== "number")) return null;
  return (values as number[]).reduce((sum, value) => sum + value, 0);
}

function getMemberMunicipalityIds(geographyCode: string): string[] {
  if (cadastralData.data[geographyCode]) return [geographyCode];

  return Object.keys(cadastralData.data).filter((municipalityId) => {
    const geo = getHousingGeoCodes(municipalityId);
    return (
      geo.province === geographyCode
      || geo.region === geographyCode
      || geo.belgium === geographyCode
      || geo.community === geographyCode
    );
  });
}

function rawValues(municipalityId: string, year: number, categoryCode: string): CategoryValues | undefined {
  return cadastralData.data[municipalityId]?.[String(year)]?.[categoryCode];
}

export function getCadastralLandAreaCategoryLabel(categoryCode: string): string {
  return CATEGORY_LABELS[categoryCode]
    ?? cadastralData.categories[categoryCode]?.sourceLabel.replace(/^\s*[-–]\s*/, "").replace(/\s*\([0-9A-Z]+\)$/, "")
    ?? categoryCode;
}

export function getCadastralLandAreaCategories(group?: CategoryGroup): {
  code: string;
  label: string;
  sourceLabel: string;
  group: CategoryGroup;
  parent: string | null;
  isTotal: boolean;
}[] {
  return CATEGORY_ORDER
    .filter((code) => !group || cadastralData.categories[code]?.group === group)
    .map((code) => ({
      code,
      label: getCadastralLandAreaCategoryLabel(code),
      sourceLabel: cadastralData.categories[code].sourceLabel,
      group: cadastralData.categories[code].group,
      parent: cadastralData.categories[code].parent,
      isTotal: cadastralData.categories[code].isTotal,
    }));
}

export function getCadastralLandAreaSummary(
  geographyCode: string,
  year: number,
  categoryCode: string,
): CadastralLandAreaSummary | undefined {
  const cacheKey = geographyCode + "|" + year + "|" + categoryCode;
  if (aggregateCache.has(cacheKey)) return aggregateCache.get(cacheKey);

  if (!cadastralData.years.includes(year) || !cadastralData.categories[categoryCode]) {
    aggregateCache.set(cacheKey, undefined);
    return undefined;
  }

  const memberIds = getMemberMunicipalityIds(geographyCode);
  if (!memberIds.length) {
    aggregateCache.set(cacheKey, undefined);
    return undefined;
  }

  const rows = memberIds.map((id) => rawValues(id, year, categoryCode));
  if (rows.some((row) => !row)) {
    aggregateCache.set(cacheKey, undefined);
    return undefined;
  }

  const values = rows as CategoryValues[];
  const parcelCount = sumStrict(values.map((row) => row[0]));
  const taxableAreaHa = sumStrict(values.map((row) => row[1]));
  const nonTaxableAreaHa = sumStrict(values.map((row) => row[2]));
  const totalAreaHa = sumStrict(values.map((row) => row[3]));

  let totalAreaPermille: Numeric;
  if (memberIds.length === 1) {
    totalAreaPermille = values[0][4];
  } else if (totalAreaHa === null) {
    totalAreaPermille = null;
  } else {
    const denominators = memberIds.map((id) => rawValues(id, year, "6TOT")?.[3] ?? null);
    const denominator = sumStrict(denominators);
    totalAreaPermille = denominator && denominator > 0 ? (totalAreaHa / denominator) * 1000 : null;
  }

  const result: CadastralLandAreaSummary = {
    geographyCode,
    year,
    categoryCode,
    label: getCadastralLandAreaCategoryLabel(categoryCode),
    parcelCount,
    taxableAreaHa,
    nonTaxableAreaHa,
    totalAreaHa,
    totalAreaPermille,
  };
  aggregateCache.set(cacheKey, result);
  return result;
}

export function getCadastralLandAreaSeries(
  geographyCode: string,
  categoryCode: string,
  metric: CadastralLandAreaMetric = "totalAreaHa",
): CadastralLandAreaSeriesPoint[] {
  return cadastralData.years.map((year) => ({
    year,
    value: getCadastralLandAreaSummary(geographyCode, year, categoryCode)?.[metric] ?? null,
  }));
}

export function getCadastralLandAreaComparisonGeographies(municipalityId: string) {
  return getHousingComparisonGeographies(municipalityId);
}
