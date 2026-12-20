import generated from "./generated/statbel-nationality-population-1992-2026.json";
import type { Region, SeriesPoint } from "./types";

export type NationalityPopulationMetric = "nonBelgian" | "share";

export type NationalityPopulationGeography = {
  id: string;
  name: string;
  totalPopulationByYear: number[];
  belgianPopulationByYear: number[];
  nonBelgianPopulationByYear: number[];
  nonBelgianShareByYear: number[];
  province?: string;
  region?: string;
  community?: string;
};

export const NATIONALITY_POPULATION_METADATA = generated.metadata;
export const NATIONALITY_POPULATION_YEARS = generated.years;
export const NATIONALITY_POPULATION_MUNICIPALITIES = generated.municipalities;
export const NATIONALITY_POPULATION_PROVINCES = generated.provinces;
export const NATIONALITY_POPULATION_REGIONS = generated.regions;
export const NATIONALITY_POPULATION_COMMUNITY = generated.community;
export const NATIONALITY_POPULATION_BELGIUM = generated.belgium;

export const GERMAN_SPEAKING_COMMUNITY_CODES = new Set([
  "63001", "63012", "63087", "63013", "63023",
  "63040", "63048", "63061", "63067",
]);

const MUNICIPALITIES_BY_ID = new Map(
  NATIONALITY_POPULATION_MUNICIPALITIES.map((record) => [record.id, record] as const),
);

export function getMunicipalNationalityPopulation(municipalityId: string) {
  return MUNICIPALITIES_BY_ID.get(municipalityId);
}

export function getNationalityPopulationContext(
  municipalityId: string,
  province: string,
  region: Region,
) {
  return {
    municipality: getMunicipalNationalityPopulation(municipalityId),
    province: NATIONALITY_POPULATION_PROVINCES.find((record) => record.province === province),
    region: NATIONALITY_POPULATION_REGIONS.find((record) => record.region === region),
    community: GERMAN_SPEAKING_COMMUNITY_CODES.has(municipalityId)
      ? NATIONALITY_POPULATION_COMMUNITY
      : undefined,
    belgium: NATIONALITY_POPULATION_BELGIUM,
  };
}

export function getNationalityPopulationSeries(
  geography: NationalityPopulationGeography | undefined,
  metric: NationalityPopulationMetric,
): SeriesPoint[] {
  if (!geography) return [];
  const values = metric === "share"
    ? geography.nonBelgianShareByYear
    : geography.nonBelgianPopulationByYear;
  return NATIONALITY_POPULATION_YEARS.flatMap((year, index) => {
    const value = values[index];
    return typeof value === "number" ? [{ year, value }] : [];
  });
}

export function getNationalityPopulationLatest(
  geography: NationalityPopulationGeography | undefined,
  metric: NationalityPopulationMetric,
): SeriesPoint | undefined {
  return getNationalityPopulationSeries(geography, metric).at(-1);
}
