import { describe, expect, it } from "vitest";
import {
  getBelgiumHouseholdComposition,
  getHouseholdComposition,
  getProvinceHouseholdComposition,
  getRegionalHouseholdComposition,
} from "./households";
import { getMunicipalities } from "./municipalities";
import { getLayers } from "./layers";

const COUNT_FIELDS = [
  "totalHouseholds", "privateHouseholds", "singlePerson",
  "marriedCouplesWithoutChildren", "marriedCouplesWithChildren",
  "unmarriedCouplesWithoutChildren", "unmarriedCouplesWithChildren",
  "singleParent", "otherPrivate", "collectiveHouseholds",
] as const;

describe("Statbel household data", () => {
  it("covers all 565 current municipalities", () => {
    const municipalities = getMunicipalities();
    expect(municipalities).toHaveLength(565);
    for (const municipality of municipalities) {
      expect(getHouseholdComposition(municipality.id)).toBeDefined();
    }
  });

  it("keeps total, private and collective household universes distinct", () => {
    for (const municipality of getMunicipalities()) {
      const row = getHouseholdComposition(municipality.id)!;
      expect(row.totalHouseholds).toBe(row.privateHouseholds + row.collectiveHouseholds);
      expect(row.privateHouseholds).toBe(
        row.singlePerson + row.marriedCouplesWithoutChildren + row.marriedCouplesWithChildren +
        row.unmarriedCouplesWithoutChildren + row.unmarriedCouplesWithChildren +
        row.singleParent + row.otherPrivate,
      );
    }
  });

  it("reconciles all municipal counts to the official Belgium aggregate", () => {
    const rows = getMunicipalities().map((m) => getHouseholdComposition(m.id)!);
    const belgium = getBelgiumHouseholdComposition();
    for (const field of COUNT_FIELDS) {
      expect(rows.reduce((sum, row) => sum + row[field], 0)).toBe(belgium[field]);
    }
  });

  it("reconciles all ten official provincial aggregates", () => {
    const provinces = [...new Set(getMunicipalities().filter((m) => m.region !== "Brussel").map((m) => m.province))];
    expect(provinces).toHaveLength(10);
    for (const province of provinces) {
      const rows = getMunicipalities().filter((m) => m.province === province);
      const aggregate = getProvinceHouseholdComposition(province);
      expect(aggregate).toBeDefined();
      for (const field of COUNT_FIELDS) {
        expect(rows.reduce((sum, m) => sum + getHouseholdComposition(m.id)![field], 0)).toBe(aggregate?.[field]);
      }
    }
  });

  it("reconciles all three official regional aggregates to Belgium", () => {
    const regions = ["Vlaanderen", "Wallonië", "Brussel"] as const;
    const belgium = getBelgiumHouseholdComposition();
    for (const region of regions) {
      const rows = getMunicipalities().filter((m) => m.region === region);
      const aggregate = getRegionalHouseholdComposition(region);
      expect(aggregate).toBeDefined();
      for (const field of COUNT_FIELDS) {
        expect(rows.reduce((sum, m) => sum + getHouseholdComposition(m.id)![field], 0)).toBe(aggregate?.[field]);
      }
    }
    for (const field of COUNT_FIELDS) {
      expect(regions.reduce((sum, region) => sum + getRegionalHouseholdComposition(region)![field], 0)).toBe(belgium[field]);
    }
  });

  it("calculates every household-type share from private households", () => {
    const row = getHouseholdComposition(getMunicipalities()[0].id)!;
    expect(row.singlePersonShare).toBe(Math.round((row.singlePerson / row.privateHouseholds) * 1000) / 10);
    expect(row.singleParentShare).toBe(Math.round((row.singleParent / row.privateHouseholds) * 1000) / 10);
  });

  it("does not add household map layers", () => {
    expect(getLayers().map((layer) => layer.id)).toEqual([
      "municipalities", "population", "density", "medianAge", "income", "adiPovertyRisk", "activeVatEnterprises",
      "unemployment", "netCommutingBalance", "localWorkplaceShare", "dwellingStock", "apartmentShare",
      "carsPer1000", "householdsWithoutCarPct", "rail", "transitStops", "elections", "electionsEuropean", "electionsRegional",
    ]);
  });
});
