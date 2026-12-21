import buildingStockJson from "./generated/statbel-building-stock-2023-2026.json";
import buildingPermitsJson from "./generated/statbel-building-permits-1996-2026.json";
import realEstateJson from "./generated/statbel-real-estate-2010-2026.json";
import censusJson from "./generated/statbel-housing-census-2011-2021.json";

type Numeric = number | null;
type StockYearRecord = Record<string, Record<string, Numeric>>;
type PermitMetrics = Record<string, Numeric>;

interface StockGeo {
  level: number;
  name: string;
  years: Record<string, StockYearRecord>;
}

interface BuildingStockData {
  metadata: {
    title: string;
    sourceUrls: string[];
    referenceYears: number[];
    geographicLevels: string[];
    license: string;
    retrievedAt: string;
    communityAggregation: string;
  };
  years: number[];
  municipalityGeo: Record<string, {
    name: string;
    province: string | null;
    provinceCode: string | null;
    region: string;
    regionCode: string;
  }>;
  geographies: Record<string, StockGeo>;
  communities: {
    germanSpeaking: {
      name: string;
      level: string;
      years: Record<string, StockYearRecord>;
    };
  };
  statTypes: Record<string, string>;
  buildingTypes: Record<string, string>;
}

interface PermitData {
  metadata: {
    title: string;
    annualSourceUrl: string;
    monthlySourceUrl: string;
    annualYears: number[];
    monthly2026Months: number[];
    annualReconciliation?: Record<string, unknown>;
    monthly2026Reconciliation?: Record<string, unknown>;
    municipalityReconciliationNote?: string;
    license: string;
    retrievedAt: string;
  };
  annual: Record<string, Record<string, PermitMetrics>>;
  communities: {
    germanSpeaking: {
      name: string;
      annual: Record<string, PermitMetrics>;
    };
  };
  monthly2026: {
    year: number;
    months: number[];
    throughMonth: number;
    geographies: Record<string, {
      months: Record<string, PermitMetrics>;
      ytd: PermitMetrics;
    }>;
    communities: {
      germanSpeaking: {
        name: string;
        months: Record<string, PermitMetrics>;
        ytd: PermitMetrics;
      };
    };
  };
}

interface PriceRecord {
  transactions: Numeric;
  p25: Numeric;
  median: Numeric;
  p75: Numeric;
}

export type PricePropertyType = "allHouses" | "apartments" | "attachedHouses" | "detachedHouses";

interface RealEstateData {
  metadata: {
    title: string;
    sourceUrl: string;
    annualYears: number[];
    latestQuarter: { year: number; period: string };
    geographicLevels: string[];
    medianSuppressionThreshold: number;
    license: string;
    retrievedAt: string;
    methodologyNote: string;
  };
  annual: Record<string, Record<PricePropertyType, Record<string, PriceRecord>>>;
  latestQuarter: {
    year: number;
    period: string;
    geographies: Record<string, Partial<Record<PricePropertyType, PriceRecord>>>;
  };
}

interface CensusTableRecord {
  categories: Record<string, Numeric>;
  total: Numeric;
}

interface CensusYearRecord {
  tenure?: CensusTableRecord;
  occupancy?: CensusTableRecord;
}

interface CensusGeo {
  level: string;
  name: string;
  years: Record<string, CensusYearRecord>;
}

interface CensusData {
  metadata: {
    title: string;
    ownershipSourceUrl: string;
    occupancySourceUrl: string;
    referenceYears: number[];
    license: string;
    retrievedAt: string;
    occupancyNote: string;
    communityAggregation: string;
  };
  geographies: Record<string, CensusGeo>;
  communities: Record<string, {
    name: string;
    years: Record<string, CensusYearRecord>;
  }>;
}

const buildingStock = buildingStockJson as unknown as BuildingStockData;
const buildingPermits = buildingPermitsJson as unknown as PermitData;
const realEstate = realEstateJson as unknown as RealEstateData;
const census = censusJson as unknown as CensusData;

