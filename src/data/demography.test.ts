import { describe, expect, it } from "vitest";
import { calculateAgeComposition, getAgeComposition, getBelgiumAgeComposition, getProvinceAgeComposition, getRegionalAgeComposition } from "./demography";
import { getValue } from "./indicators";
import { getMunicipalities } from "./municipalities";
import { getLayers } from "./layers";

describe("Statbel age composition", () => {
  it("calculates broad age groups and the official grey-pressure denominator", () => {
    const result = calculateAgeComposition([0,17,18,19,20,64,65,79,80,100], [1,1,1,1,1,1,1,1,1,1], [0,0,0,0,0,0,0,0,0,0]);
    expect(result.totalPopulation).toBe(10);
    expect(result.under18).toBe(2);
    expect(result.under18Share).toBe(20);
    expect(result.age18to64).toBe(4);
    expect(result.age18to64Share).toBe(40);
    expect(result.age65plus).toBe(4);
    expect(result.age65plusShare).toBe(40);
    expect(result.age80plus).toBe(2);
    expect(result.age80plusShare).toBe(20);
    expect(result.age20to64).toBe(2);
    expect(result.greyPressure).toBe(200);
  });

  it("reconciles every municipal age total to the official 2026 population series", () => {
    const municipalities = getMunicipalities();
    expect(municipalities).toHaveLength(565);
    for (const municipality of municipalities) {
      expect(getAgeComposition(municipality.id)?.totalPopulation).toBe(getValue(municipality.id, "population", 2026));
    }
  });

  it("provides complete age aggregates for all ten provinces", () => {
    const provinces = [...new Set(getMunicipalities()
      .filter((municipality) => municipality.region !== "Brussel")
      .map((municipality) => municipality.province))];
    expect(provinces).toHaveLength(10);
    expect(getRegionalAgeComposition("Brussel")?.totalPopulation).toBeGreaterThan(0);
    for (const province of provinces) {
      expect(getProvinceAgeComposition(province)?.totalPopulation).toBeGreaterThan(0);
    }
    const provincialTotal = provinces.reduce(
      (sum, province) => sum + (getProvinceAgeComposition(province)?.totalPopulation ?? 0), 0,
    );
    expect(provincialTotal + (getRegionalAgeComposition("Brussel")?.totalPopulation ?? 0))
      .toBe(getBelgiumAgeComposition()?.totalPopulation);
  });

  it("provides complete age aggregates for all three regions and reconciles them to Belgium", () => {
    const regional = (["Vlaanderen", "Wallonië", "Brussel"] as const).map(getRegionalAgeComposition);
    const belgium = getBelgiumAgeComposition();
    expect(regional.every((value) => value !== undefined)).toBe(true);
    expect(belgium).toBeDefined();
    for (const key of ["totalPopulation", "under18", "age18to64", "age20to64", "age65plus", "age80plus"] as const) {
      expect(regional.reduce((sum, value) => sum + (value?.[key] ?? 0), 0)).toBe(belgium?.[key]);
    }
  });

  it("recalculates regional percentages and ratios from aggregate counts", () => {
    const region = getRegionalAgeComposition("Vlaanderen");
    expect(region?.under18Share).toBe(Math.round(((region?.under18 ?? 0) / (region?.totalPopulation ?? 1)) * 1000) / 10);
    expect(region?.greyPressure).toBe(Math.round(((region?.age65plus ?? 0) / (region?.age20to64 ?? 1)) * 1000) / 10);
  });

  it("rejects incomplete Statbel age arrays", () => {
    expect(() => calculateAgeComposition([0, 1], [1], [1, 1])).toThrow("Statbel age codes and sex-specific counts must have matching lengths.");
  });

  it("does not add or remove any map layers for profile-only age statistics", () => {
    expect(getLayers().map((layer) => layer.id)).toEqual([
      "municipalities", "population", "density", "medianAge", "income", "adiPovertyRisk", "activeVatEnterprises",
      "unemployment", "netCommutingBalance", "localWorkplaceShare", "dwellingStock", "apartmentShare",
      "carsPer1000", "householdsWithoutCarPct", "rail", "transitStops", "elections", "electionsEuropean", "electionsRegional",
    ]);
  });
});
