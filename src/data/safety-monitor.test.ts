import { describe, expect, it } from "vitest";

import {
  getLayers,
  getSafetyMonitorContext,
  getSafetyMonitorLatest,
  getSafetyMonitorSeries,
  SAFETY_MONITOR_METADATA,
  SAFETY_MONITOR_PROVINCES,
  SAFETY_MONITOR_REGIONS,
} from "@/data";

describe("Federal Police Safety Monitor 2024", () => {
  it("contains three regional waves and 2024 values for all ten provinces", () => {
    expect(SAFETY_MONITOR_REGIONS).toHaveLength(3);
    expect(SAFETY_MONITOR_PROVINCES).toHaveLength(10);
    expect(SAFETY_MONITOR_METADATA.referenceWaves).toEqual([2018, 2021, 2024]);
    expect(SAFETY_MONITOR_METADATA.provinceReferenceYear).toBe(2024);

    for (const region of SAFETY_MONITOR_REGIONS) {
      expect(region.values.map((point) => point.year)).toEqual([2018, 2021, 2024]);
    }
    for (const province of SAFETY_MONITOR_PROVINCES) {
      expect(province.values.map((point) => point.year)).toEqual([2024]);
    }
  });

  it("preserves complete response distributions, item-specific sample sizes and derived often/always shares", () => {
    for (const geography of [...SAFETY_MONITOR_REGIONS, ...SAFETY_MONITOR_PROVINCES]) {
      for (const point of geography.values) {
        for (const indicator of [point.feelingUnsafe, point.avoidPlaces]) {
          const total = indicator.always + indicator.often + indicator.sometimes + indicator.rarely + indicator.never;
          expect(Math.abs(total - 100)).toBeLessThanOrEqual(0.15);
          expect(indicator.oftenOrAlways).toBeCloseTo(indicator.always + indicator.often, 2);
          expect(indicator.sampleN).toBeGreaterThan(0);
          expect(indicator.tableId).toMatch(/^onv /);
        }
      }
    }
  });

  it("uses province values where published and falls back to the region for Brussels", () => {
    const antwerp = getSafetyMonitorContext("Antwerpen", "Vlaanderen");
    expect(antwerp.geographyLevel).toBe("province");
    expect(antwerp.geography.name).toBe("Antwerpen");
    expect(getSafetyMonitorLatest(antwerp, "feelingUnsafe")?.oftenOrAlways).toBeCloseTo(7.47, 2);

    const brussels = getSafetyMonitorContext("Brussels Hoofdstedelijk Gewest", "Brussel");
    expect(brussels.geographyLevel).toBe("region");
    expect(brussels.geography.name).toBe("Brussel");
    expect(getSafetyMonitorLatest(brussels, "feelingUnsafe")?.oftenOrAlways).toBeCloseTo(19.15, 2);
  });

  it("exposes the regional trend without fabricating municipal estimates", () => {
    const series = getSafetyMonitorSeries("Wallonië", "avoidPlaces");
    expect(series.map((point) => point.year)).toEqual([2018, 2021, 2024]);
    expect(series.at(-1)?.value).toBeCloseTo(14.46, 2);
    expect(SAFETY_MONITOR_METADATA.geographyNote).toContain("No municipality values are inferred");
  });

  it("does not add survey indicators as municipality map layers", () => {
    const layerIds = getLayers().map((layer) => layer.id);
    expect(layerIds).not.toContain("feelingUnsafe");
    expect(layerIds).not.toContain("avoidPlaces");
    expect(layerIds).not.toContain("safetyMonitor");
  });
});