export const HOUSING_STOCK_YEARS = buildingStock.years;
export const HOUSING_CENSUS_YEARS = [2011, 2021];
export const BUILDING_PERMIT_ANNUAL_YEARS = buildingPermits.metadata.annualYears;
export const REAL_ESTATE_ANNUAL_YEARS = realEstate.metadata.annualYears;

export const HOUSING_BUILDING_TYPE_LABELS: Record<string, string> = {
  R1: "Gesloten bebouwing",
  R2: "Halfopen bebouwing",
  R3: "Open bebouwing",
  R4: "Gebouwen met appartementen",
  R5: "Handelsgebouwen",
  R6: "Andere gebouwen",
};

export const HOUSING_PROPERTY_TYPE_LABELS: Record<PricePropertyType, string> = {
  allHouses: "Alle huizen (exclusief appartementen)",
  apartments: "Appartementen",
  attachedHouses: "Gesloten en halfopen huizen",
  detachedHouses: "Open bebouwing",
};

export const GERMAN_SPEAKING_COMMUNITY_CODES = new Set([
  "63001", "63012", "63013", "63023", "63040", "63048", "63061", "63067", "63087",
]);

export interface HousingGeoCodes {
  municipality: string;
  province?: string;
  region?: string;
  belgium: string;
  community?: "germanSpeaking";
}

export interface HousingComparisonGeo {
  code: string;
  label: string;
  level: "municipality" | "province" | "region" | "country" | "community";
}

export function getHousingGeoCodes(municipalityId: string): HousingGeoCodes {
  const meta = buildingStock.municipalityGeo[municipalityId];
  return {
    municipality: municipalityId,
    province: meta?.provinceCode ?? undefined,
    region: meta?.regionCode,
    belgium: "01000",
    community: GERMAN_SPEAKING_COMMUNITY_CODES.has(municipalityId) ? "germanSpeaking" : undefined,
  };
}

export function getHousingComparisonGeographies(municipalityId: string): HousingComparisonGeo[] {
  const codes = getHousingGeoCodes(municipalityId);
  const meta = buildingStock.municipalityGeo[municipalityId];
  const result: HousingComparisonGeo[] = [
    { code: municipalityId, label: "Gemeente", level: "municipality" },
  ];
  if (codes.province) {
    result.push({ code: codes.province, label: meta?.province ?? "Provincie", level: "province" });
  }
  if (codes.region) {
    result.push({ code: codes.region, label: meta?.region ?? "Gewest", level: "region" });
  }
  result.push({ code: codes.belgium, label: "België", level: "country" });
  if (codes.community) {
    result.push({
      code: codes.community,
      label: "Duitstalige Gemeenschap",
      level: "community",
    });
  }
  return result;
}

function getStockYearRecord(geoCode: string, year: number): StockYearRecord | undefined {
  if (geoCode === "germanSpeaking") {
    return buildingStock.communities.germanSpeaking.years[String(year)];
  }
  return buildingStock.geographies[geoCode]?.years[String(year)];
}

function sumBuildingTypes(record: StockYearRecord | undefined, statType: string): number {
  const values = record?.[statType] ?? {};
  return Object.values(values).reduce<number>(
    (sum, value) => sum + (typeof value === "number" ? value : 0),
    0,
  );
}

function sumStatTypes(record: StockYearRecord | undefined, statTypes: string[]): number {
  return statTypes.reduce((sum, statType) => sum + sumBuildingTypes(record, statType), 0);
}

export interface BuildingStockSummary {
  year: number;
  buildings: number;
  dwellings: number;
  apartmentDwellings: number;
  apartmentShare: number | null;
  dwellingsByType: Record<string, number>;
  pre1946Share: number | null;
  post2011Share: number | null;
  centralHeatingOrAirConditioningShare: number | null;
  bathroomShare: number | null;
  garageOrParkingShare: number | null;
}

