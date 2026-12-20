import generated from "./generated/statbel-business-survival.json";
import type { Region } from "./types";

export type BusinessSurvivalHorizon = "oneYear" | "fiveYear";

export interface BusinessSurvivalPoint {
  year: number;
  value: number;
  firstRegistrations: number;
  survivors: number;
}

export interface BusinessSurvivalGeography {
  id: string;
  name: string;
  level: "region" | "province";
  regionCode?: string;
  oneYear: BusinessSurvivalPoint[];
  fiveYear: BusinessSurvivalPoint[];
}

const REGIONS = generated.regions;
const PROVINCES = generated.provinces;

const REGION_CODES: Record<Region, keyof typeof REGIONS> = {
  Vlaanderen: "02000",
  Wallonië: "03000",
  Brussel: "04000",
};

const PROVINCE_CODES: Record<string, keyof typeof PROVINCES> = {
  Antwerpen: "10000",
  "Vlaams-Brabant": "20001",
  "West-Vlaanderen": "30000",
  "Oost-Vlaanderen": "40000",
  Limburg: "70000",
  "Waals-Brabant": "20002",
  Henegouwen: "50000",
  Luik: "60000",
  Luxemburg: "80000",
  Namen: "90000",
};

export const BUSINESS_SURVIVAL_METADATA = generated.metadata;

export const BUSINESS_SURVIVAL_HORIZONS: {
  id: BusinessSurvivalHorizon;
  label: string;
  latestCohortYear: number;
  definition: string;
}[] = [
  {
    id: "oneYear",
    label: "1-jaarsoverleving",
    latestCohortYear: generated.metadata.latestOneYearCohortYear,
    definition: generated.metadata.oneYearDefinition,
  },
  {
    id: "fiveYear",
    label: "5-jaarsoverleving",
    latestCohortYear: generated.metadata.latestFiveYearCohortYear,
    definition: generated.metadata.fiveYearDefinition,
  },
];

function cloneGeography(
  id: string,
  source: (typeof REGIONS)[keyof typeof REGIONS] | (typeof PROVINCES)[keyof typeof PROVINCES],
): BusinessSurvivalGeography {
  return {
    id,
    name: source.name,
    level: source.level,
    ...("regionCode" in source ? { regionCode: source.regionCode } : {}),
    oneYear: source.oneYear.map((point) => ({ ...point })),
    fiveYear: source.fiveYear.map((point) => ({ ...point })),
  };
}

export function getBusinessSurvivalContext(provinceName: string | undefined, region: Region) {
  const regionCode = REGION_CODES[region];
  const provinceCode = provinceName ? PROVINCE_CODES[provinceName] : undefined;
  return {
    region: cloneGeography(regionCode, REGIONS[regionCode]),
    province: provinceCode ? cloneGeography(provinceCode, PROVINCES[provinceCode]) : undefined,
  };
}

export function getBusinessSurvivalSeries(
  horizon: BusinessSurvivalHorizon,
  geography: BusinessSurvivalGeography,
): BusinessSurvivalPoint[] {
  return geography[horizon].map((point) => ({ ...point }));
}

export function getBusinessSurvivalLatest(
  horizon: BusinessSurvivalHorizon,
  geography: BusinessSurvivalGeography,
): BusinessSurvivalPoint | undefined {
  return getBusinessSurvivalSeries(horizon, geography).at(-1);
}

export const BUSINESS_SURVIVAL_REGIONS = Object.entries(REGIONS).map(([id, value]) =>
  cloneGeography(id, value),
);

export const BUSINESS_SURVIVAL_PROVINCES = Object.entries(PROVINCES).map(([id, value]) =>
  cloneGeography(id, value),
);
