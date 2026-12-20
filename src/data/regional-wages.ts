import generated from "./generated/statbel-regional-wages.json";
import type { Region } from "./types";

export interface RegionalWagePoint {
  year: number;
  value: number;
}

export interface RegionalWageGeography {
  id: string;
  name: string;
  series: RegionalWagePoint[];
}

const REGIONS = generated.regions;

const REGION_CODES: Record<Region, keyof typeof REGIONS> = {
  Vlaanderen: "02000",
  Wallonië: "03000",
  Brussel: "04000",
};

export const REGIONAL_WAGE_METADATA = generated.metadata;

export function getRegionalWageSeries(region: Region): RegionalWagePoint[] {
  return REGIONS[REGION_CODES[region]].series.map((point) => ({ ...point }));
}

export function getRegionalWageLatest(region: Region): RegionalWagePoint | undefined {
  return getRegionalWageSeries(region).at(-1);
}

export const REGIONAL_WAGE_GEOGRAPHIES: RegionalWageGeography[] = Object.entries(REGIONS).map(
  ([id, geography]) => ({
    id,
    name: geography.name,
    series: geography.series.map((point) => ({ ...point })),
  }),
);
