import generated from "./generated/statbel-road-safety.json";
import type { Region } from "./types";

export type RoadSafetyMetric =
  | "accidentsPer100Km"
  | "seriousCasualtiesPer100Km"
  | "accidents"
  | "seriousCasualties";

export interface RoadSafetyPoint {
  year: number;
  accidents: number;
  accidentsPer100Km: number;
  seriousCasualties: number;
  seriousCasualtiesPer100Km: number;
  accidentsRoadKm: number;
  seriousCasualtiesRoadKm: number;
}

export interface RoadSafetyGeography {
  name: string;
  region?: string;
  values: RoadSafetyPoint[];
}

const MUNICIPALITIES = new Map(
  generated.municipalities.map((item) => [item.id, item] as const),
);
const PROVINCES = generated.provinces;
const REGIONS = generated.regions;

const REGION_LABELS: Record<Region, string> = {
  Vlaanderen: "Vlaanderen",
  Wallonië: "Wallonië",
  Brussel: "Brussel",
};

export const ROAD_SAFETY_METADATA = generated.metadata;

function clonePoints<T extends { values: RoadSafetyPoint[] }>(source: T): T {
  return {
    ...source,
    values: source.values.map((point) => ({ ...point })),
  };
}

export function getMunicipalRoadSafety(municipalityId: string) {
  const record = MUNICIPALITIES.get(String(municipalityId).padStart(5, "0"));
  return record ? clonePoints(record) : undefined;
}

export function getRoadSafetyContext(
  municipalityId: string,
  provinceName: string | undefined,
  region: Region,
) {
  const regionName = REGION_LABELS[region];
  const province = provinceName
    ? PROVINCES.find((item) => item.name === provinceName)
    : undefined;
  const regional = REGIONS.find((item) => item.name === regionName);

  if (!regional) throw new Error(`Missing Statbel road-safety region: ${regionName}`);

  return {
    municipality: getMunicipalRoadSafety(municipalityId),
    province: province ? clonePoints(province) : undefined,
    region: clonePoints(regional),
    belgium: generated.belgium.map((point) => ({ ...point })),
  };
}

export function getRoadSafetySeries(
  geography: { values: RoadSafetyPoint[] } | undefined,
  metric: RoadSafetyMetric,
) {
  return (geography?.values ?? []).map((point) => ({
    year: point.year,
    value: point[metric],
  }));
}

export function getRoadSafetyLatest(
  geography: { values: RoadSafetyPoint[] } | undefined,
  metric: RoadSafetyMetric,
) {
  const series = getRoadSafetySeries(geography, metric);
  return series.at(-1);
}

export const ROAD_SAFETY_REGIONS = REGIONS.map((item) => clonePoints(item));
export const ROAD_SAFETY_PROVINCES = PROVINCES.map((item) => clonePoints(item));
