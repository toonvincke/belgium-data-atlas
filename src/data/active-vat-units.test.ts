import { describe, expect, it } from "vitest";

import {
  ACTIVE_VAT_LATEST_YEAR,
  ACTIVE_VAT_BELGIUM,
  ACTIVE_VAT_VALIDATION,
  ACTIVE_VAT_PROVINCES,
  ACTIVE_VAT_REGIONS,
  ACTIVE_VAT_YEARS,
  ACTIVE_VAT_METADATA,
  getActiveVatContext,
  getActiveVatLatest,
  getActiveVatRateSeries,
  getActiveVatSeries,
  getDatasets,
  getLayers,
  getMunicipalities,
  getPopulation,
} from "@/data";

describe("Statbel active VAT-registered units", () => {
  it("covers all 565 current municipalities for every year from 2008 through 2025", () => {
    expect(ACTIVE_VAT_YEARS).toEqual(Array.from({ length: 18 }, (_, index) => 2008 + index));
    expect(ACTIVE_VAT_LATEST_YEAR).toBe(2025);
    expect(ACTIVE_VAT_PROVINCES).toHaveLength(10);
    expect(ACTIVE_VAT_REGIONS).toHaveLength(3);
    expect(ACTIVE_VAT_VALIDATION).toHaveLength(18);
    expect(ACTIVE_VAT_VALIDATION.every((item) => item.matchesOfficialTotal && item.municipalityCount === 565)).toBe(true);
    expect(ACTIVE_VAT_PROVINCES.map((item) => item.name)).not.toContain("Brussels Hoofdstedelijk Gewest");

    for (const municipality of getMunicipalities()) {
      const context = getActiveVatContext(municipality.id);
      expect(context).toBeDefined();
      const series = getActiveVatSeries(context!.municipality);
      expect(series.map((point) => point.year)).toEqual(ACTIVE_VAT_YEARS);
      for (const point of series) {
        expect(Number.isInteger(point.activeUnits)).toBe(true);
        expect(point.activeUnits).toBeGreaterThanOrEqual(0);
        expect(Number.isFinite(point.per1000Residents)).toBe(true);
        expect(point.per1000Residents).toBeGreaterThanOrEqual(0);
      }
    }
  });

  it("reconciles all 17 Belgian totals and the published regional totals", () => {
    expect(ACTIVE_VAT_METADATA).toBeDefined();
    const validation = ACTIVE_VAT_METADATA.nationalValidation;
    expect(validation).toContain("exact");
    const reference = {
      2008: { Vlaanderen: 456669, Wallonië: 209721, Brussel: 80058, Belgium: 755654 },
      2016: { Vlaanderen: 547504, Wallonië: 241000, Brussel: 101131, Belgium: 905903 },
      2020: { Vlaanderen: 646596, Wallonië: 269278, Brussel: 113194, Belgium: 1050768 },
      2024: { Vlaanderen: 747395, Wallonië: 299890, Brussel: 122725, Belgium: 1187819 },
      2025: { Vlaanderen: 755670, Wallonië: 304406, Brussel: 125226, Belgium: 1202139 },
    };

    for (const [yearText, expected] of Object.entries(reference)) {
      const year = Number(yearText);
      const index = ACTIVE_VAT_YEARS.indexOf(year);
      const regionalTotal = ACTIVE_VAT_REGIONS.reduce(
        (sum, region) => sum + getActiveVatSeries(region)[index].activeUnits,
        0,
      );
      const belgium = ACTIVE_VAT_BELGIUM[index];
      const actualRegions = Object.fromEntries(
        ACTIVE_VAT_REGIONS.map((region) => [region.name, getActiveVatSeries(region)[index].activeUnits]),
      );
      expect(actualRegions.Vlaanderen).toBe(expected.Vlaanderen);
      expect(actualRegions.Wallonië).toBe(expected.Wallonië);
      expect(actualRegions.Brussel).toBe(expected.Brussel);
      expect(regionalTotal).toBe(expected.Vlaanderen + expected.Wallonië + expected.Brussel);
      expect(belgium.year).toBe(year);
      expect(belgium.activeUnits).toBe(expected.Belgium);
      expect(regionalTotal + belgium.foreign + belgium.unknown).toBe(expected.Belgium);
    }
  });

  it("reconciles all provincial aggregates to their corresponding regional totals", () => {
    for (let index = 0; index < ACTIVE_VAT_YEARS.length; index += 1) {
      for (const region of ["Vlaanderen", "Wallonië"] as const) {
        const provincialTotal = ACTIVE_VAT_PROVINCES
          .filter((province) => province.region === region)
          .reduce((sum, province) => sum + getActiveVatSeries(province)[index].activeUnits, 0);
        const regionalTotal = getActiveVatSeries(ACTIVE_VAT_REGIONS.find((item) => item.name === region)!)[index].activeUnits;
        expect(provincialTotal).toBe(regionalTotal);
      }
    }
  });

  it("calculates per-1,000-resident rates from aggregated population denominators", () => {
    const antwerp = getActiveVatContext("11002");
    expect(antwerp?.province?.name).toBe("Antwerpen");
    expect(antwerp?.region.name).toBe("Vlaanderen");

    const year = 2025;
    const index = year - 1992;
    const municipalityLatest = getActiveVatLatest(antwerp!.municipality)!;
    const municipalityPopulation = getPopulation("11002")!.populationByYear[index];
    expect(municipalityLatest.per1000Residents).toBe(
      Math.round((municipalityLatest.activeUnits / municipalityPopulation) * 10000) / 10,
    );

    const provinceMembers = getMunicipalities().filter(
      (municipality) => municipality.province === "Antwerpen" && municipality.region !== "Brussel",
    );
    const provincePopulation = provinceMembers.reduce(
      (sum, municipality) => sum + getPopulation(municipality.id)!.populationByYear[index],
      0,
    );
    const provinceLatest = getActiveVatLatest(antwerp!.province)!;
    expect(provinceLatest.per1000Residents).toBe(
      Math.round((provinceLatest.activeUnits / provincePopulation) * 10000) / 10,
    );
    expect(getActiveVatRateSeries(antwerp!.province).at(-1)?.value).toBe(provinceLatest.per1000Residents);
  });

  it("uses regional context for Brussels instead of inventing a province", () => {
    const brussels = getActiveVatContext("21001");
    expect(brussels?.province).toBeUndefined();
    expect(brussels?.region.name).toBe("Brussel");
    expect(getActiveVatLatest(brussels!.region)?.activeUnits).toBeGreaterThan(0);
  });

  it("registers the dataset as validated without adding a map layer", () => {
    const dataset = getDatasets().find((item) => item.id === "statbel-active-vat-units");
    expect(dataset?.status).toBe("validated");
    expect(dataset?.referencePeriod).toBe("31 december 2008–2025");
    expect(getLayers().some((layer) => String(layer.id) === "activeVatUnits")).toBe(false);
  });
});
