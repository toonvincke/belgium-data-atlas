import { describe, expect, it } from "vitest";
import {
  FISCAL_INCOME_METADATA,
  getBelgiumIncomeAggregate,
  getFiscalIncomeContext,
  getGermanCommunityIncomeAggregate,
  getProvinceIncomeAggregate,
  getRegionalIncomeAggregate,
} from "./income-aggregates";
import { getFiscalIncome } from "./indicators";
import { getMunicipalities } from "./municipalities";
import { getLayers } from "./layers";

const ADDITIVE_FIELDS = ["residentPopulation", "totalNetTaxableIncome"] as const;

describe("Statbel fiscal-income geographic aggregates", () => {
  it("provides complete coverage for all ten provinces and three regions", () => {
    const municipalities = getMunicipalities();
    const provinces = [...new Set(municipalities.filter((m) => m.region !== "Brussel").map((m) => m.province))];
    expect(provinces).toHaveLength(10);
    for (const province of provinces) expect(getProvinceIncomeAggregate(province)).toBeDefined();
    for (const region of ["Vlaanderen", "Wallonië", "Brussel"] as const) {
      expect(getRegionalIncomeAggregate(region)).toBeDefined();
    }
  });

  it("reconciles all additive fields to the official provincial, regional and national aggregates", () => {
    const municipalities = getMunicipalities();
    const belgium = getBelgiumIncomeAggregate();
    const rows = municipalities.map((m) => getFiscalIncome(m.id)!);
    for (const field of ADDITIVE_FIELDS) {
      const municipalSum = rows.reduce((sum, row) => sum + row[field], 0);
      expect(municipalSum).toBeCloseTo(belgium[field], field === "totalNetTaxableIncome" ? 1 : 0);
    }

    for (const province of [...new Set(municipalities.filter((m) => m.region !== "Brussel").map((m) => m.province))]) {
      const members = municipalities.filter((m) => m.province === province);
      const aggregate = getProvinceIncomeAggregate(province)!;
      for (const field of ADDITIVE_FIELDS) {
        const sum = members.reduce((total, m) => total + getFiscalIncome(m.id)![field], 0);
        expect(sum).toBeCloseTo(aggregate[field], field === "totalNetTaxableIncome" ? 1 : 0);
      }
    }

    for (const region of ["Vlaanderen", "Wallonië", "Brussel"] as const) {
      const members = municipalities.filter((m) => m.region === region);
      const aggregate = getRegionalIncomeAggregate(region)!;
      for (const field of ADDITIVE_FIELDS) {
        const sum = members.reduce((total, m) => total + getFiscalIncome(m.id)![field], 0);
        expect(sum).toBeCloseTo(aggregate[field], field === "totalNetTaxableIncome" ? 1 : 0);
      }
    }
  });

  it("recalculates per-resident averages and wealth indices from aggregate totals and denominators", () => {
    const belgium = getBelgiumIncomeAggregate();
    expect(belgium.wealthIndex).toBeCloseTo(100, 2);
    for (const aggregate of [
      belgium,
      ...["Vlaanderen", "Wallonië", "Brussel"].map((r) => getRegionalIncomeAggregate(r as "Vlaanderen" | "Wallonië" | "Brussel")!),
      ...[...new Set(getMunicipalities().filter((m) => m.region !== "Brussel").map((m) => m.province))].map((p) => getProvinceIncomeAggregate(p)!),
    ]) {
      const average = aggregate.totalNetTaxableIncome / aggregate.residentPopulation;
      expect(aggregate.averageNetTaxableIncomePerResident).toBeCloseTo(average, 2);
      expect(aggregate.wealthIndex).toBeCloseTo((average / belgium.averageNetTaxableIncomePerResident) * 100, 2);
    }
  });

  it("validates the official German-speaking Community aggregate for its nine municipalities only", () => {
    const german = getGermanCommunityIncomeAggregate();
    const members = getMunicipalities().filter((m) => getFiscalIncomeContext(m.id)?.community !== undefined);
    expect(members).toHaveLength(9);
    for (const field of ADDITIVE_FIELDS) {
      const sum = members.reduce((total, m) => total + getFiscalIncome(m.id)![field], 0);
      expect(sum).toBeCloseTo(german[field], field === "totalNetTaxableIncome" ? 1 : 0);
    }
    expect(getFiscalIncomeContext("11001")?.community).toBeUndefined();
  });

  it("checks each municipal per-resident average against its income total and population denominator", () => {
    for (const municipality of getMunicipalities()) {
      const row = getFiscalIncome(municipality.id)!;
      expect(row.averageNetTaxableIncomePerResident).toBeCloseTo(
        row.totalNetTaxableIncome / row.residentPopulation,
        2,
      );
    }
  });

  it("keeps Brussels as a region rather than a province in the profile context", () => {
    const brusselsMunicipality = getMunicipalities().find((m) => m.region === "Brussel")!;
    const context = getFiscalIncomeContext(brusselsMunicipality.id)!;
    expect(context.province).toBeUndefined();
    expect(context.region.name).toBe("Brussel");
    expect(context.belgium.wealthIndex).toBeCloseTo(100, 2);
  });

  it("uses the correct 2025 resident-population reference date and documents the fiscal-income limitation", () => {
    expect(FISCAL_INCOME_METADATA.residentPopulationReferenceDate).toBe("1 januari 2025");
    expect(FISCAL_INCOME_METADATA.limitation).toContain("Niet-belastbare inkomsten zijn niet inbegrepen");
  });

  it("does not add or remove any map layers", () => {
    expect(getLayers().map((layer) => layer.id)).toEqual([
      "municipalities", "population", "density", "medianAge", "income", "adiPovertyRisk", "activeVatEnterprises",
      "unemployment", "netCommutingBalance", "localWorkplaceShare", "dwellingStock", "apartmentShare",
      "carsPer1000", "householdsWithoutCarPct", "rail", "transitStops", "elections", "electionsEuropean", "electionsRegional",
    ]);
  });
});
