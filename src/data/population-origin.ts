import generated from "./generated/statbel-population-origin-2000-2026.json";
import type { Region, SeriesPoint } from "./types";

export type PopulationOriginMetric =
  | "belgianBackground"
  | "belgianBackgroundShare"
  | "belgianForeignBackground"
  | "belgianForeignBackgroundShare"
  | "bornAbroad"
  | "bornAbroadShare";

type OriginSeriesFields = Pick<
  (typeof generated.municipalities)[number],
  | "belgianBackgroundPopulationByYear"
  | "belgianBackgroundShareByYear"
  | "belgianForeignBackgroundPopulationByYear"
  | "belgianForeignBackgroundShareByYear"
  | "bornAbroadPopulationByYear"
  | "bornAbroadShareByYear"
>;

export type PopulationOriginGeography = OriginSeriesFields & (
  | (typeof generated.municipalities)[number]
  | (typeof generated.provinces)[number]
  | (typeof generated.regions)[number]
  | typeof generated.community
  | typeof generated.belgium
);

export const POPULATION_ORIGIN_METADATA = generated.metadata;
export const POPULATION_ORIGIN_YEARS = generated.years;
export const POPULATION_ORIGIN_MUNICIPALITIES = generated.municipalities;
export const POPULATION_ORIGIN_PROVINCES = generated.provinces;
export const POPULATION_ORIGIN_REGIONS = generated.regions;
export const POPULATION_ORIGIN_COMMUNITY = generated.community;
export const POPULATION_ORIGIN_BELGIUM = generated.belgium;

export const GERMAN_SPEAKING_COMMUNITY_CODES = new Set([
  "63001", "63012", "63087", "63013", "63023",
  "63040", "63048", "63061", "63067",
]);

const MUNICIPALITIES_BY_ID = new Map(
  POPULATION_ORIGIN_MUNICIPALITIES.map((record) => [record.id, record] as const),
);

const METRIC_FIELDS: Record<PopulationOriginMetric, keyof OriginSeriesFields> = {
  belgianBackground: "belgianBackgroundPopulationByYear",
  belgianBackgroundShare: "belgianBackgroundShareByYear",
  belgianForeignBackground: "belgianForeignBackgroundPopulationByYear",
  belgianForeignBackgroundShare: "belgianForeignBackgroundShareByYear",
  bornAbroad: "bornAbroadPopulationByYear",
  bornAbroadShare: "bornAbroadShareByYear",
};

export function getMunicipalPopulationOrigin(municipalityId: string) {
  return MUNICIPALITIES_BY_ID.get(municipalityId);
}

export function getPopulationOriginContext(
  municipalityId: string,
  province: string,
  region: Region,
) {
  return {
    municipality: getMunicipalPopulationOrigin(municipalityId),
    province: POPULATION_ORIGIN_PROVINCES.find((record) => record.province === province),
    region: POPULATION_ORIGIN_REGIONS.find((record) => record.region === region),
    community: GERMAN_SPEAKING_COMMUNITY_CODES.has(municipalityId)
      ? POPULATION_ORIGIN_COMMUNITY
      : undefined,
    belgium: POPULATION_ORIGIN_BELGIUM,
  };
}

export function getPopulationOriginSeries(
  geography: PopulationOriginGeography | undefined,
  metric: PopulationOriginMetric,
): SeriesPoint[] {
  if (!geography) return [];
  const values = geography[METRIC_FIELDS[metric]];
  return POPULATION_ORIGIN_YEARS.flatMap((year, index) => {
    const value = values[index];
    return typeof value === "number" ? [{ year, value }] : [];
  });
}

export function getPopulationOriginLatest(
  geography: PopulationOriginGeography | undefined,
  metric: PopulationOriginMetric,
): SeriesPoint | undefined {
  return getPopulationOriginSeries(geography, metric).at(-1);
}
