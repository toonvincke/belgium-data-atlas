import { describe, expect, it } from "vitest";

import {
  getDatasets,
  getIndicatorYears,
  getLayers,
  getMunicipalities,
  getNationalityPopulationContext,
  getNationalityPopulationLatest,
  getNationalityPopulationSeries,
  getValue,
  isRealIndicator,
  NATIONALITY_POPULATION_BELGIUM,
  NATIONALITY_POPULATION_COMMUNITY,
  NATIONALITY_POPULATION_MUNICIPALITIES,
  NATIONALITY_POPULATION_PROVINCES,
  NATIONALITY_POPULATION_REGIONS,
  NATIONALITY_POPULATION_YEARS,
} from "@/data";

describe("Statbel municipal nationality population", () => {
  it("covers the current 565 municipalities over 1992–2026", () => {
    expect(NATIONALITY_POPULATION_MUNICIPALITIES).toHaveLength(565);
    expect(NATIONALITY_POPULATION_YEARS).toEqual(Array.from({ length: 35 }, (_, index) => 1992 + index));
    expect(new Set(NATIONALITY_POPULATION_MUNICIPALITIES.map((row) => row.id)).size).toBe(565);
    expect(NATIONALITY_POPULATION_MUNICIPALITIES.map((row) => row.id).sort()).toEqual(
      getMunicipalities().map((row) => row.id).sort(),
    );
  });

  it("matches the existing harmonised total-population series for every municipality and year", () => {
    for (const municipality of NATIONALITY_POPULATION_MUNICIPALITIES) {
      expect(municipality.totalPopulationByYear).toHaveLength(35);
      for (let index = 0; index < NATIONALITY_POPULATION_YEARS.length; index += 1) {
        expect(municipality.totalPopulationByYear[index]).toBe(
          getValue(municipality.id, "population", NATIONALITY_POPULATION_YEARS[index]),
        );
      }
    }
  });

  it("reconciles municipal, regional, provincial and community aggregates", () => {
    const germanCommunityIds = new Set(["63001", "63012", "63087", "63013", "63023", "63040", "63048", "63061", "63067"]);
    for (let index = 0; index < NATIONALITY_POPULATION_YEARS.length; index += 1) {
      const year = NATIONALITY_POPULATION_YEARS[index];
      const belgium = NATIONALITY_POPULATION_BELGIUM;
      const municipalTotal = NATIONALITY_POPULATION_MUNICIPALITIES.reduce((sum, row) => sum + row.totalPopulationByYear[index], 0);
      const municipalBelgian = NATIONALITY_POPULATION_MUNICIPALITIES.reduce((sum, row) => sum + row.belgianPopulationByYear[index], 0);
      const municipalNonBelgian = NATIONALITY_POPULATION_MUNICIPALITIES.reduce((sum, row) => sum + row.nonBelgianPopulationByYear[index], 0);
      expect(municipalTotal, `municipal total in ${year}`).toBe(belgium.totalPopulationByYear[index]);
      expect(municipalBelgian, `Belgian-nationality total in ${year}`).toBe(belgium.belgianPopulationByYear[index]);
      expect(municipalNonBelgian, `non-Belgian total in ${year}`).toBe(belgium.nonBelgianPopulationByYear[index]);

      for (const region of NATIONALITY_POPULATION_REGIONS) {
        const members = NATIONALITY_POPULATION_MUNICIPALITIES.filter((row) => row.region === region.region);
        expect(members.reduce((sum, row) => sum + row.nonBelgianPopulationByYear[index], 0), `${region.region} in ${year}`)
          .toBe(region.nonBelgianPopulationByYear[index]);
      }
      for (const province of NATIONALITY_POPULATION_PROVINCES) {
        const members = NATIONALITY_POPULATION_MUNICIPALITIES.filter((row) => row.province === province.province);
        expect(members.reduce((sum, row) => sum + row.nonBelgianPopulationByYear[index], 0), `${province.province} in ${year}`)
          .toBe(province.nonBelgianPopulationByYear[index]);
      }
      const germanCommunity = NATIONALITY_POPULATION_MUNICIPALITIES.filter((row) => germanCommunityIds.has(row.id));
      expect(germanCommunity.reduce((sum, row) => sum + row.nonBelgianPopulationByYear[index], 0), `German-speaking Community in ${year}`)
        .toBe(NATIONALITY_POPULATION_COMMUNITY.nonBelgianPopulationByYear[index]);
    }
  });

  it("matches the latest published national and regional values for 2026", () => {
    expect(NATIONALITY_POPULATION_BELGIUM.totalPopulationByYear.at(-1)).toBe(11867634);
    expect(NATIONALITY_POPULATION_BELGIUM.belgianPopulationByYear.at(-1)).toBe(10232502);
    expect(NATIONALITY_POPULATION_BELGIUM.nonBelgianPopulationByYear.at(-1)).toBe(1635132);
    expect(NATIONALITY_POPULATION_BELGIUM.nonBelgianShareByYear.at(-1)).toBeCloseTo(13.78, 1);
    expect(NATIONALITY_POPULATION_REGIONS.find((row) => row.region === "Brussel")?.nonBelgianPopulationByYear.at(-1)).toBe(461155);
    expect(NATIONALITY_POPULATION_COMMUNITY.nonBelgianPopulationByYear.at(-1)).toBe(17209);
  });

  it("exposes count and share indicators without creating a map layer", () => {
    expect(isRealIndicator("nonBelgianResidents")).toBe(true);
    expect(isRealIndicator("nonBelgianShare")).toBe(true);
    expect(getIndicatorYears("nonBelgianResidents")).toEqual(NATIONALITY_POPULATION_YEARS);
    expect(getIndicatorYears("nonBelgianShare")).toEqual(NATIONALITY_POPULATION_YEARS);
    expect(getLayers().map((layer) => layer.id)).not.toContain("nonBelgianResidents");
    expect(getLayers().map((layer) => layer.id)).not.toContain("nonBelgianShare");
    expect(getDatasets().find((dataset) => dataset.id === "statbel-nationality-population")?.status).toBe("validated");
    expect(getValue("11002", "nonBelgianResidents", 2026)).toBe(131149);
    expect(getValue("11002", "nonBelgianShare", 2026)).toBeCloseTo(23.19, 1);
    expect(getNationalityPopulationSeries(getNationalityPopulationContext("11002", "Antwerpen", "Vlaanderen").municipality, "share")).toHaveLength(35);
  });

  it("provides the German-speaking Community context only for its nine municipalities", () => {
    const eupen = getNationalityPopulationContext("63023", "Luik", "Wallonië");
    expect(getNationalityPopulationLatest(eupen.community, "nonBelgian")?.value).toBe(17209);
    expect(getNationalityPopulationLatest(eupen.region, "nonBelgian")?.value).toBe(411844);
    const brussels = getNationalityPopulationContext("21004", "Brussel", "Brussel");
    expect(brussels.province).toBeUndefined();
    expect(brussels.community).toBeUndefined();
    expect(getNationalityPopulationLatest(brussels.region, "nonBelgian")?.value).toBe(461155);
  });
});
