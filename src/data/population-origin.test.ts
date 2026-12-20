import { describe, expect, it } from "vitest";

import {
  getDatasets,
  getIndicatorYears,
  getLayers,
  getMunicipalities,
  getPopulationOriginContext,
  getPopulationOriginLatest,
  getPopulationOriginSeries,
  getValue,
  isRealIndicator,
  NATIONALITY_POPULATION_MUNICIPALITIES,
  POPULATION_ORIGIN_BELGIUM,
  POPULATION_ORIGIN_COMMUNITY,
  POPULATION_ORIGIN_MUNICIPALITIES,
  POPULATION_ORIGIN_PROVINCES,
  POPULATION_ORIGIN_REGIONS,
  POPULATION_ORIGIN_YEARS,
} from "@/data";

const COMMUNITY_IDS = new Set([
  "63001", "63012", "63087", "63013", "63023",
  "63040", "63048", "63061", "63067",
]);

describe("Statbel municipal population by origin and country of birth", () => {
  it("covers all 565 current municipalities and the annual 2000–2026 series", () => {
    expect(POPULATION_ORIGIN_MUNICIPALITIES).toHaveLength(565);
    expect(POPULATION_ORIGIN_YEARS).toEqual(Array.from({ length: 27 }, (_, index) => 2000 + index));
    expect(new Set(POPULATION_ORIGIN_MUNICIPALITIES.map((row) => row.id)).size).toBe(565);
    expect(POPULATION_ORIGIN_MUNICIPALITIES.map((row) => row.id).sort()).toEqual(
      getMunicipalities().map((row) => row.id).sort(),
    );
  });

  it("matches the existing validated total population and nationality series for every municipality/year", () => {
    for (const municipality of POPULATION_ORIGIN_MUNICIPALITIES) {
      for (let index = 0; index < POPULATION_ORIGIN_YEARS.length; index += 1) {
        const year = POPULATION_ORIGIN_YEARS[index];
        expect(municipality.totalPopulationByYear[index]).toBe(
          getValue(municipality.id, "population", year),
        );
        expect(municipality.nonBelgianPopulationByYear[index]).toBe(
          getValue(municipality.id, "nonBelgianResidents", year),
        );
      }
    }
  });

  it("reconciles origin groups, birthplace totals and shares for every municipality/year", () => {
    for (const municipality of POPULATION_ORIGIN_MUNICIPALITIES) {
      for (let index = 0; index < POPULATION_ORIGIN_YEARS.length; index += 1) {
        const total = municipality.totalPopulationByYear[index];
        expect(
          municipality.belgianBackgroundPopulationByYear[index]
          + municipality.belgianForeignBackgroundPopulationByYear[index]
          + municipality.nonBelgianPopulationByYear[index],
        ).toBe(total);
        expect(
          municipality.bornInBelgiumPopulationByYear[index]
          + municipality.bornAbroadPopulationByYear[index],
        ).toBe(total);
        expect(municipality.belgianBackgroundShareByYear[index]).toBeCloseTo(
          municipality.belgianBackgroundPopulationByYear[index] / total * 100,
          4,
        );
        expect(municipality.belgianForeignBackgroundShareByYear[index]).toBeCloseTo(
          municipality.belgianForeignBackgroundPopulationByYear[index] / total * 100,
          4,
        );
        expect(municipality.bornAbroadShareByYear[index]).toBeCloseTo(
          municipality.bornAbroadPopulationByYear[index] / total * 100,
          4,
        );
      }
    }
  });

  it("reconciles current province, region, Belgium and German-speaking Community aggregates", () => {
    for (let index = 0; index < POPULATION_ORIGIN_YEARS.length; index += 1) {
      const year = POPULATION_ORIGIN_YEARS[index];
      const municipalTotal = POPULATION_ORIGIN_MUNICIPALITIES.reduce(
        (sum, row) => sum + row.totalPopulationByYear[index],
        0,
      );
      expect(municipalTotal).toBe(POPULATION_ORIGIN_BELGIUM.totalPopulationByYear[index]);

      for (const region of POPULATION_ORIGIN_REGIONS) {
        const members = POPULATION_ORIGIN_MUNICIPALITIES.filter((row) => row.region === region.region);
        expect(members.reduce((sum, row) => sum + row.belgianBackgroundPopulationByYear[index], 0))
          .toBe(region.belgianBackgroundPopulationByYear[index]);
        expect(members.reduce((sum, row) => sum + row.belgianForeignBackgroundPopulationByYear[index], 0))
          .toBe(region.belgianForeignBackgroundPopulationByYear[index]);
        expect(members.reduce((sum, row) => sum + row.bornAbroadPopulationByYear[index], 0))
          .toBe(region.bornAbroadPopulationByYear[index]);
      }

      for (const province of POPULATION_ORIGIN_PROVINCES) {
        const members = POPULATION_ORIGIN_MUNICIPALITIES.filter((row) => row.province === province.province);
        expect(members.reduce((sum, row) => sum + row.belgianBackgroundPopulationByYear[index], 0))
          .toBe(province.belgianBackgroundPopulationByYear[index]);
        expect(members.reduce((sum, row) => sum + row.belgianForeignBackgroundPopulationByYear[index], 0))
          .toBe(province.belgianForeignBackgroundPopulationByYear[index]);
        expect(members.reduce((sum, row) => sum + row.bornAbroadPopulationByYear[index], 0))
          .toBe(province.bornAbroadPopulationByYear[index]);
      }

      const community = POPULATION_ORIGIN_MUNICIPALITIES.filter((row) => COMMUNITY_IDS.has(row.id));
      expect(community.reduce((sum, row) => sum + row.totalPopulationByYear[index], 0))
        .toBe(POPULATION_ORIGIN_COMMUNITY.totalPopulationByYear[index]);
      expect(community.reduce((sum, row) => sum + row.nonBelgianPopulationByYear[index], 0))
        .toBe(POPULATION_ORIGIN_COMMUNITY.nonBelgianPopulationByYear[index]);
    }
  });

  it("matches Statbel's published 2026 national and regional figures", () => {
    expect(POPULATION_ORIGIN_BELGIUM.belgianBackgroundPopulationByYear.at(-1)).toBe(7522691);
    expect(POPULATION_ORIGIN_BELGIUM.belgianForeignBackgroundPopulationByYear.at(-1)).toBe(2709811);
    expect(POPULATION_ORIGIN_BELGIUM.nonBelgianPopulationByYear.at(-1)).toBe(1635132);
    expect(POPULATION_ORIGIN_BELGIUM.bornAbroadPopulationByYear.at(-1)).toBe(2397671);
    expect(POPULATION_ORIGIN_BELGIUM.totalPopulationByYear.at(-1)).toBe(11867634);
    expect(POPULATION_ORIGIN_BELGIUM.belgianBackgroundShareByYear.at(-1)).toBeCloseTo(63.4, 1);
    expect(POPULATION_ORIGIN_BELGIUM.belgianForeignBackgroundShareByYear.at(-1)).toBeCloseTo(22.8, 1);
    expect(POPULATION_ORIGIN_BELGIUM.bornAbroadShareByYear.at(-1)).toBeCloseTo(20.2, 1);

    expect(POPULATION_ORIGIN_REGIONS.find((row) => row.region === "Vlaanderen")?.belgianBackgroundPopulationByYear.at(-1)).toBe(4907647);
    expect(POPULATION_ORIGIN_REGIONS.find((row) => row.region === "Wallonië")?.belgianForeignBackgroundPopulationByYear.at(-1)).toBe(956711);
    expect(POPULATION_ORIGIN_REGIONS.find((row) => row.region === "Brussel")?.nonBelgianPopulationByYear.at(-1)).toBe(461155);
    expect(POPULATION_ORIGIN_COMMUNITY.totalPopulationByYear.at(-1)).toBe(79515);
    expect(POPULATION_ORIGIN_COMMUNITY.belgianForeignBackgroundPopulationByYear.at(-1)).toBe(16444);
    expect(POPULATION_ORIGIN_COMMUNITY.bornAbroadPopulationByYear.at(-1)).toBe(26254);
  });

  it("exposes the six origin and birthplace indicators without adding map layers", () => {
    const ids = [
      "belgianBackgroundResidents",
      "belgianBackgroundShare",
      "belgianForeignBackgroundResidents",
      "belgianForeignBackgroundShare",
      "bornAbroadResidents",
      "bornAbroadShare",
    ] as const;
    for (const id of ids) {
      expect(isRealIndicator(id)).toBe(true);
      expect(getIndicatorYears(id)).toEqual(POPULATION_ORIGIN_YEARS);
    }
    const layerIds = getLayers().map((layer) => layer.id);
    for (const id of ids) expect(layerIds).not.toContain(id);

    expect(getDatasets().find((dataset) => dataset.id === "statbel-population-origin")?.status).toBe("validated");
    expect(getValue("11002", "belgianBackgroundResidents", 2026)).toBe(230506);
    expect(getValue("11002", "belgianForeignBackgroundResidents", 2026)).toBe(203960);
    expect(getValue("11002", "bornAbroadResidents", 2026)).toBe(201814);
    expect(getValue("11002", "bornAbroadShare", 2026)).toBeCloseTo(35.68, 1);
  });

  it("provides the German-speaking Community context only for its nine municipalities", () => {
    const eupen = getPopulationOriginContext("63023", "Luik", "Wallonië");
    expect(getPopulationOriginLatest(eupen.community, "belgianForeignBackground")?.value).toBe(16444);
    expect(getPopulationOriginLatest(eupen.community, "bornAbroad")?.value).toBe(26254);
    expect(getPopulationOriginSeries(eupen.municipality, "bornAbroadShare")).toHaveLength(27);

    const brussels = getPopulationOriginContext("21004", "Brussel", "Brussel");
    expect(brussels.province).toBeUndefined();
    expect(brussels.community).toBeUndefined();
    expect(getPopulationOriginLatest(brussels.region, "nonBelgianShare")?.value).toBeUndefined();
  });
});
