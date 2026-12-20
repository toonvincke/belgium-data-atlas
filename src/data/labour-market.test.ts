import { describe, expect, it } from "vitest";

import {
  LABOUR_MARKET_METADATA,
  LABOUR_MARKET_METRICS,
  getIndicators,
  getLayers,
  getLabourMarketContext,
  getLabourMarketLatest,
  getLabourMarketSeries,
} from "@/data";

const REGIONS = ["Brussel", "Vlaanderen", "Wallonië"] as const;
const GEOGRAPHIES = [...REGIONS, "België"] as const;

describe("Statbel annual regional labour-market series", () => {
  it("contains complete annual series from the 2021 methodology break through 2025", () => {
    expect(LABOUR_MARKET_METADATA.referenceYears).toEqual([2021, 2022, 2023, 2024, 2025]);
    expect(LABOUR_MARKET_METADATA.latestYear).toBe(2025);
    expect(LABOUR_MARKET_METADATA.methodologyBreakYear).toBe(2021);

    for (const geography of GEOGRAPHIES) {
      for (const metric of LABOUR_MARKET_METRICS) {
        const series = getLabourMarketSeries(metric.id, geography);
        expect(series.map((point) => point.year)).toEqual([2021, 2022, 2023, 2024, 2025]);
        expect(series.every((point) => Number.isFinite(point.value) && point.value >= 0 && point.value <= 100)).toBe(true);
      }
    }
  });

  it("matches the latest official Statbel regional and national values for 2025", () => {
    expect(getLabourMarketLatest("employment20to64", "België")).toBe(72.8);
    expect(getLabourMarketLatest("employment20to64", "Vlaanderen")).toBe(77.3);
    expect(getLabourMarketLatest("employment20to64", "Wallonië")).toBe(67.9);
    expect(getLabourMarketLatest("employment20to64", "Brussel")).toBe(63.9);

    expect(getLabourMarketLatest("unemployment15to64", "België")).toBe(6.2);
    expect(getLabourMarketLatest("unemployment15to64", "Vlaanderen")).toBe(4.3);
    expect(getLabourMarketLatest("unemployment15to64", "Wallonië")).toBe(7.9);
    expect(getLabourMarketLatest("unemployment15to64", "Brussel")).toBe(12.7);

    expect(getLabourMarketLatest("activity15to64", "België")).toBe(71.9);
    expect(getLabourMarketLatest("activity15to64", "Vlaanderen")).toBe(75.1);
    expect(getLabourMarketLatest("activity15to64", "Wallonië")).toBe(67.7);
    expect(getLabourMarketLatest("activity15to64", "Brussel")).toBe(67.1);
  });

  it("returns regional context without pretending these are municipal indicators or map layers", () => {
    const context = getLabourMarketContext("Vlaanderen");
    expect(context.region.name).toBe("Vlaanderen");
    expect(context.belgium.name).toBe("België");
    expect(getIndicators().map((indicator) => indicator.id)).not.toContain("employment20to64");
    expect(getIndicators().map((indicator) => indicator.id)).not.toContain("unemployment15to64");
    expect(getLayers().map((layer) => layer.id)).not.toContain("employment20to64");
  });
});
