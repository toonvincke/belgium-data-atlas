import { describe, expect, it } from "vitest";

import {
  COMMUTING_METADATA,
  COMMUTING_REFERENCE_YEAR,
  getCommutingMunicipality,
  getCommutingSeries,
  getIndicatorYears,
  getIndicators,
  getLayers,
  getMunicipalities,
  isRealIndicator,
} from "@/data";

describe("Statbel Census 2021 commuting data", () => {
  it("covers the current 565 municipalities after the official REFNIS crosswalk", () => {
    const municipalities = getMunicipalities();
    const records = municipalities.map((municipality) =>
      getCommutingMunicipality(municipality.id),
    );

    expect(COMMUTING_METADATA.sourceMunicipalityCount).toBe(581);
    expect(COMMUTING_METADATA.municipalityCount).toBe(565);
    expect(records).toHaveLength(565);
    expect(records.every(Boolean)).toBe(true);
    expect(new Set(records.map((record) => record?.id)).size).toBe(565);
  });

  it("preserves the published matrix totals and explicit unallocated residual", () => {
    expect(COMMUTING_METADATA.matrixSum).toBe(4_781_157);
    expect(COMMUTING_METADATA.workplaceInBelgiumTotal).toBe(4_812_359);
    expect(COMMUTING_METADATA.workplaceAssignedToMunicipality).toBe(4_781_157);
    expect(COMMUTING_METADATA.workplaceNotAssignedToMunicipality).toBe(31_202);
    expect(COMMUTING_METADATA.workplaceMunicipalityCoveragePercent).toBeCloseTo(99.3516, 4);
    expect(COMMUTING_METADATA.validation.destinationTotalsReconciled).toBe(581);
    expect(COMMUTING_METADATA.validation.destinationTotalFailures).toBe(0);
    expect(COMMUTING_METADATA.validation.matrixSumPreserved).toBe(true);
  });

  it("uses the official commuting balance and local-workplace-share definitions", () => {
    for (const municipality of getMunicipalities()) {
      const record = getCommutingMunicipality(municipality.id);
      expect(record).toBeDefined();
      if (!record) continue;
      expect(record.netCommutingBalance).toBe(
        record.workersAtWorkplace - record.employedResidents,
      );
      expect(record.localWorkers).toBeLessThanOrEqual(record.workersAtWorkplace);
      expect(record.localWorkers).toBeLessThanOrEqual(record.employedResidents);
      expect(record.workplaceNotAssignedToMunicipality).toBeGreaterThanOrEqual(0);
      if (record.workersAtWorkplace > 0) {
        expect(record.shareOfWorkplaceWorkersLivingLocallyPercent).toBeCloseTo(
          record.localWorkers / record.workersAtWorkplace * 100,
          3,
        );
      }
    }
  });

  it("reproduces Statbel's published reference values on the correct boundaries", () => {
    expect(getCommutingMunicipality("21004")?.netCommutingBalance).toBe(207_842);
    expect(getCommutingMunicipality("11002")?.netCommutingBalance).toBe(67_097);
    expect(getCommutingMunicipality("24062")?.shareOfWorkplaceWorkersLivingLocallyPercent).toBeCloseTo(30.8038, 3);
  });

  it("exposes one 2021 point in profile and comparison indicators, without adding a map layer", () => {
    expect(COMMUTING_REFERENCE_YEAR).toBe(2021);
    expect(getCommutingSeries("21004", "netCommutingBalance")).toEqual([
      { year: 2021, value: 207_842 },
    ]);
    expect(getCommutingSeries("24062", "shareOfWorkplaceWorkersLivingLocallyPercent")).toEqual([
      { year: 2021, value: 30.8038 },
    ]);
    expect(getIndicatorYears("netCommutingBalance")).toEqual([2021]);
    expect(getIndicatorYears("localWorkplaceShare")).toEqual([2021]);
    expect(getIndicators().some((indicator) => indicator.id === "netCommutingBalance")).toBe(true);
    expect(getIndicators().some((indicator) => indicator.id === "localWorkplaceShare")).toBe(true);
    expect(isRealIndicator("netCommutingBalance")).toBe(true);
    expect(isRealIndicator("localWorkplaceShare")).toBe(true);
    expect(getLayers().some((layer) => String(layer.id).includes("commuting"))).toBe(false);
  });

  it("returns no values for unknown municipalities", () => {
    expect(getCommutingMunicipality("99999")).toBeUndefined();
    expect(getCommutingSeries("99999", "netCommutingBalance")).toEqual([]);
  });
});
