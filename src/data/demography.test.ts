import { describe, expect, it } from "vitest";

import { calculateAgeComposition, getAgeComposition } from "./demography";
import { getValue } from "./indicators";
import { getMunicipalities } from "./municipalities";
import { getLayers } from "./layers";

describe("Statbel age composition", () => {
  it("calculates broad age groups and the official grey-pressure denominator", () => {
    const result = calculateAgeComposition(
      [0, 17, 18, 19, 20, 64, 65, 79, 80, 100],
      [1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
      [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    );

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
      expect(getAgeComposition(municipality.id)?.totalPopulation).toBe(
        getValue(municipality.id, "population", 2026),
      );
    }
  });

  it("rejects incomplete Statbel age arrays", () => {
    expect(() => calculateAgeComposition([0, 1], [1], [1, 1])).toThrow(
      "Statbel age codes and sex-specific counts must have matching lengths.",
    );
  });

  it("does not add or remove any map layers for profile-only age statistics", () => {
    expect(getLayers().map((layer) => layer.id)).toEqual([
      "municipalities",
      "population",
      "density",
      "medianAge",
      "income",
      "unemployment",
      "rail",
      "transitStops",
      "elections",
      "electionsEuropean",
      "electionsRegional",
    ]);
  });
});
