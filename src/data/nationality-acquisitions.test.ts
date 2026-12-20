import { describe, expect, it } from "vitest";

import {
  getDatasets,
  getIndicatorYears,
  getLayers,
  getMunicipalities,
  getNationalityAcquisitionContext,
  getNationalityAcquisitionLatest,
  getNationalityAcquisitionSeries,
  getValue,
  isRealIndicator,
  NATIONALITY_ACQUISITION_BELGIUM,
  NATIONALITY_ACQUISITION_MUNICIPALITIES,
  NATIONALITY_ACQUISITION_PROVINCES,
  NATIONALITY_ACQUISITION_REGIONS,
  NATIONALITY_ACQUISITION_YEARS,
} from "@/data";

describe("Statbel municipal acquisitions of Belgian nationality", () => {
  it("covers the current 565 municipalities and the full annual 1992–2025 series", () => {
    expect(NATIONALITY_ACQUISITION_MUNICIPALITIES).toHaveLength(565);
    expect(NATIONALITY_ACQUISITION_YEARS).toEqual(Array.from({ length: 34 }, (_, index) => 1992 + index));
    expect(new Set(NATIONALITY_ACQUISITION_MUNICIPALITIES.map((row) => row.id)).size).toBe(565);
    expect(NATIONALITY_ACQUISITION_MUNICIPALITIES.map((row) => row.id).sort()).toEqual(
      getMunicipalities().map((row) => row.id).sort(),
    );
  });

  it("reconciles municipal, regional and provincial totals for every year", () => {
    for (let index = 0; index < NATIONALITY_ACQUISITION_YEARS.length; index += 1) {
      const year = NATIONALITY_ACQUISITION_YEARS[index];
      const belgium = NATIONALITY_ACQUISITION_BELGIUM.values[index];
      const municipalTotal = NATIONALITY_ACQUISITION_MUNICIPALITIES.reduce((sum, row) => sum + row.values[index], 0);
      const regionalTotal = NATIONALITY_ACQUISITION_REGIONS.reduce((sum, row) => sum + row.values[index], 0);
      expect(municipalTotal, `municipal total in ${year}`).toBe(belgium);
      expect(regionalTotal, `regional total in ${year}`).toBe(belgium);

      for (const province of NATIONALITY_ACQUISITION_PROVINCES) {
        const provinceTotal = NATIONALITY_ACQUISITION_MUNICIPALITIES
          .filter((row) => row.province === province.province)
          .reduce((sum, row) => sum + row.values[index], 0);
        expect(provinceTotal, `${province.province} in ${year}`).toBe(province.values[index]);
      }
    }
  });

  it("matches the latest published 2025 national and regional totals", () => {
    expect(NATIONALITY_ACQUISITION_BELGIUM.values.at(-1)).toBe(69017);
    expect(NATIONALITY_ACQUISITION_REGIONS.find((row) => row.region === "Vlaanderen")?.values.at(-1)).toBe(36834);
    expect(NATIONALITY_ACQUISITION_REGIONS.find((row) => row.region === "Wallonië")?.values.at(-1)).toBe(14286);
    expect(NATIONALITY_ACQUISITION_REGIONS.find((row) => row.region === "Brussel")?.values.at(-1)).toBe(17897);
  });

  it("exposes a real statistics indicator but deliberately creates no map layer", () => {
    expect(isRealIndicator("nationalityAcquisitions")).toBe(true);
    expect(getIndicatorYears("nationalityAcquisitions")).toEqual(NATIONALITY_ACQUISITION_YEARS);
    expect(getLayers().map((layer) => layer.id)).not.toContain("nationalityAcquisitions");
    expect(getDatasets().find((dataset) => dataset.id === "statbel-nationality-acquisitions")?.status).toBe("validated");
    expect(getValue("11002", "nationalityAcquisitions", 2025)).toBe(7125);
    expect(getNationalityAcquisitionSeries(getNationalityAcquisitionContext("11002", "Antwerpen", "Vlaanderen").municipality)).toHaveLength(34);
  });

  it("provides the right provincial, regional and Belgium context for a municipality", () => {
    const context = getNationalityAcquisitionContext("11002", "Antwerpen", "Vlaanderen");
    expect(getNationalityAcquisitionLatest(context.municipality)?.year).toBe(2025);
    expect(getNationalityAcquisitionLatest(context.province)?.year).toBe(2025);
    expect(getNationalityAcquisitionLatest(context.region)?.year).toBe(2025);
    expect(getNationalityAcquisitionLatest(context.belgium)?.year).toBe(2025);
    const brussels = getNationalityAcquisitionContext("21004", "Brussel", "Brussel");
    expect(brussels.province).toBeUndefined();
    expect(getNationalityAcquisitionLatest(brussels.region)?.value).toBe(17897);
  });
});