export function getBuildingStockSummary(geoCode: string, year: number): BuildingStockSummary | undefined {
  const record = getStockYearRecord(geoCode, year);
  if (!record) return undefined;
  const buildings = sumBuildingTypes(record, "T1");
  const dwellings = sumBuildingTypes(record, "T8");
  if (buildings === 0 && dwellings === 0) return undefined;
  const dwellingsByType = Object.fromEntries(
    Object.keys(HOUSING_BUILDING_TYPE_LABELS).map((type) => [
      type,
      record.T8?.[type] ?? 0,
    ]),
  );
  const apartmentDwellings = dwellingsByType.R4 ?? 0;
  const pre1946 = sumStatTypes(record, ["T3.1", "T3.2", "T3.3"]);
  const post2011 = sumBuildingTypes(record, "T3.7.4");
  const heating = sumBuildingTypes(record, "T5");
  const bathrooms = sumBuildingTypes(record, "T6.1");
  const parking = sumBuildingTypes(record, "T7.1");
  const share = (numerator: number, denominator: number) =>
    denominator > 0 ? (numerator / denominator) * 100 : null;
  return {
    year,
    buildings,
    dwellings,
    apartmentDwellings,
    apartmentShare: share(apartmentDwellings, dwellings),
    dwellingsByType,
    pre1946Share: share(pre1946, buildings),
    post2011Share: share(post2011, buildings),
    centralHeatingOrAirConditioningShare: share(heating, buildings),
    bathroomShare: share(bathrooms, buildings),
    garageOrParkingShare: share(parking, buildings),
  };
}

function getCensusYearRecord(geoCode: string, year: number): CensusYearRecord | undefined {
  if (geoCode === "germanSpeaking") {
    return census.communities.germanSpeaking?.years[String(year)];
  }
  return census.geographies[geoCode]?.years[String(year)];
}

function findCategory(categories: Record<string, Numeric>, match: (label: string) => boolean): number | null {
  const key = Object.keys(categories).find(match);
  if (!key) return null;
  return categories[key] ?? null;
}

export interface HousingCensusSummary {
  year: number;
  ownerOccupied: number | null;
  rented: number | null;
  notSpecified: number | null;
  occupiedDwellings: number | null;
  unoccupiedDwellings: number | null;
  totalConventionalDwellings: number | null;
  ownerShare: number | null;
  renterShare: number | null;
  unoccupiedShare: number | null;
}

export function getHousingCensusSummary(geoCode: string, year: number): HousingCensusSummary | undefined {
  const record = getCensusYearRecord(geoCode, year);
  if (!record) return undefined;
  const tenure = record.tenure;
  const occupancy = record.occupancy;
  const ownerOccupied = tenure
    ? findCategory(tenure.categories, (label) => label.toLowerCase().includes("eigenaar"))
    : null;
  const rented = tenure
    ? findCategory(tenure.categories, (label) => label.toLowerCase().includes("huur"))
    : null;
  const notSpecified = tenure
    ? findCategory(tenure.categories, (label) => label.toLowerCase().includes("niet aangegeven"))
    : null;
  const occupiedDwellings = occupancy
    ? findCategory(
        occupancy.categories,
        (label) => label.toLowerCase().includes("bewoonde conventionele woningen")
          && !label.toLowerCase().includes("niet-bewoonde"),
      )
    : null;
  const unoccupiedDwellings = occupancy
    ? findCategory(occupancy.categories, (label) => label.toLowerCase().includes("niet-bewoonde conventionele woningen"))
    : null;
  const tenureTotal = tenure?.total ?? null;
  const totalConventionalDwellings = occupancy?.total ?? null;
  const percent = (value: number | null, total: number | null) =>
    value !== null && total !== null && total > 0 ? (value / total) * 100 : null;
  return {
    year,
    ownerOccupied,
    rented,
    notSpecified,
    occupiedDwellings,
    unoccupiedDwellings,
    totalConventionalDwellings,
    ownerShare: percent(ownerOccupied, tenureTotal),
    renterShare: percent(rented, tenureTotal),
    unoccupiedShare: percent(unoccupiedDwellings, totalConventionalDwellings),
  };
}

