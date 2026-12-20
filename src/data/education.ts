import generated from "./generated/statbel-education-2011-2025.json";
import type { Region } from "./types";

export type RegionalEducationIndicatorId =
  | "earlySchoolLeavers"
  | "neet15to29"
  | "lifelongLearning12Months";

export interface EducationAttainmentPoint {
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
  value: number;
}

export interface EducationAttainmentGeography {
  id: string;
  name: string;
  level: "municipality" | "province" | "region" | "belgium";
  region?: Region;
  province?: string;
  values: EducationAttainmentPoint[];
}

export const EDUCATION_ATTAINMENT_METADATA = generated.metadata;
export const EDUCATION_ATTAINMENT_YEARS = generated.attainment.years;
export const EDUCATION_ATTAINMENT_LATEST_YEAR = generated.metadata.latestAttainmentYear;

function clonePoints(
  points: (typeof generated.attainment.municipalities)[number]["values"],
): EducationAttainmentPoint[] {
  return points.map((point) => ({ ...point, value: point.highShare }));
}

export const EDUCATION_ATTAINMENT_MUNICIPALITIES: EducationAttainmentGeography[] =
  generated.attainment.municipalities.map((item) => ({
    id: item.id,
    name: item.name,
    level: "municipality",
    province: item.province ?? undefined,
    region: item.region as Region,
    values: clonePoints(item.values),
  }));

export const EDUCATION_ATTAINMENT_PROVINCES: EducationAttainmentGeography[] =
  generated.attainment.provinces.map((item) => ({
    id: item.name,
    name: item.name,
    level: "province",
    province: item.name,
    region: item.region as Region,
    values: clonePoints(item.values),
  }));

export const EDUCATION_ATTAINMENT_REGIONS: EducationAttainmentGeography[] =
  generated.attainment.regions.map((item) => ({
    id: item.name,
    name: item.name,
    level: "region",
    region: item.name as Region,
    values: clonePoints(item.values),
  }));

export const EDUCATION_ATTAINMENT_BELGIUM: EducationAttainmentGeography = {
  id: "BE",
  name: "België",
  level: "belgium",
  values: clonePoints(generated.attainment.belgium),
};

const municipalityById = new Map(
  EDUCATION_ATTAINMENT_MUNICIPALITIES.map((item) => [item.id, item]),
);
const provinceByName = new Map(
  EDUCATION_ATTAINMENT_PROVINCES.map((item) => [item.name, item]),
);
const regionByName = new Map(
  EDUCATION_ATTAINMENT_REGIONS.map((item) => [item.name, item]),
);

export function getEducationAttainmentContext(municipalityId: string | number) {
  const id = String(municipalityId).padStart(5, "0");
  const municipality = municipalityById.get(id);
  if (!municipality?.region) return undefined;
  const region = regionByName.get(municipality.region);
  if (!region) return undefined;
  return {
    municipality,
    province: municipality.province ? provinceByName.get(municipality.province) : undefined,
    region,
  };
}

export function getEducationAttainmentSeries(
  geography: EducationAttainmentGeography,
): EducationAttainmentPoint[] {
  return geography.values.map((point) => ({ ...point }));
}

export function getEducationAttainmentLatest(
  geography: EducationAttainmentGeography,
): EducationAttainmentPoint | undefined {
  return getEducationAttainmentSeries(geography).at(-1);
}

export const REGIONAL_EDUCATION_INDICATORS = {
  earlySchoolLeavers: {
    id: "earlySchoolLeavers",
    label: "Vroegtijdige schoolverlaters",
    ageRange: "18–24 jaar",
    latestRegionalYear: generated.regionalIndicators.earlySchoolLeavers.latestRegionalYear,
    definition: generated.regionalIndicators.earlySchoolLeavers.definition,
    breakYears: generated.regionalIndicators.earlySchoolLeavers.breakYears,
    sourcePage: generated.regionalIndicators.earlySchoolLeavers.sourcePage,
    sourceUrl: generated.regionalIndicators.earlySchoolLeavers.sourceUrl,
  },
  neet15to29: {
    id: "neet15to29",
    label: "NEET-jongeren",
    ageRange: "15–29 jaar",
    latestRegionalYear: generated.regionalIndicators.neet15to29.latestRegionalYear,
    definition: generated.regionalIndicators.neet15to29.definition,
    breakYears: generated.regionalIndicators.neet15to29.breakYears,
    sourcePage: generated.regionalIndicators.neet15to29.sourcePage,
    sourceUrl: generated.regionalIndicators.neet15to29.sourceUrl,
  },
  lifelongLearning12Months: {
    id: "lifelongLearning12Months",
    label: "Levenslang leren",
    ageRange: "25–64 jaar",
    latestRegionalYear: generated.regionalIndicators.lifelongLearning12Months.latestRegionalYear,
    definition: generated.regionalIndicators.lifelongLearning12Months.definition,
    breakYears: generated.regionalIndicators.lifelongLearning12Months.breakYears,
    sourcePage: generated.regionalIndicators.lifelongLearning12Months.sourcePage,
    sourceUrl: generated.regionalIndicators.lifelongLearning12Months.sourceUrl,
  },
} as const;

export function getRegionalEducationIndicatorSeries(
  id: RegionalEducationIndicatorId,
  region: Region,
): { year: number; value: number }[] {
  const indicator = generated.regionalIndicators[id];
  const geography = indicator.regions.find((item) => item.name === region);
  return (geography?.values ?? [])
    .filter((point): point is { year: number; value: number } => point.value !== null)
    .map((point) => ({ ...point }));
}

export function getRegionalEducationIndicatorLatest(
  id: RegionalEducationIndicatorId,
  region: Region,
): { year: number; value: number } | undefined {
  return getRegionalEducationIndicatorSeries(id, region).at(-1);
}
