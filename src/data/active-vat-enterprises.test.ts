import { describe, expect, it } from "vitest";

import {
  ACTIVE_VAT_ENTERPRISES_AGGREGATES,
  ACTIVE_VAT_ENTERPRISES_METADATA,
  getActiveVatEnterpriseCount,
  getActiveVatEnterpriseValues,
  getMunicipalities,
  getIndicatorYears,
  getValue,
} from "@/data";

describe("Statbel active VAT-registered enterprises, 2025", () => {
  it("covers every current municipality exactly once with valid non-negative counts", () => {
    const values = getActiveVatEnterpriseValues();
    const municipalities = getMunicipalities();
    expect(Object.keys(values).sort()).toEqual(municipalities.map((item) => item.id).sort());
    expect(Object.values(values).every((value) => Number.isInteger(value) && value >= 0)).toBe(true);
    expect(Object.keys(values)).toHaveLength(565);
  });

  it("reconciles all municipal values to the directly published regional totals", () => {
    const municipalities = getMunicipalities();
    for (const [region, published] of Object.entries(ACTIVE_VAT_ENTERPRISES_AGGREGATES.regions)) {
      const municipalSum = municipalities
        .filter((municipality) => municipality.region === region)
        .reduce((sum, municipality) => sum + (getActiveVatEnterpriseCount(municipality.id) ?? 0), 0);
      expect(municipalSum).toBe(published);
    }
    expect(ACTIVE_VAT_ENTERPRISES_AGGREGATES.belgium).toBe(1_202_139);
    expect(ACTIVE_VAT_ENTERPRISES_AGGREGATES.municipalAndRegionalCoverageTotal).toBe(1_185_302);
    expect(ACTIVE_VAT_ENTERPRISES_AGGREGATES.outsideMunicipalAndRegionalCoverage).toBe(16_837);
  });

  it("preserves known municipality reference values and the 2025 snapshot semantics", () => {
    expect(getActiveVatEnterpriseCount("11002")).toBe(58_084);
    expect(getActiveVatEnterpriseCount("73028")).toBe(23);
    expect(ACTIVE_VAT_ENTERPRISES_METADATA.year).toBe(2025);
    expect(ACTIVE_VAT_ENTERPRISES_METADATA.referenceDate).toBe("2025-12-31");
    expect(ACTIVE_VAT_ENTERPRISES_METADATA.classificationNote).toContain("momentopname");
    expect(getIndicatorYears("activeVatEnterprises")).toEqual([2025]);
    expect(getValue("11002", "activeVatEnterprises", 2025)).toBe(58_084);
  });
});
