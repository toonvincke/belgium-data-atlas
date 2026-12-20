import generated from "./generated/statbel-nationality-acquisitions-1992-2025.json";
import type { Region, SeriesPoint } from "./types";

export type NationalityAcquisitionGeography = {
  id: string;
  name: string;
  values: number[];
  province?: string;
  region?: string;
};

export const NATIONALITY_ACQUISITION_METADATA = generated.metadata;
export const NATIONALITY_ACQUISITION_YEARS = generated.years;
export const NATIONALITY_ACQUISITION_MUNICIPALITIES = generated.municipalities;
export const NATIONALITY_ACQUISITION_PROVINCES = generated.provinces;
export const NATIONALITY_ACQUISITION_REGIONS = generated.regions;
export const NATIONALITY_ACQUISITION_BELGIUM = generated.belgium;

const MUNICIPALITIES_BY_ID = new Map(
  NATIONALITY_ACQUISITION_MUNICIPALITIES.map((record) => [record.id, record] as const),
);

export function getMunicipalNationalityAcquisitions(municipalityId: string) {
  return MUNICIPALITIES_BY_ID.get(municipalityId);
}

export function getNationalityAcquisitionContext(
  municipalityId: string,
  province: string,
  region: Region,
) {
  return {
    municipality: getMunicipalNationalityAcquisitions(municipalityId),
    province: NATIONALITY_ACQUISITION_PROVINCES.find((record) => record.province === province),
    region: NATIONALITY_ACQUISITION_REGIONS.find((record) => record.region === region),
    belgium: NATIONALITY_ACQUISITION_BELGIUM,
  };
}

export function getNationalityAcquisitionSeries(
  geography: NationalityAcquisitionGeography | undefined,
): SeriesPoint[] {
  if (!geography) return [];
  return NATIONALITY_ACQUISITION_YEARS.flatMap((year, index) => {
    const value = geography.values[index];
    return typeof value === "number" ? [{ year, value }] : [];
  });
}

export function getNationalityAcquisitionLatest(
  geography: NationalityAcquisitionGeography | undefined,
): SeriesPoint | undefined {
  return getNationalityAcquisitionSeries(geography).at(-1);
}
