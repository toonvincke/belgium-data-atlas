import { describe, expect, it } from "vitest";

import {
  getLayers,
  getRegionalWageLatest,
  getRegionalWageSeries,
  REGIONAL_WAGE_GEOGRAPHIES,
} from "@/data";

describe("Statbel regional gross monthly wages", () => {
  it("contains an annual 1999–2022 series for all three regions", () => {
    expect(REGIONAL_WAGE_GEOGRAPHIES).toHaveLength(3);
    for (const geography of REGIONAL_WAGE_GEOGRAPHIES) {
      const series = getRegionalWageSeries(
        geography.name === "Vlaanderen" ? "Vlaanderen" :
        geography.name === "Wallonië" ? "Wallonië" : "Brussel",
      );
      expect(series.map((point) => point.year)).toEqual(Array.from({ length: 24 }, (_, i) => 1999 + i));
      expect(series.every((point) => point.value > 0)).toBe(true);
    }
  });

  it("matches the published 2022 regional averages", () => {
    expect(getRegionalWageLatest("Vlaanderen")?.value).toBe(4028);
    expect(getRegionalWageLatest("Wallonië")?.value).toBe(3794);
    expect(getRegionalWageLatest("Brussel")?.value).toBe(4748);
  });

  it("remains regional context and does not create a municipal map layer", () => {
    const ids = getLayers().map((layer) => layer.id);
    expect(ids).not.toContain("regionalWage");
    expect(ids).not.toContain("grossMonthlyWage");
  });
});
