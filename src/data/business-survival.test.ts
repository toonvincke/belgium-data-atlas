import { describe, expect, it } from "vitest";

import {
  BUSINESS_SURVIVAL_HORIZONS,
  BUSINESS_SURVIVAL_PROVINCES,
  BUSINESS_SURVIVAL_REGIONS,
  getBusinessSurvivalContext,
  getBusinessSurvivalLatest,
  getBusinessSurvivalSeries,
  getLayers,
} from "@/data";

describe("Statbel VAT-registered enterprise survival", () => {
  it("contains complete one-year and five-year cohort series for every published province and region", () => {
    expect(BUSINESS_SURVIVAL_REGIONS).toHaveLength(3);
    expect(BUSINESS_SURVIVAL_PROVINCES).toHaveLength(10);

    for (const geography of [...BUSINESS_SURVIVAL_REGIONS, ...BUSINESS_SURVIVAL_PROVINCES]) {
      const oneYear = getBusinessSurvivalSeries("oneYear", geography);
      const fiveYear = getBusinessSurvivalSeries("fiveYear", geography);
      expect(oneYear.map((point) => point.year)).toEqual(Array.from({ length: 17 }, (_, i) => 2008 + i));
      expect(fiveYear.map((point) => point.year)).toEqual(Array.from({ length: 13 }, (_, i) => 2008 + i));
      for (const point of [...oneYear, ...fiveYear]) {
        expect(Number.isFinite(point.value)).toBe(true);
        expect(point.value).toBeGreaterThanOrEqual(0);
        expect(point.value).toBeLessThanOrEqual(100);
        expect(point.firstRegistrations).toBeGreaterThan(0);
        expect(point.survivors).toBeGreaterThanOrEqual(0);
        expect(point.survivors).toBeLessThanOrEqual(point.firstRegistrations);
      }
    }
  });

  it("maps municipality provinces to the correct province and region context", () => {
    const antwerp = getBusinessSurvivalContext("Antwerpen", "Vlaanderen");
    expect(antwerp.province?.name).toBe("Antwerpen");
    expect(antwerp.region.name).toBe("Vlaanderen");

    const brussels = getBusinessSurvivalContext("Brussels Hoofdstedelijk Gewest", "Brussel");
    expect(brussels.province).toBeUndefined();
    expect(brussels.region.name).toBe("Brussel");
  });

  it("reproduces Statbel's published regional survival-rate reference values within rounding tolerance", () => {
    const flanders = getBusinessSurvivalContext("Antwerpen", "Vlaanderen").region;
    const wallonia = getBusinessSurvivalContext("Henegouwen", "Wallonië").region;
    const brussels = getBusinessSurvivalContext(undefined, "Brussel").region;

    expect(Math.abs((getBusinessSurvivalLatest("oneYear", flanders)?.value ?? 0) - 88.4)).toBeLessThanOrEqual(0.2);
    expect(Math.abs((getBusinessSurvivalLatest("oneYear", wallonia)?.value ?? 0) - 89.9)).toBeLessThanOrEqual(0.2);
    expect(Math.abs((getBusinessSurvivalLatest("oneYear", brussels)?.value ?? 0) - 87.0)).toBeLessThanOrEqual(0.2);

    expect(Math.abs((getBusinessSurvivalLatest("fiveYear", flanders)?.value ?? 0) - 60.0)).toBeLessThanOrEqual(0.2);
    expect(Math.abs((getBusinessSurvivalLatest("fiveYear", wallonia)?.value ?? 0) - 64.1)).toBeLessThanOrEqual(0.2);
    expect(Math.abs((getBusinessSurvivalLatest("fiveYear", brussels)?.value ?? 0) - 60.7)).toBeLessThanOrEqual(0.2);
  });

  it("keeps survival rates as province/region context rather than municipal map layers", () => {
    const layerIds = getLayers().map((layer) => layer.id);
    expect(layerIds).not.toContain("businessSurvival");
    expect(layerIds).not.toContain("oneYear");
    expect(layerIds).not.toContain("fiveYear");
    expect(BUSINESS_SURVIVAL_HORIZONS.map((horizon) => horizon.latestCohortYear)).toEqual([2024, 2020]);
  });
});
