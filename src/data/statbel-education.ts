import generated from "./generated/statbel-education-2011-2025.json";
import type { Region } from "./types";

export interface StatbelEducationAttainmentPoint {
  year: number;
  low: number;
  medium: number;
  high: number;
  unknown: number;
  total: number;
  knownTotal: number;
  lowShare: number;
  mediumShare: number;
  highShare: number;
  unknownShare: number;
}

export interface StatbelEducationMunicipality {
  id: string;
  name: string;
  province?: string;
  region: string;
  values: StatbelEducationAttainmentPoint[];
}

export interface StatbelEducationGeography {
  name: string;
  region: string;
  values: StatbelEducationAttainmentPoint[];
}

const MUNICIPALITIES = new Map(
  generated.attainment.municipalities.map((item) => [item.id, item] as const),
);
const PROVINCES = generated.attainment.provinces;
const REGIONS = generated.attainment.regions;

const REGION_LABELS: Record<Region, string> = {
  Vlaanderen: "Vlaanderen",
  Wallonië: "Wallonië",
  Brussel: "Brussel",
};

export const STATBEL_EDUCATION_METADATA = generated.metadata;
export const STATBEL_EDUCATION_REGIONAL_METADATA = generated.regionalIndicators;

function clonePoints<T extends { values: StatbelEducationAttainmentPoint[] }>(source: T): T {
  return {
    ...source,
    values: source.values.map((point) => ({ ...point })),
  };
}

export function getStatbelEducationMunicipality(
  municipalityId: string,
): StatbelEducationMunicipality | undefined {
  const record = MUNICIPALITIES.get(String(municipalityId).padStart(5, "0"));
  return record ? clonePoints(record) : undefined;
}

export function getStatbelEducationContext(
  municipalityId: string,
  provinceName: string | undefined,
  region: Region,
) {
  const regionName = REGION_LABELS[region];
  const province = provinceName
    ? PROVINCES.find((item) => item.name === provinceName)
    : undefined;
  const regional = REGIONS.find((item) => item.name === regionName);

  if (!regional) throw new Error(`Missing Statbel education region: ${regionName}`);

  return {
    municipality: getStatbelEducationMunicipality(municipalityId),
    province: province ? clonePoints(province) : undefined,
    region: clonePoints(regional),
  };
}

export function getStatbelNeetSeries(region: Region) {
  const regionName = REGION_LABELS[region];
  const regional = generated.regionalIndicators.neet15to29.regions.find(
    (item) => item.name === regionName,
  );
  return (regional?.values ?? [])
    .filter((point) => point.year >= 2021)
    .map((point) => ({ ...point }));
}

export function getStatbelLifelongLearningSeries(region: Region) {
  const regionName = REGION_LABELS[region];
  const regional = generated.regionalIndicators.lifelongLearning12Months.regions.find(
    (item) => item.name === regionName,
  );
  // Statbel flags a methodology break in 2024; expose only the comparable
  // post-break observations rather than joining the two series.
  return (regional?.values ?? [])
    .filter((point) => point.year >= 2024)
    .map((point) => ({ ...point }));
}