export function getBuildingPermitAnnual(geoCode: string, year: number): PermitMetrics | undefined {
  if (geoCode === "germanSpeaking") {
    return buildingPermits.communities.germanSpeaking.annual[String(year)];
  }
  return buildingPermits.annual[geoCode]?.[String(year)];
}

export function getBuildingPermitYtd(geoCode: string): {
  throughMonth: number;
  months: number[];
  metrics: PermitMetrics;
} | undefined {
  if (geoCode === "germanSpeaking") {
    return {
      throughMonth: buildingPermits.monthly2026.throughMonth,
      months: buildingPermits.monthly2026.months,
      metrics: buildingPermits.monthly2026.communities.germanSpeaking.ytd,
    };
  }
  const record = buildingPermits.monthly2026.geographies[geoCode];
  if (!record) return undefined;
  return {
    throughMonth: buildingPermits.monthly2026.throughMonth,
    months: buildingPermits.monthly2026.months,
    metrics: record.ytd,
  };
}

export function getBuildingPermitLatestMonth(geoCode: string): {
  month: number;
  metrics: PermitMetrics;
} | undefined {
  const month = buildingPermits.monthly2026.throughMonth;
  if (geoCode === "germanSpeaking") {
    const metrics = buildingPermits.monthly2026.communities.germanSpeaking.months[String(month)];
    return metrics ? { month, metrics } : undefined;
  }
  const metrics = buildingPermits.monthly2026.geographies[geoCode]?.months[String(month)];
  return metrics ? { month, metrics } : undefined;
}

export function getBuildingPermitAnnualYears(): number[] {
  return buildingPermits.metadata.annualYears;
}

export function getRealEstateAnnual(
  geoCode: string,
  propertyType: PricePropertyType,
  year: number,
): PriceRecord | undefined {
  return realEstate.annual[geoCode]?.[propertyType]?.[String(year)];
}

export function getLatestRealEstate(
  geoCode: string,
  propertyType: PricePropertyType,
): (PriceRecord & { year: number; period: string }) | undefined {
  const record = realEstate.latestQuarter.geographies[geoCode]?.[propertyType];
  return record
    ? { ...record, year: realEstate.latestQuarter.year, period: realEstate.latestQuarter.period }
    : undefined;
}

export function getRealEstateLatestPeriod(): { year: number; period: string } {
  return {
    year: realEstate.latestQuarter.year,
    period: realEstate.latestQuarter.period,
  };
}

export function getRealEstateAnnualYears(): number[] {
  return realEstate.metadata.annualYears;
}

export const HOUSING_SOURCE_METADATA = {
  buildingStock: {
    title: "Kadastrale woningvoorraad",
    sourceUrls: buildingStock.metadata.sourceUrls,
    referenceYears: buildingStock.years,
    definition: "Kadastrale telling van gebouwen en woongelegenheden; dit is geen telling van uitsluitend bewoonde woningen.",
  },
  buildingPermits: {
    title: "Bouwvergunningen",
    annualSourceUrl: buildingPermits.metadata.annualSourceUrl,
    monthlySourceUrl: buildingPermits.metadata.monthlySourceUrl,
    annualYears: buildingPermits.metadata.annualYears,
    monthly2026Months: buildingPermits.metadata.monthly2026Months,
    municipalityReconciliationNote: buildingPermits.metadata.municipalityReconciliationNote,
  },
  realEstate: {
    title: "Vastgoedtransacties en prijzen",
    sourceUrl: realEstate.metadata.sourceUrl,
    annualYears: realEstate.metadata.annualYears,
    latestQuarter: realEstate.metadata.latestQuarter,
    medianSuppressionThreshold: realEstate.metadata.medianSuppressionThreshold,
    methodologyNote: realEstate.metadata.methodologyNote,
  },
  census: {
    title: "Census woningbezit en bewoning",
    ownershipSourceUrl: census.metadata.ownershipSourceUrl,
    occupancySourceUrl: census.metadata.occupancySourceUrl,
    referenceYears: census.metadata.referenceYears,
    occupancyNote: census.metadata.occupancyNote,
    communityAggregation: census.metadata.communityAggregation,
  },
};
