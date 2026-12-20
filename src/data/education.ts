import generated from "./generated/eurostat-education.json";
import type { Region } from "./types";

export interface EducationPoint {
  year: number;
  value: number;
  flag?: string;
}

export type AttainmentLevel = "low" | "medium" | "high";
export type EducationLevelKey =
  | "prePrimaryToTertiary"
  | "primary"
  | "lowerSecondary"
  | "upperSecondary"
  | "postSecondaryNonTertiary"
  | "shortCycleTertiary"
  | "bachelor"
  | "master"
  | "doctoral";
export type EducationAgeBand =
  | "under3"
  | "age3to5"
  | "age6to11"
  | "age12to14"
  | "age15to17"
  | "age18to24"
  | "age25to39"
  | "age40plus"
  | "unknown";
export type EducationOrientationKey =
  | "lowerSecondaryGeneral"
  | "lowerSecondaryVocational"
  | "upperSecondaryGeneral"
  | "upperSecondaryVocational"
  | "postSecondaryGeneral"
  | "postSecondaryVocational"
  | "shortCycleTertiaryGeneral"
  | "shortCycleTertiaryVocational";
export type EducationParticipationAgeKey = "age4" | "age15to24" | "age17" | "age20to24";
export type EducationParticipationLevelKey = "prePrimaryToTertiary" | "primaryLowerSecondary" | "tertiary";

export interface EducationGeography {
  id: string;
  name: string;
  level: "region" | "province";
  regionCode?: string;
  attainment: Record<AttainmentLevel, EducationPoint[]>;
  earlyLeavers: EducationPoint[];
  lifelongLearning: EducationPoint[];
  enrolmentByLevel: Record<EducationLevelKey, EducationPoint[]>;
  enrolmentByAge: Record<EducationAgeBand, EducationPoint[]>;
  orientation: Record<EducationOrientationKey, EducationPoint[]>;
  participationByAge: Record<EducationParticipationAgeKey, EducationPoint[]>;
  participationByLevel: Record<EducationParticipationLevelKey, EducationPoint[]>;
  tertiaryStudentConcentration: EducationPoint[];
}

const REGIONS = generated.regions;
const PROVINCES = generated.provinces;

const REGION_CODES: Record<Region, keyof typeof REGIONS> = {
  Brussel: "BE1",
  Vlaanderen: "BE2",
  Wallonië: "BE3",
};

const PROVINCE_CODES: Record<string, keyof typeof PROVINCES> = {
  Antwerpen: "BE21",
  Limburg: "BE22",
  "Oost-Vlaanderen": "BE23",
  "West-Vlaanderen": "BE24",
  "Vlaams-Brabant": "BE25",
  "Waals-Brabant": "BE31",
  Henegouwen: "BE32",
  Luik: "BE33",
  Luxemburg: "BE34",
  Namen: "BE35",
};

export const EDUCATION_METADATA = generated.metadata;

export const EDUCATION_AGE_BANDS: { id: EducationAgeBand; label: string }[] = [
  { id: "under3", label: "Jonger dan 3 jaar" },
  { id: "age3to5", label: "3–5 jaar" },
  { id: "age6to11", label: "6–11 jaar" },
  { id: "age12to14", label: "12–14 jaar" },
  { id: "age15to17", label: "15–17 jaar" },
  { id: "age18to24", label: "18–24 jaar" },
  { id: "age25to39", label: "25–39 jaar" },
  { id: "age40plus", label: "40 jaar en ouder" },
  { id: "unknown", label: "Leeftijd onbekend" },
];

export const EDUCATION_LEVELS: { id: EducationLevelKey; label: string }[] = [
  { id: "prePrimaryToTertiary", label: "Totaal preprimair tot tertiair" },
  { id: "primary", label: "Primair onderwijs (ISCED 1)" },
  { id: "lowerSecondary", label: "Lager secundair (ISCED 2)" },
  { id: "upperSecondary", label: "Hoger secundair (ISCED 3)" },
  { id: "postSecondaryNonTertiary", label: "Post-secundair niet-tertiair (ISCED 4)" },
  { id: "shortCycleTertiary", label: "Kort-cyclisch tertiair (ISCED 5)" },
  { id: "bachelor", label: "Bachelor (ISCED 6)" },
  { id: "master", label: "Master (ISCED 7)" },
  { id: "doctoral", label: "Doctoraat (ISCED 8)" },
];

export const EDUCATION_ORIENTATION_LABELS: Record<EducationOrientationKey, string> = {
  lowerSecondaryGeneral: "Lager secundair · algemeen",
  lowerSecondaryVocational: "Lager secundair · beroepsgericht",
  upperSecondaryGeneral: "Hoger secundair · algemeen",
  upperSecondaryVocational: "Hoger secundair · beroepsgericht",
  postSecondaryGeneral: "Post-secundair · algemeen",
  postSecondaryVocational: "Post-secundair · beroepsgericht",
  shortCycleTertiaryGeneral: "Kort-cyclisch tertiair · algemeen",
  shortCycleTertiaryVocational: "Kort-cyclisch tertiair · beroepsgericht",
};

function cloneGeography(
  source: (typeof REGIONS)[keyof typeof REGIONS] | (typeof PROVINCES)[keyof typeof PROVINCES],
): EducationGeography {
  const cloneRecord = <T extends Record<string, EducationPoint[]>>(record: T) =>
    Object.fromEntries(
      Object.entries(record).map(([key, series]) => [
        key,
        series.map((point) => ({ ...point })),
      ]),
    ) as T;

  return {
    id: source.id,
    name: source.name,
    level: source.level,
    ...("regionCode" in source ? { regionCode: source.regionCode } : {}),
    attainment: cloneRecord(source.attainment),
    earlyLeavers: source.earlyLeavers.map((point) => ({ ...point })),
    lifelongLearning: source.lifelongLearning.map((point) => ({ ...point })),
    enrolmentByLevel: cloneRecord(source.enrolmentByLevel),
    enrolmentByAge: cloneRecord(source.enrolmentByAge),
    orientation: cloneRecord(source.orientation),
    participationByAge: cloneRecord(source.participationByAge),
    participationByLevel: cloneRecord(source.participationByLevel),
    tertiaryStudentConcentration: source.tertiaryStudentConcentration.map((point) => ({ ...point })),
  };
}

export function getEducationContext(provinceName: string | undefined, region: Region) {
  const regionCode = REGION_CODES[region];
  const provinceCode = provinceName ? PROVINCE_CODES[provinceName] : undefined;
  return {
    region: cloneGeography(REGIONS[regionCode]),
    province: provinceCode ? cloneGeography(PROVINCES[provinceCode]) : undefined,
  };
}

export function getEducationLatest(series: EducationPoint[]): EducationPoint | undefined {
  return series.at(-1);
}

export function getEducationSeriesWithRegionFallback(
  provinceSeries: EducationPoint[],
  regionSeries: EducationPoint[],
  minimumProvinceObservations = 5,
): { series: EducationPoint[]; geography: "province" | "region" } {
  if (provinceSeries.length >= minimumProvinceObservations) {
    return { series: provinceSeries, geography: "province" };
  }
  return { series: regionSeries, geography: "region" };
}

export const EDUCATION_REGIONS = Object.values(REGIONS).map(cloneGeography);
export const EDUCATION_PROVINCES = Object.values(PROVINCES).map(cloneGeography);
