import { describe, expect, it } from "vitest";

import { getMunicipalities } from "./municipalities";
import { getPopulation } from "./indicators";
import {
  VEHICLE_FLEET_CATEGORIES,
  VEHICLE_FLEET_LATEST_YEAR,
  VEHICLE_FLEET_YEARS,
  getPassengerCarsPer1000Series,
  getVehicleFleetMunicipalSummary,
  getVehicleFleetNationalTotals,
  getVehicleFleetNationalUnknownPassengerCars,
} from "./vehicle-fleet";

describe("Statbel municipal vehicle fleet", () => {
  it("covers the 565 current municipalities for every year from 2016 to 2026", () => {
    expect(VEHICLE_FLEET_YEARS).toEqual([2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]);
    expect(VEHICLE_FLEET_LATEST_YEAR).toBe(2026);
    const municipalities = getMunicipalities();
    expect(municipalities).toHaveLength(565);

    for (const year of VEHICLE_FLEET_YEARS) {
      for (const municipality of municipalities) {
        expect(getVehicleFleetMunicipalSummary(municipality.id, year)).toBeDefined();
      }
    }
  });

  it("exports only the six consistently published municipal vehicle categories", () => {
    expect(Object.keys(VEHICLE_FLEET_CATEGORIES).sort()).toEqual([
      "agriculturalTractors",
      "goodsVehicles",
      "motorcycles",
      "passengerCars",
      "specialVehicles",
      "trailers",
    ]);
    expect(getVehicleFleetMunicipalSummary("99999", 2026)).toBeUndefined();
    expect(getVehicleFleetMunicipalSummary("11001", 2027)).toBeUndefined();
  });

  it("reconciles all included municipal categories with the national totals plus the explicit unknown row", () => {
    for (const year of VEHICLE_FLEET_YEARS) {
      const national = getVehicleFleetNationalTotals(year);
      expect(national).toBeDefined();
      for (const category of Object.keys(VEHICLE_FLEET_CATEGORIES) as (keyof typeof VEHICLE_FLEET_CATEGORIES)[]) {
        expect(national?.reconciledSums[category]).toBe(national?.officialTotals[category]);
        expect(national?.differences[category]).toBe(0);
      }
    }
  });

  it("calculates passenger cars per 1,000 residents using the 1 January population", () => {
    const municipalityId = "11001";
    const year = 2026;
    const summary = getVehicleFleetMunicipalSummary(municipalityId, year);
    const population = getPopulation(municipalityId)?.populationByYear[year - 1992];

    expect(summary).toBeDefined();
    expect(population).toBeGreaterThan(0);
    expect(summary?.passengerCarsPer1000).toBeCloseTo(
      ((summary?.passengerCars ?? 0) / (population ?? 1)) * 1000,
      8,
    );
  });

  it("keeps the unassigned registration count separate from municipalities", () => {
    expect(getVehicleFleetNationalUnknownPassengerCars(2026)).toBe(12210);
  });

  it("provides an 11-year per-capita series for each municipality", () => {
    const series = getPassengerCarsPer1000Series("11001");
    expect(series).toHaveLength(11);
    expect(series[0].year).toBe(2016);
    expect(series[series.length - 1].year).toBe(2026);
    expect(series.every((point) => Number.isFinite(point.value))).toBe(true);
  });
});
