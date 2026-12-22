import vehicleFleetJson from "./generated/statbel-vehicle-fleet-2016-2026.json";
import populationData from "./generated/statbel-population-1992-2026.json";
import type { SeriesPoint } from "./types";

type Numeric = number | null;
type VehicleFleetCategory =
  | "passengerCars"
  | "goodsVehicles"
  | "agriculturalTractors"
  | "specialVehicles"
  | "motorcycles"
  | "trailers";

interface VehicleFleetMunicipalityRecord {
  name: string;
  province: string;
  region: string;
  passengerCars: Numeric;
  goodsVehicles: Numeric;
  agriculturalTractors: Numeric;
  specialVehicles: Numeric;
  motorcycles: Numeric;
  trailers: Numeric;
}

interface VehicleFleetData {
  metadata: {
    title: string;
    sourcePageUrl: string;
    sourceWorkbooks: { url: string; sha256: string; bytes: number }[];
    retrievedAt: string;
    referenceDate: string;
    populationReferenceDate: string;
    license: string;
    methodologyNote: string;
    perCapitaNote: string;
    includedCategories: Record<VehicleFleetCategory, string>;
    excludedCategories: Record<string, string>;
    unknownMunicipalityNote: string;
    validation: {
      municipalities: number;
      years: number[];
      nationalUnknownPassengerCarsByYear: Record<string, number>;
    };
  };
  years: number[];
  categories: Record<VehicleFleetCategory, string>;
  municipalityGeo: Record<string, { name: string; province: string; region: string }>;
  data: Record<string, Record<string, Omit<VehicleFleetMunicipalityRecord, "name" | "province" | "region">>>;
  national: Record<string, {
    officialTotals: Record<VehicleFleetCategory, number>;
    municipalSums: Record<VehicleFleetCategory, number>;
    unassignedMunicipality: Record<VehicleFleetCategory, number>;
    reconciledSums: Record<VehicleFleetCategory, number>;
    differences: Record<VehicleFleetCategory, number>;
  }>;
}

const vehicleFleet = vehicleFleetJson as unknown as VehicleFleetData;
const populationByMunicipality = new Map(
  populationData.municipalities.map((row) => [row.id, row] as const),
);

export type { VehicleFleetCategory };
export const VEHICLE_FLEET_YEARS = vehicleFleet.years;
export const VEHICLE_FLEET_LATEST_YEAR = Math.max(...vehicleFleet.years);
export const VEHICLE_FLEET_METADATA = vehicleFleet.metadata;
export const VEHICLE_FLEET_CATEGORIES = vehicleFleet.categories;

export interface VehicleFleetMunicipalSummary {
  municipalityId: string;
  year: number;
  passengerCars: number;
  passengerCarsPer1000: number;
  goodsVehicles: number;
  agriculturalTractors: number;
  specialVehicles: number;
  motorcycles: number;
  trailers: number;
}

function populationOnJanuaryFirst(municipalityId: string, year: number): number | undefined {
  const record = populationByMunicipality.get(municipalityId);
  const value = record?.populationByYear[year - 1992];
  return typeof value === "number" && value > 0 ? value : undefined;
}

export function getVehicleFleetMunicipalSummary(
  municipalityId: string,
  year: number,
): VehicleFleetMunicipalSummary | undefined {
  if (!vehicleFleet.years.includes(year)) return undefined;
  const values = vehicleFleet.data[municipalityId]?.[String(year)];
  const population = populationOnJanuaryFirst(municipalityId, year);
  if (!values || population === undefined) return undefined;
  const {
    passengerCars,
    goodsVehicles,
    agriculturalTractors,
    specialVehicles,
    motorcycles,
    trailers,
  } = values;
  if (
    typeof passengerCars !== "number"
    || typeof goodsVehicles !== "number"
    || typeof agriculturalTractors !== "number"
    || typeof specialVehicles !== "number"
    || typeof motorcycles !== "number"
    || typeof trailers !== "number"
  ) return undefined;

  return {
    municipalityId,
    year,
    passengerCars,
    passengerCarsPer1000: (passengerCars / population) * 1000,
    goodsVehicles,
    agriculturalTractors,
    specialVehicles,
    motorcycles,
    trailers,
  };
}

export function getPassengerCarsPer1000Series(municipalityId: string): SeriesPoint[] {
  return vehicleFleet.years.flatMap((year) => {
    const summary = getVehicleFleetMunicipalSummary(municipalityId, year);
    return summary ? [{ year, value: summary.passengerCarsPer1000 }] : [];
  });
}

export function getVehicleFleetNationalUnknownPassengerCars(year: number): number | undefined {
  const value = vehicleFleet.metadata.validation.nationalUnknownPassengerCarsByYear[String(year)];
  return typeof value === "number" ? value : undefined;
}

export function getVehicleFleetNationalTotals(year: number) {
  return vehicleFleet.national[String(year)];
}
