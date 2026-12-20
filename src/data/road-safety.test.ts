import { describe, expect, it } from "vitest";

import {
  getLayers,
  getMunicipalRoadSafety,
  getRoadSafetyContext,
  getRoadSafetyLatest,
  getRoadSafetySeries,
  ROAD_SAFETY_METADATA,
  ROAD_SAFETY_PROVINCES,
  ROAD_SAFETY_REGIONS,
} from "@/data";

describe("Statbel municipal road safety", () => {
  it("covers all 565 current municipalities for every year from 2017 to 2025", () => {
    expect(ROAD_SAFETY_METADATA.municipalityCount).toBe(565);
    expect(ROAD_SAFETY_METADATA.years).toEqual(
      Array.from({ length: 9 }, (_, index) => 2017 + index),
    );
    expect(ROAD_SAFETY_PROVINCES).toHaveLength(11);
    expect(ROAD_SAFETY_REGIONS).toHaveLength(3);

    for (const municipality of getMunicipalities()) {
      const record = getMunicipalRoadSafety(municipality.id);
      expect(record).toBeDefined();
      expect(record?.values.map((point) => point.year)).toEqual(ROAD_SAFETY_METADATA.years);
      for (const point of record?.values ?? []) {
        expect(point.accidents).toBeGreaterThanOrEqual(0);
        expect(point.seriousCasualties).toBeGreaterThanOrEqual(0);
        expect(point.accidentsRoadKm).toBeGreaterThan(0);
        expect(point.seriousCasualtiesRoadKm).toBeGreaterThan(0);
        expect(point.accidentsPer100Km).toBeCloseTo(
          point.accidents / point.accidentsRoadKm * 100,
          1,
        );
        expect(point.seriousCasualtiesPer100Km).toBeCloseTo(
          point.seriousCasualties / point.seriousCasualtiesRoadKm * 100,
          1,
        );
      }
    }
  });

  it("returns municipality, province and region context without inventing municipal values", () => {
    const aartselaar = getRoadSafetyContext("11001", "Antwerpen", "Vlaanderen");
    expect(aartselaar.municipality?.name).toBe("Aartselaar");
    expect(aartselaar.province?.name).toBe("Antwerpen");
    expect(aartselaar.region.name).toBe("Vlaanderen");

    const brussels = getRoadSafetyContext(
      "21001",
      "Brussels Hoofdstedelijk Gewest",
      "Brussel",
    );
    expect(brussels.municipality).toBeDefined();
    expect(brussels.province?.name).toBe("Brussels Hoofdstedelijk Gewest");
    expect(brussels.region.name).toBe("Brussel");
  });

  it("uses the source's aggregate counts and computes rates from summed road length", () => {
    const belgiumAccidents = getRoadSafetyLatest(
      { values: ROAD_SAFETY_METADATA.years.map((year, index) => ({
        ...getRoadSafetyContext("11001", "Antwerpen", "Vlaanderen").belgium[index],
      })) },
      "accidentsPer100Km",
    );
    expect(belgiumAccidents?.year).toBe(2025);
    expect(belgiumAccidents?.value).toBeCloseTo(17.7384, 3);

    const wallonia = ROAD_SAFETY_REGIONS.find((item) => item.name === "Wallonië");
    const 2025 = wallonia?.values.at(-1);
    expect(2025?.accidentsPer100Km).toBeCloseTo(10.954, 2);
    expect(2025?.seriousCasualtiesPer100Km).toBeCloseTo(1.093, 2);
  });

  it("does not add road-safety indicators as municipality map layers", () => {
    const layerIds = getLayers().map((layer) => layer.id);
    expect(layerIds).not.toContain("roadSafety");
    expect(layerIds).not.toContain("accidentsPer100Km");
    expect(layerIds).not.toContain("seriousCasualtiesPer100Km");
  });
});
