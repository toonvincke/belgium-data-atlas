import householdCarOwnershipJson from "./generated/statbel-household-car-ownership-2017-2025.json";
import type { SeriesPoint } from "./types";

export type HouseholdCarOwnershipIndicator = "householdsWithoutCarPct" | "carsPerHousehold";

export interface HouseholdTypeMetadata {
  id: string;
  key: string;
  label: string;
}

export interface HouseholdTypeCarOwnershipSummary {
  householdsWithoutCarPct: number | null;
  carsPerHousehold: number | null;
}

export interface HouseholdCarOwnershipMunicipalSummary {
  municipalityId: string;
  year: number;
  totalHouseholds: number;
  totalCars: number;
  householdsWithoutCar: number;
  householdsWithoutCarPct: number;
  carsPerHousehold: number;
  byHouseholdType: Record<string, HouseholdTypeCarOwnershipSummary>;
}

type CompactMunicipalYearRecord = [
  totalHouseholds: number,
  totalCars: number,
  householdsWithoutCar: number,
  householdsWithoutCarPct: number,
  carsPerHousehold: number,
  byHouseholdType: [number | null, number | null][],
];

interface HouseholdCarOwnershipData {
  metadata: {
    title: string;
    sourcePageUrl: string;
    methodologyUrl: string;
    sourceWorkbooks: { name: string; url: string; sourcePageUrl: string; sha256: string; bytes: number }[];
    referencePeriod: string;
    license: string;
    methodologyNote: string;
    interpretationNote: string;
    validation: {
      municipalities: number;
      years: number[];
      sourceMunicipalitiesByYear: Record<string, number>;
      currentMunicipalityCoverageByYear: Record<string, number>;
      historicalCodesAggregatedByYear: Record<string, number>;
      missingMunicipalCombinationsByYear: Record<string, number>;
      geographiesReconciled: number[];
      municipalToProvinceAndNationalComparisons: number;
      allGeographicTotalsReconcile: boolean;
      missingCombinationsAreZeroValidatedByProvincialTotals: boolean;
      publishedBenchmarks: Record<string, Record<string, number>>;
    };
  };
  years: number[];
  householdTypes: HouseholdTypeMetadata[];
  carCategories: ("0" | "1" | "2" | ">2")[];
  national: Record<string, {
    households: number;
    householdsWithoutCar: number;
    householdsWithoutCarPct: number;
    householdsWithAtLeastOneCarPct: number;
    totalCars: number;
    carsPerHousehold: number;
    brusselsHouseholdsWithoutCarPct: number;
  }>;
  data: Record<string, Record<string, CompactMunicipalYearRecord>>;
}

const householdCarOwnership = householdCarOwnershipJson as unknown as HouseholdCarOwnershipData;

export const HOUSEHOLD_CAR_OWNERSHIP_YEARS = householdCarOwnership.years;
export const HOUSEHOLD_CAR_OWNERSHIP_LATEST_YEAR = Math.max(...householdCarOwnership.years);
export const HOUSEHOLD_CAR_OWNERSHIP_METADATA = householdCarOwnership.metadata;
export const HOUSEHOLD_CAR_OWNERSHIP_TYPES = householdCarOwnership.householdTypes;
export const HOUSEHOLD_CAR_OWNERSHIP_CATEGORIES = householdCarOwnership.carCategories;

export function getHouseholdCarOwnershipMunicipalSummary(
  municipalityId: string,
  year: number,
): HouseholdCarOwnershipMunicipalSummary | undefined {
  if (!householdCarOwnership.years.includes(year)) return undefined;
  const record = householdCarOwnership.data[municipalityId]?.[String(year)];
  if (!record) return undefined;
  const [totalHouseholds, totalCars, householdsWithoutCar, householdsWithoutCarPct, carsPerHousehold, typeValues] = record;
  const byHouseholdType = Object.fromEntries(
    householdCarOwnership.householdTypes.map((type, index) => {
      const values = typeValues[index] ?? [null, null];
      return [type.id, {
        householdsWithoutCarPct: values[0],
        carsPerHousehold: values[1],
      }];
    }),
  );
  return {
    municipalityId,
    year,
    totalHouseholds,
    totalCars,
    householdsWithoutCar,
    householdsWithoutCarPct,
    carsPerHousehold,
    byHouseholdType,
  };
}

export function getHouseholdCarOwnershipSeries(
  municipalityId: string,
  indicator: HouseholdCarOwnershipIndicator,
): SeriesPoint[] {
  return householdCarOwnership.years.flatMap((year) => {
    const summary = getHouseholdCarOwnershipMunicipalSummary(municipalityId, year);
    const value = summary?.[indicator];
    return typeof value === "number" ? [{ year, value }] : [];
  });
}

export function getHouseholdCarOwnershipNationalSummary(year: number) {
  return householdCarOwnership.national[String(year)];
}
