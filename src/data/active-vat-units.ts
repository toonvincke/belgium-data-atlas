import generated from "./generated/statbel-active-vat-units-2008-2024.json";
import { getPopulation } from "./indicators";
import { getMunicipalities } from "./municipalities";
import type { Region, SeriesPoint } from "./types";

export interface ActiveVatValue {
  year: number;
  activeUnits: number;
}

export interface ActiveVatGeography {
  id: string;
  name: string;
  level: "municipality" | "province" | "region";
  region: Region;
  province?: string;
  values: ActiveVatValue[];
}

export interface ActiveVatPoint extends SeriesPoint {
  activeUnits: number;
  per1000Residents: number;
}

const MUNICIPALITIES = generated.municipalities;
const BY_MUNICIPALITY = new Map(MUNICIPALITIES.map((row) => [row.id, row] as const));
const PROVINCES = new Map(generated.provinces.map((row) => [row.name, row] as const));
const REGIONS = new Map(generated.regions.map((row) => [row.name, row] as const));

export const ACTIVE_VAT_METADATA = generated.metadata;
export const ACTIVE_VAT_YEARS = [...generated.metadata.years];
export const ACTIVE_VAT_LATEST_YEAR = generated.metadata.latestMunicipalYear;
export const ACTIVE_VAT_BELGIUM = generated.belgium;
export const ACTIVE_VAT_VALIDATION = generated.validation;

function geography(
  id: string,
  name: string,
  level: ActiveVatGeography["level"],
  region: Region,
  values: ActiveVatValue[],
  province?: string,
): ActiveVatGeography {
  return {
    id,
    name,
    level,
    region,
    ...(province ? { province } : {}),
    values: values.map((point) => ({ ...point })),
  };
}

export function getActiveVatContext(municipalityId: string) {
  const municipality = BY_MUNICIPALITY.get(municipalityId);
  if (!municipality) return undefined;

  const region = REGIONS.get(municipality.region);
  if (!region) return undefined;

  const province = municipality.region === "Brussel"
    ? undefined
    : PROVINCES.get(municipality.province);

  return {
    municipality: geography(
      municipality.id,
      municipality.name,
      "municipality",
      municipality.region,
      municipality.values,
      municipality.province,
    ),
    province: province
      ? geography(province.name, province.name, "province", municipality.region, province.values, province.name)
      : undefined,
    region: geography(region.name, region.name, "region", municipality.region, region.values),
  };
}

function populationFor(geography: ActiveVatGeography, year: number): number {
  const populationIndex = year - 1992;
  if (geography.level === "municipality") {
    return getPopulation(geography.id)?.populationByYear[populationIndex] ?? 0;
  }

  const members = getMunicipalities().filter((municipality) => {
    if (geography.level === "region") return municipality.region === geography.region;
    return municipality.region !== "Brussel" && municipality.province === geography.name;
  });

  return members.reduce(
    (total, municipality) => total + (getPopulation(municipality.id)?.populationByYear[populationIndex] ?? 0),
    0,
  );
}

/** Calculate rates only after aggregating both the enterprise count and population denominator. */
export function getActiveVatSeries(geography: ActiveVatGeography): ActiveVatPoint[] {
  return geography.values.map(({ year, activeUnits }) => {
    const population = populationFor(geography, year);
    const per1000Residents = population > 0
      ? Math.round((activeUnits / population) * 10000) / 10
      : 0;
    return {
      year,
      value: activeUnits,
      activeUnits,
      per1000Residents,
    };
  });
}

export function getActiveVatRateSeries(geography: ActiveVatGeography): SeriesPoint[] {
  return getActiveVatSeries(geography).map(({ year, per1000Residents }) => ({
    year,
    value: per1000Residents,
  }));
}

export function getActiveVatLatest(geography: ActiveVatGeography): ActiveVatPoint | undefined {
  return getActiveVatSeries(geography).at(-1);
}

export const ACTIVE_VAT_PROVINCES = generated.provinces.map((province) => {
  const region = province.region as Region;
  return geography(province.name, province.name, "province", region, province.values, province.name);
});

export const ACTIVE_VAT_REGIONS = generated.regions.map((region) =>
  geography(region.name, region.name, "region", region.name as Region, region.values),
);
