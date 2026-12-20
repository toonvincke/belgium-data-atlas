import generated from "./generated/statbel-population-movement-1992-2025.json";
import { GERMAN_SPEAKING_COMMUNITY_CODES } from "./population-origin";
import type { Region, SeriesPoint } from "./types";

export type PopulationMovementMetric =
  | "internalIn"
  | "internalOut"
  | "internalBalance"
  | "internationalIn"
  | "internationalOut"
  | "internationalBalance";

type MovementSeriesFields = {
  internalMigrationInByYear?: number[];
  internalMigrationOutByYear?: number[];
  internalMigrationBalanceByYear: number[];
  internationalImmigrationByYear: number[];
  internationalEmigrationByYear: number[];
  internationalMigrationBalanceByYear: number[];
};

export type PopulationMovementGeography = MovementSeriesFields & (
  | (typeof generated.municipalities)[number]
  | (typeof generated.provinces)[number]
  | (typeof generated.regions)[number]
  | typeof generated.belgium
  | typeof generated.community
);

export const POPULATION_MOVEMENT_METADATA = generated.metadata;
export const POPULATION_MOVEMENT_YEARS = generated.years;
export const POPULATION_MOVEMENT_MUNICIPALITIES = generated.municipalities;
export const POPULATION_MOVEMENT_PROVINCES = generated.provinces;
export const POPULATION_MOVEMENT_REGIONS = generated.regions;
export const POPULATION_MOVEMENT_COMMUNITY = generated.community;
export const POPULATION_MOVEMENT_BELGIUM = generated.belgium;

const MUNICIPALITIES_BY_ID = new Map(
  POPULATION_MOVEMENT_MUNICIPALITIES.map((record) => [record.id, record] as const),
);

const METRIC_FIELDS: Record<PopulationMovementMetric, keyof MovementSeriesFields> = {
  internalIn: "internalMigrationInByYear",
  internalOut: "internalMigrationOutByYear",
  internalBalance: "internalMigrationBalanceByYear",
  internationalIn: "internationalImmigrationByYear",
  internationalOut: "internationalEmigrationByYear",
  internationalBalance: "internationalMigrationBalanceByYear",
};

export function getMunicipalPopulationMovement(municipalityId: string) {
  return MUNICIPALITIES_BY_ID.get(municipalityId);
}

export function getPopulationMovementContext(
  municipalityId: string,
  province: string,
  region: Region,
) {
  return {
    municipality: getMunicipalPopulationMovement(municipalityId),
    province: POPULATION_MOVEMENT_PROVINCES.find((record) => record.province === province),
    region: POPULATION_MOVEMENT_REGIONS.find((record) => record.region === region),
    community: GERMAN_SPEAKING_COMMUNITY_CODES.has(municipalityId)
      ? POPULATION_MOVEMENT_COMMUNITY
      : undefined,
    belgium: POPULATION_MOVEMENT_BELGIUM,
  };
}

export function getPopulationMovementSeries(
  geography: PopulationMovementGeography | undefined,
  metric: PopulationMovementMetric,
): SeriesPoint[] {
  if (!geography) return [];
  const values = geography[METRIC_FIELDS[metric]];
  if (!values) return [];
  return POPULATION_MOVEMENT_YEARS.flatMap((year, index) => {
    const value = values[index];
    return typeof value === "number" ? [{ year, value }] : [];
  });
}

export function getPopulationMovementLatest(
  geography: PopulationMovementGeography | undefined,
  metric: PopulationMovementMetric,
): SeriesPoint | undefined {
  return getPopulationMovementSeries(geography, metric).at(-1);
}
