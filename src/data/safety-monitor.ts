import generated from "./generated/federal-police-safety-monitor-2024.json";
import type { Region } from "./types";

export type SafetyMonitorIndicator = "feelingUnsafe" | "avoidPlaces";

export interface SafetyMonitorIndicatorPoint {
  year: number;
  always: number;
  often: number;
  sometimes: number;
  rarely: number;
  never: number;
  oftenOrAlways: number;
  sampleN: number;
  tableId: string;
}

export interface SafetyMonitorPoint {
  year: number;
  feelingUnsafe: SafetyMonitorIndicatorPoint;
  avoidPlaces: SafetyMonitorIndicatorPoint;
}

const REGIONS = generated.regions;
const PROVINCES = generated.provinces;

const REGION_LABELS: Record<Region, string> = {
  Vlaanderen: "Vlaanderen",
  Wallonië: "Wallonië",
  Brussel: "Brussel",
};

export const SAFETY_MONITOR_METADATA = generated.metadata;

function cloneGeography<T extends { values: SafetyMonitorPoint[] }>(source: T): T {
  return {
    ...source,
    values: source.values.map((point) => ({
      ...point,
      feelingUnsafe: { ...point.feelingUnsafe },
      avoidPlaces: { ...point.avoidPlaces },
    })),
  };
}

export function getSafetyMonitorContext(provinceName: string | undefined, region: Region) {
  const regionName = REGION_LABELS[region];
  const province = provinceName
    ? PROVINCES.find((item) => item.name === provinceName)
    : undefined;
  const regional = REGIONS.find((item) => item.name === regionName);

  if (!regional) throw new Error(`Missing Safety Monitor region: ${regionName}`);

  return {
    geography: province ? cloneGeography(province) : cloneGeography(regional),
    geographyLevel: province ? "province" as const : "region" as const,
    region: cloneGeography(regional),
  };
}

export function getSafetyMonitorSeries(region: Region, indicator: SafetyMonitorIndicator) {
  const regionName = REGION_LABELS[region];
  const regional = REGIONS.find((item) => item.name === regionName);
  return (regional?.values ?? []).map((point) => ({
    year: point.year,
    value: point[indicator].oftenOrAlways,
  }));
}

export function getSafetyMonitorLatest(
  context: ReturnType<typeof getSafetyMonitorContext>,
  indicator: SafetyMonitorIndicator,
) {
  return context.geography.values.at(-1)?.[indicator];
}

export const SAFETY_MONITOR_REGIONS = REGIONS.map((item) => cloneGeography(item));
export const SAFETY_MONITOR_PROVINCES = PROVINCES.map((item) => cloneGeography(item));
