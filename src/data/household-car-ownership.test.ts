import { describe, expect, it } from "vitest";

import {
  HOUSEHOLD_CAR_OWNERSHIP_LATEST_YEAR,
  HOUSEHOLD_CAR_OWNERSHIP_METADATA,
  HOUSEHOLD_CAR_OWNERSHIP_TYPES,
  HOUSEHOLD_CAR_OWNERSHIP_YEARS,
  getHouseholdCarOwnershipMunicipalSummary,
  getHouseholdCarOwnershipSeries,
  getMunicipalities,
} from "@/data";

describe("Statbel household car ownership", () => {
  it("covers all current municipalities and all published years", () => {
    expect(HOUSEHOLD_CAR_OWNERSHIP_YEARS).toEqual(
      Array.from({ length: 9 }, (_, index) => 2017 + index),
    );
    expect(HOUSEHOLD_CAR_OWNERSHIP_LATEST_YEAR).toBe(2025);
    expect(getMunicipalities()).toHaveLength(565);

    for (const municipality of getMunicipalities()) {
      for (const year of HOUSEHOLD_CAR_OWNERSHIP_YEARS) {
        expect(getHouseholdCarOwnershipMunicipalSummary(municipality.id, year)).toBeDefined();
      }
      expect(getHouseholdCarOwnershipSeries(municipality.id, "householdsWithoutCarPct").map((point) => point.year))
        .toEqual(HOUSEHOLD_CAR_OWNERSHIP_YEARS);
      expect(getHouseholdCarOwnershipSeries(municipality.id, "carsPerHousehold").map((point) => point.year))
        .toEqual(HOUSEHOLD_CAR_OWNERSHIP_YEARS);
    }
  });

  it("keeps municipal totals and derived measures internally consistent", () => {
    for (const municipality of getMunicipalities()) {
      for (const year of HOUSEHOLD_CAR_OWNERSHIP_YEARS) {
        const summary = getHouseholdCarOwnershipMunicipalSummary(municipality.id, year);
        expect(summary).toBeDefined();
        if (!summary) continue;

        expect(summary.totalHouseholds).toBeGreaterThan(0);
        expect(summary.totalCars).toBeGreaterThanOrEqual(0);
        expect(summary.householdsWithoutCar).toBeGreaterThanOrEqual(0);
        expect(summary.householdsWithoutCar).toBeLessThanOrEqual(summary.totalHouseholds);
        expect(summary.householdsWithoutCarPct).toBeCloseTo(
          (summary.householdsWithoutCar / summary.totalHouseholds) * 100,
          3,
        );
        expect(summary.carsPerHousehold).toBeCloseTo(
          summary.totalCars / summary.totalHouseholds,
          3,
        );
        expect(Object.keys(summary.byHouseholdType)).toHaveLength(HOUSEHOLD_CAR_OWNERSHIP_TYPES.length);
        for (const type of HOUSEHOLD_CAR_OWNERSHIP_TYPES) {
          const breakdown = summary.byHouseholdType[type.id];
          expect(breakdown).toBeDefined();
          if (breakdown?.householdsWithoutCarPct !== null) {
            expect(breakdown?.householdsWithoutCarPct).toBeGreaterThanOrEqual(0);
            expect(breakdown?.householdsWithoutCarPct).toBeLessThanOrEqual(100);
          }
          if (breakdown?.carsPerHousehold !== null) {
            expect(breakdown?.carsPerHousehold).toBeGreaterThanOrEqual(0);
          }
        }
      }
    }
  });

  it("documents the experimental DataLab source and company-car limitation", () => {
    expect(HOUSEHOLD_CAR_OWNERSHIP_METADATA.sourcePageUrl).toContain("statbel.fgov.be");
    expect(HOUSEHOLD_CAR_OWNERSHIP_METADATA.methodologyNote.toLowerCase()).toContain("experimentele");
    expect(HOUSEHOLD_CAR_OWNERSHIP_METADATA.methodologyNote).toContain("150.000");
    expect(HOUSEHOLD_CAR_OWNERSHIP_METADATA.interpretationNote).toContain("bedrijfswagens");
  });
});
