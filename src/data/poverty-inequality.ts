import generated from "./generated/statbel-poverty-inequality.json";
import type { Region } from "./types";

export type PovertyIndicatorId = keyof typeof generated.indicators;

export interface PovertyPoint {
  year: number;
  value: number;
}

export interface PovertyIndicator {
  id: PovertyIndicatorId;
  label: string;
  unit: string;
  definition: string;
  provinceAvailable: boolean;
}

export interface PovertyGeography {
  id: string;
  name: string;
  level: "region" | "province" | "country";
  regionCode?: string;
  values: Partial<Record<PovertyIndicatorId, PovertyPoint[]>>;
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

export const POVERTY_METADATA = generated.metadata;

export const POVERTY_INDICATORS: PovertyIndicator[] = Object.entries(generated.indicators).map(
  ([id, indicator]) => ({
    id: id as PovertyIndicatorId,
    label: indicator.label,
    unit: indicator.unit,
    definition: indicator.definition,
    provinceAvailable: indicator.provinceAvailable,
  }),
);

function cloneGeography(
  id: string,
  source:
    | (typeof REGIONS)[keyof typeof REGIONS]
    | (typeof PROVINCES)[keyof typeof PROVINCES]
    | typeof generated.belgium,
): PovertyGeography {
  return {
    id,
    name: source.name,
    level: source.level,
    ...("regionCode" in source ? { regionCode: source.regionCode } : {}),
    values: Object.fromEntries(
      Object.entries(source.values).map(([key, series]) => [
        key,
        series.map((point) => ({ ...point })),
      ]),
    ) as PovertyGeography["values"],
  };
}

export function getPovertyContext(provinceName: string | undefined, region: Region) {
  const regionCode = REGION_CODES[region];
  const provinceCode = provinceName ? PROVINCE_CODES[provinceName] : undefined;
  return {
    region: cloneGeography(regionCode, REGIONS[regionCode]),
    province: provinceCode ? cloneGeography(provinceCode, PROVINCES[provinceCode]) : undefined,
    belgium: cloneGeography("BE", generated.belgium),
  };
}

export function getPovertySeries(
  indicator: PovertyIndicatorId,
  geography: PovertyGeography,
): PovertyPoint[] {
  return geography.values[indicator]?.map((point) => ({ ...point })) ?? [];
}

export function getPovertyLatest(
  indicator: PovertyIndicatorId,
  geography: PovertyGeography,
): PovertyPoint | undefined {
  return getPovertySeries(indicator, geography).at(-1);
}

export const POVERTY_REGIONS = Object.entries(REGIONS).map(([id, geography]) =>
  cloneGeography(id, geography),
);
export const POVERTY_PROVINCES = Object.entries(PROVINCES).map(([id, geography]) =>
  cloneGeography(id, geography),
);
export const POVERTY_BELGIUM = cloneGeography("BE", generated.belgium);
