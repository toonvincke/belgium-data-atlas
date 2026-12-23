import { describe, expect, it } from "vitest";
import {
  ADI_METADATA,
  getADIProfileContext,
  getADIRecord,
  getADISeries,
  getADIValue,
  getADIBenchmarkContext,
} from "./adi";
import { getMunicipalities } from "./municipalities";
import { getLayers } from "./layers";

describe("Statbel ADI 2020–2024", () => {
  it("covers 564 current municipality codes in each comparable year", () => {
    const municipalities = getMunicipalities();
    expect(municipalities).toHaveLength(565);
    for (const year of ADI_METADATA.incomeYears) {
      const records = municipalities.map((m) => getADIRecord(m.id, year)).filter(Boolean);
      expect(records).toHaveLength(564);
      expect(getADIRecord("73028", year)).toBeUndefined();
      expect(getADIRecord("73111", year)?.includesHerstappe).toBe(true);
    }
  });

  it("suppresses records above either Statbel quality threshold", () => {
    for (const municipality of getMunicipalities()) {
      for (const year of ADI_METADATA.incomeYears) {
        const record = getADIRecord(municipality.id, year);
        if (!record) continue;
        const exceeds = record.notEligibleShare > 15 || record.internationalEmploymentImputationShare > 15;
        if (exceeds) {
          expect(record.qualityStatus).toBe("suppressed");
          expect(record.medianIncome).toBeNull();
          expect(record.administrativePovertyRisk).toBeNull();
          expect(getADIValue(municipality.id, "medianIncome", year)).toBeUndefined();
          expect(getADIValue(municipality.id, "administrativePovertyRisk", year)).toBeUndefined();
        }
      }
    }
  });

  it("marks values with either quality flag between 10% and 15% as warnings", () => {
    for (const municipality of getMunicipalities()) {
      for (const year of ADI_METADATA.incomeYears) {
        const record = getADIRecord(municipality.id, year);
        if (!record || record.qualityStatus !== "warning") continue;
        expect(
          (record.notEligibleShare >= 10 && record.notEligibleShare <= 15) ||
          (record.internationalEmploymentImputationShare >= 10 && record.internationalEmploymentImputationShare <= 15),
        ).toBe(true);
        expect(record.medianIncome).not.toBeNull();
        expect(record.administrativePovertyRisk).not.toBeNull();
      }
    }
  });

  it("provides 2024 median and poverty values plus the Herstappe geography caveat", () => {
    const aartselaar = getADIRecord("11001", 2024);
    expect(aartselaar?.medianIncome).toBe(33790);
    expect(aartselaar?.administrativePovertyRisk).toBe(5.5);
    expect(getADIProfileContext("73111")?.herstappeCombined).toBe(true);
    expect(getADIProfileContext("73028")?.noSeparateRecord).toBe(true);
  });

  it("provides 2020–2024 comparable municipal series and excludes 2015–2019", () => {
    expect(ADI_METADATA.incomeYears).toEqual([2020, 2021, 2022, 2023, 2024]);
    expect(getADISeries("11001", "medianIncome").map((point) => point.year)).toEqual([2020, 2021, 2022, 2023, 2024]);
    expect(getADISeries("11001", "administrativePovertyRisk")).toHaveLength(5);
  });

  it("provides benchmark-only province, region, Belgium and German Community context", () => {
    const context = getADIBenchmarkContext("63001");
    expect(context?.province?.name).toBe("Provincie Luik");
    expect(context?.region?.name).toBe("Waals Gewest");
    expect(context?.community?.name).toBe("Duitstalige Gemeenschap");
    expect(context?.belgium?.name).toBe("België");
    expect(context?.province?.benchmarkOnly).toBe(true);
    expect(context?.community?.benchmarkOnly).toBe(true);
    expect(getADIBenchmarkContext("11001")?.community).toBeUndefined();
  });

  it("documents the 2024 threshold and keeps the ADI/SILC distinction explicit", () => {
    expect(ADI_METADATA.administrativePovertyThreshold2024).toBe(18397);
    expect(ADI_METADATA.benchmarkNote).toContain("SILC");
    expect(ADI_METADATA.limitation).toContain("Gini");
  });

  it("does not add or remove any map layers", () => {
    expect(getLayers().map((layer) => layer.id)).toEqual([
      "municipalities", "population", "density", "medianAge", "income", "adiPovertyRisk", "activeVatEnterprises",
      "unemployment", "netCommutingBalance", "localWorkplaceShare", "dwellingStock", "apartmentShare",
      "carsPer1000", "householdsWithoutCarPct", "rail", "transitStops", "elections", "electionsEuropean", "electionsRegional",
    ]);
  });
});
