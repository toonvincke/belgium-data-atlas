import { describe, expect, it } from "vitest";
import { getMunicipalities } from "./municipalities";
import {
  CADASTRAL_LAND_AREA_CATEGORIES,
  CADASTRAL_LAND_AREA_LATEST_YEAR,
  CADASTRAL_LAND_AREA_SOURCE_METADATA,
  CADASTRAL_LAND_AREA_YEARS,
  getCadastralLandAreaCategories,
  getCadastralLandAreaComparisonGeographies,
  getCadastralLandAreaSeries,
  getCadastralLandAreaSummary,
} from "./cadastral-land-area";
import { getHousingComparisonGeographies } from "./housing";

describe("Statbel cadastral land-area dataset", () => {
  it("covers all 565 current municipalities, 31 categories and the comparable 2018–2026 period", () => {
    const municipalities = getMunicipalities();
    expect(municipalities).toHaveLength(565);
    expect(CADASTRAL_LAND_AREA_LATEST_YEAR).toBe(2026);
    expect(CADASTRAL_LAND_AREA_YEARS).toEqual([2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]);
    expect(Object.keys(CADASTRAL_LAND_AREA_CATEGORIES)).toHaveLength(31);
    expect(CADASTRAL_LAND_AREA_SOURCE_METADATA.categoryValidation.municipalities).toBe(565);
    expect(CADASTRAL_LAND_AREA_SOURCE_METADATA.categoryValidation.rows).toBe(17_515);
    expect(CADASTRAL_LAND_AREA_SOURCE_METADATA.missingSourceYears).toEqual([1992, 2006]);
    expect(CADASTRAL_LAND_AREA_SOURCE_METADATA.historicalYearsNotImported).toContain(2017);
    expect(CADASTRAL_LAND_AREA_SOURCE_METADATA.methodologyBreakYear).toBe(2018);

    for (const municipality of municipalities) {
      expect(getCadastralLandAreaSummary(municipality.id, 2026, "6TOT"), municipality.name).toBeDefined();
      for (const category of getCadastralLandAreaCategories()) {
        expect(getCadastralLandAreaSummary(municipality.id, 2026, category.code), municipality.name + " " + category.code).toBeDefined();
      }
    }
  });

  it("preserves the source category arithmetic for every municipality in 2026", () => {
    for (const municipality of getMunicipalities()) {
      const unbuilt = getCadastralLandAreaSummary(municipality.id, 2026, "1TOT")?.totalAreaHa;
      const built = getCadastralLandAreaSummary(municipality.id, 2026, "2TOT")?.totalAreaHa;
      const cadastral = getCadastralLandAreaSummary(municipality.id, 2026, "4TOT")?.totalAreaHa;
      const nonCadastral = getCadastralLandAreaSummary(municipality.id, 2026, "5TOT")?.totalAreaHa;
      const total = getCadastralLandAreaSummary(municipality.id, 2026, "6TOT")?.totalAreaHa;

      expect(unbuilt).not.toBeNull();
      expect(built).not.toBeNull();
      expect(cadastral).not.toBeNull();
      expect(nonCadastral).not.toBeNull();
      expect(total).not.toBeNull();
      expect(Math.abs((unbuilt as number) + (built as number) - (cadastral as number))).toBeLessThanOrEqual(0.001);
      expect(Math.abs((cadastral as number) + (nonCadastral as number) - (total as number))).toBeLessThanOrEqual(0.001);
    }
  });

  it("reconciles all official 2026 province and region aggregates", () => {
    const municipalities = getMunicipalities();
    const comparisons = CADASTRAL_LAND_AREA_SOURCE_METADATA.reconciliation2026.differences;
    expect(comparisons).toHaveLength(65);
    expect(CADASTRAL_LAND_AREA_SOURCE_METADATA.reconciliation2026.maxAbsoluteDifferenceHa).toBeLessThanOrEqual(0.001);

    for (const comparison of comparisons) {
      const comparisonLabel = comparison.level === "region"
        ? ({
          "Vlaams Gewest": "Vlaanderen",
          "Waals Gewest": "Wallonië",
          "Brussels Hoofdstedelijk Gewest": "Brussels Hoofdstedelijk Gewest",
        } as Record<string, string>)[comparison.geography]
        : comparison.geography;
      const municipality = municipalities.find((item) =>
        getHousingComparisonGeographies(item.id).some(
          (geo) => geo.level === comparison.level && geo.label === comparisonLabel,
        ),
      );
      expect(municipality, comparison.geography).toBeDefined();
      const geography = getHousingComparisonGeographies(municipality!.id).find(
        (geo) => geo.level === comparison.level && geo.label === comparisonLabel,
      );
      const summary = getCadastralLandAreaSummary(geography!.code, 2026, comparison.category);
      expect(summary?.totalAreaHa).not.toBeNull();
      expect(Math.abs((summary?.totalAreaHa as number) - comparison.publishedAreaHa)).toBeLessThanOrEqual(0.001);
    }
  });

  it("provides valid derived Belgium and German-speaking Community aggregates", () => {
    const belgium = getCadastralLandAreaSummary("01000", 2026, "6TOT");
    const germanSpeaking = getCadastralLandAreaSummary("germanSpeaking", 2026, "6TOT");
    expect(belgium?.totalAreaHa).toBeGreaterThan(0);
    expect(belgium?.totalAreaPermille).toBe(1000);
    expect(germanSpeaking?.totalAreaHa).toBeGreaterThan(0);
    expect(germanSpeaking?.totalAreaPermille).toBe(1000);

    const communityMunicipalities = getMunicipalities().filter((municipality) =>
      getHousingComparisonGeographies(municipality.id).some((geo) => geo.level === "community"),
    );
    expect(communityMunicipalities).toHaveLength(9);
    const communitySum = communityMunicipalities.reduce(
      (sum, municipality) => sum + (getCadastralLandAreaSummary(municipality.id, 2026, "6TOT")?.totalAreaHa ?? 0),
      0,
    );
    expect(Math.abs((germanSpeaking?.totalAreaHa ?? 0) - communitySum)).toBeLessThanOrEqual(0.001);
  });

  it("preserves nulls and does not fabricate pre-2018 observations", () => {
    expect(getCadastralLandAreaSummary("11001", 2026, "3TOT")?.totalAreaHa).toBeNull();
    expect(getCadastralLandAreaSummary("11001", 2026, "5TOT")?.parcelCount).toBeNull();
    expect(getCadastralLandAreaSummary("01000", 2026, "3TOT")?.totalAreaHa).toBeNull();
    expect(getCadastralLandAreaSummary("11001", 2017, "6TOT")).toBeUndefined();
  });

  it("provides the nine-year trend and the expected category groups", () => {
    const series = getCadastralLandAreaSeries("11001", "2TOT", "totalAreaHa");
    expect(series).toHaveLength(9);
    expect(series[0].year).toBe(2018);
    expect(series.at(-1)?.year).toBe(2026);
    expect(series.every((point) => typeof point.value === "number")).toBe(true);
    expect(getCadastralLandAreaCategories("unbuilt")).toHaveLength(10);
    expect(getCadastralLandAreaCategories("built")).toHaveLength(15);
  });

  it("reuses the established municipality comparison geography rules", () => {
    const brussels = getCadastralLandAreaComparisonGeographies("21001");
    expect(brussels.some((geo) => geo.level === "province")).toBe(false);
    expect(brussels.some((geo) => geo.level === "region")).toBe(true);
    expect(brussels.some((geo) => geo.level === "country")).toBe(true);

    const germanSpeaking = getCadastralLandAreaComparisonGeographies("63001");
    expect(germanSpeaking.some((geo) => geo.level === "community")).toBe(true);
  });
});
