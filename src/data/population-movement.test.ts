import { describe, expect, it } from "vitest";

import {
  getDatasets,
  getIndicatorYears,
  getLayers,
  getMunicipalities,
  getPopulationMovementContext,
  getPopulationMovementLatest,
  getPopulationMovementSeries,
  getValue,
  isRealIndicator,
  POPULATION_MOVEMENT_BELGIUM,
  POPULATION_MOVEMENT_COMMUNITY,
  POPULATION_MOVEMENT_MUNICIPALITIES,
  POPULATION_MOVEMENT_PROVINCES,
  POPULATION_MOVEMENT_REGIONS,
  POPULATION_MOVEMENT_YEARS,
} from "@/data";

const COMMUNITY_IDS = new Set([
  "63001", "63012", "63087", "63013", "63023",
  "63040", "63048", "63061", "63067",
]);

describe("Statbel municipal population movement", () => {
  it("covers all 565 current municipalities and annual data from 1992 through 2025", () => {
    expect(POPULATION_MOVEMENT_MUNICIPALITIES).toHaveLength(565);
    expect(POPULATION_MOVEMENT_YEARS).toEqual(Array.from({ length: 34 }, (_, index) => 1992 + index));
    expect(new Set(POPULATION_MOVEMENT_MUNICIPALITIES.map((row) => row.id)).size).toBe(565);
    expect(POPULATION_MOVEMENT_MUNICIPALITIES.map((row) => row.id).sort()).toEqual(
      getMunicipalities().map((row) => row.id).sort(),
    );
  });

  it("matches the existing population series at the start and end of every year", () => {
    for (const municipality of POPULATION_MOVEMENT_MUNICIPALITIES) {
      expect(municipality.populationStartByYear).toHaveLength(34);
      expect(municipality.populationEndByYear).toHaveLength(34);
      for (let index = 0; index < POPULATION_MOVEMENT_YEARS.length; index += 1) {
        const year = POPULATION_MOVEMENT_YEARS[index];
        expect(municipality.populationStartByYear[index]).toBe(
          getValue(municipality.id, "population", year),
        );
        expect(municipality.populationEndByYear[index]).toBe(
          getValue(municipality.id, "population", year + 1),
        );
      }
    }
  });

  it("reconciles all municipal movement and population-change identities", () => {
    for (const municipality of POPULATION_MOVEMENT_MUNICIPALITIES) {
      for (let index = 0; index < POPULATION_MOVEMENT_YEARS.length; index += 1) {
        expect(municipality.internalMigrationBalanceByYear[index]).toBe(
          municipality.internalMigrationInByYear[index] - municipality.internalMigrationOutByYear[index],
        );
        expect(municipality.internationalMigrationBalanceByYear[index]).toBe(
          municipality.internationalImmigrationByYear[index] - municipality.internationalEmigrationByYear[index],
        );
        expect(municipality.naturalBalanceByYear[index]).toBe(
          municipality.birthsByYear[index] - municipality.deathsByYear[index],
        );
        expect(municipality.totalPopulationChangeBalanceByYear[index]).toBe(
          municipality.naturalBalanceByYear[index]
          + municipality.internalMigrationBalanceByYear[index]
          + municipality.internationalMigrationBalanceByYear[index],
        );
        expect(municipality.populationEndByYear[index]).toBe(
          municipality.populationStartByYear[index]
          + municipality.totalPopulationChangeBalanceByYear[index]
          + municipality.statisticalAdjustmentByYear[index],
        );
      }
    }
  });

  it("reconciles official region aggregates and international flows with municipalities", () => {
    for (let index = 0; index < POPULATION_MOVEMENT_YEARS.length; index += 1) {
      const year = POPULATION_MOVEMENT_YEARS[index];
      for (const region of POPULATION_MOVEMENT_REGIONS) {
        const members = POPULATION_MOVEMENT_MUNICIPALITIES.filter((row) => row.region === region.region);
        const sum = (field: keyof typeof members[number]) =>
          members.reduce((total, row) => total + (row[field] as number[])[index], 0);

        expect(sum("internationalImmigrationByYear")).toBe(region.internationalImmigrationByYear[index]);
        expect(sum("internationalEmigrationByYear")).toBe(region.internationalEmigrationByYear[index]);
        expect(sum("internationalMigrationBalanceByYear")).toBe(region.internationalMigrationBalanceByYear[index]);
        expect(sum("populationStartByYear")).toBe(region.populationStartByYear[index]);
        expect(sum("populationEndByYear")).toBe(region.populationEndByYear[index]);
        const internalBalanceDifference = sum("internalMigrationBalanceByYear") - region.internalMigrationBalanceByYear[index];
        expect(Math.abs(internalBalanceDifference)).toBeLessThanOrEqual(year === 2025 ? 2 : 0);
      }
    }
  });

  it("reconciles current province aggregates for 2024–2025", () => {
    for (const year of [2024, 2025]) {
      const index = POPULATION_MOVEMENT_YEARS.indexOf(year);
      for (const province of POPULATION_MOVEMENT_PROVINCES) {
        const members = POPULATION_MOVEMENT_MUNICIPALITIES.filter((row) => row.province === province.province);
        const sum = (field: keyof typeof members[number]) =>
          members.reduce((total, row) => total + (row[field] as number[])[index], 0);
        expect(sum("internationalImmigrationByYear")).toBe(province.internationalImmigrationByYear[index]);
        expect(sum("internationalEmigrationByYear")).toBe(province.internationalEmigrationByYear[index]);
        expect(sum("internationalMigrationBalanceByYear")).toBe(province.internationalMigrationBalanceByYear[index]);
        expect(sum("populationStartByYear")).toBe(province.populationStartByYear[index]);
        expect(sum("populationEndByYear")).toBe(province.populationEndByYear[index]);
        expect(Math.abs(sum("internalMigrationBalanceByYear") - province.internalMigrationBalanceByYear[index]))
          .toBeLessThanOrEqual(year === 2025 ? 2 : 0);
      }
    }
  });

  it("keeps the official Belgium aggregate and documents the two-movement 2025 difference", () => {
    expect(POPULATION_MOVEMENT_BELGIUM.internalMigrationInByYear.every((value) => value === 0)).toBe(true);
    expect(POPULATION_MOVEMENT_BELGIUM.internalMigrationOutByYear.every((value) => value === 0)).toBe(true);
    expect(POPULATION_MOVEMENT_BELGIUM.internationalImmigrationByYear.at(-1)).toBe(177094);
    expect(POPULATION_MOVEMENT_BELGIUM.internationalEmigrationByYear.at(-1)).toBe(129532);
    expect(POPULATION_MOVEMENT_BELGIUM.internationalMigrationBalanceByYear.at(-1)).toBe(47562);
    expect(POPULATION_MOVEMENT_BELGIUM.internalMigrationBalanceByYear.at(-1)).toBe(0);
    expect(POPULATION_MOVEMENT_BELGIUM.populationEndByYear.at(-1)).toBe(11867634);

    const municipalInternalBalance = POPULATION_MOVEMENT_MUNICIPALITIES.reduce(
      (sum, row) => sum + row.internalMigrationBalanceByYear.at(-1)!,
      0,
    );
    expect(Math.abs(municipalInternalBalance - POPULATION_MOVEMENT_BELGIUM.internalMigrationBalanceByYear.at(-1)!))
      .toBe(2);
  });

  it("provides German-speaking Community net and international aggregates without unsupported internal in/out", () => {
    const community = POPULATION_MOVEMENT_MUNICIPALITIES.filter((row) => COMMUNITY_IDS.has(row.id));
    expect(community).toHaveLength(9);
    expect(community.reduce((sum, row) => sum + row.internalMigrationBalanceByYear.at(-1)!, 0))
      .toBe(POPULATION_MOVEMENT_COMMUNITY.internalMigrationBalanceByYear.at(-1));
    expect(community.reduce((sum, row) => sum + row.internationalImmigrationByYear.at(-1)!, 0))
      .toBe(POPULATION_MOVEMENT_COMMUNITY.internationalImmigrationByYear.at(-1));
    expect(community.reduce((sum, row) => sum + row.internationalEmigrationByYear.at(-1)!, 0))
      .toBe(POPULATION_MOVEMENT_COMMUNITY.internationalEmigrationByYear.at(-1));
    expect(getPopulationMovementSeries(POPULATION_MOVEMENT_COMMUNITY, "internalIn")).toEqual([]);
    expect(getPopulationMovementSeries(POPULATION_MOVEMENT_COMMUNITY, "internalOut")).toEqual([]);

    const eupen = getPopulationMovementContext("63023", "Luik", "Wallonië");
    expect(getPopulationMovementLatest(eupen.community, "internationalBalance")?.value).toBe(183);
    expect(getPopulationMovementLatest(eupen.community, "internalBalance")?.value).toBe(-76);

    const brussels = getPopulationMovementContext("21004", "Brussel", "Brussel");
    expect(brussels.province).toBeUndefined();
    expect(brussels.community).toBeUndefined();
  });

  it("exposes six migration indicators without creating map layers", () => {
    const ids = [
      "internalMigrationIn",
      "internalMigrationOut",
      "internalMigrationBalance",
      "internationalImmigration",
      "internationalEmigration",
      "internationalMigrationBalance",
    ] as const;
    for (const id of ids) {
      expect(isRealIndicator(id)).toBe(true);
      expect(getIndicatorYears(id)).toEqual(POPULATION_MOVEMENT_YEARS);
    }
    const layerIds = getLayers().map((layer) => layer.id);
    for (const id of ids) expect(layerIds).not.toContain(id);

    expect(getDatasets().find((dataset) => dataset.id === "statbel-population-movement")?.status).toBe("validated");
    expect(getValue("11002", "internationalMigrationBalance", 2025)).toBe(
      getPopulationMovementLatest(
        POPULATION_MOVEMENT_MUNICIPALITIES.find((row) => row.id === "11002"),
        "internationalBalance",
      )?.value,
    );
    expect(getPopulationMovementSeries(
      POPULATION_MOVEMENT_MUNICIPALITIES.find((row) => row.id === "11002"),
      "internalBalance",
    )).toHaveLength(34);
  });
});
