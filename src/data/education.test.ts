import { describe, expect, it } from "vitest";

import {
  getEducationContext,
  getEducationLatest,
  getEducationSeriesWithRegionFallback,
  EDUCATION_PROVINCES,
  EDUCATION_REGIONS,
  getLayers,
} from "@/data";

describe("Eurostat regional education indicators", () => {
  it("contains direct NUTS1 region and NUTS2 province geographies", () => {
    expect(EDUCATION_REGIONS).toHaveLength(3);
    expect(EDUCATION_PROVINCES).toHaveLength(10);
    const antwerp = getEducationContext("Antwerpen", "Vlaanderen");
    expect(antwerp.region.id).toBe("BE2");
    expect(antwerp.province?.id).toBe("BE21");
    const brussels = getEducationContext("Brussels Hoofdstedelijk Gewest", "Brussel");
    expect(brussels.region.id).toBe("BE1");
    expect(brussels.province).toBeUndefined();
  });

  it("contains annual 2013–2025 resident-based education attainment, early-leaver and lifelong-learning series", () => {
    for (const geography of [...EDUCATION_REGIONS, ...EDUCATION_PROVINCES]) {
      for (const level of ["low", "medium", "high"] as const) {
        const series = geography.attainment[level];
        expect(series.length).toBeGreaterThanOrEqual(10);
        expect(series.every((point) => point.value >= 0 && point.value <= 100)).toBe(true);
      }
    }
    for (const geography of EDUCATION_REGIONS) {
      expect(geography.earlyLeavers.length).toBeGreaterThanOrEqual(10);
      expect(geography.lifelongLearning.length).toBeGreaterThanOrEqual(10);
    }
  });

  it("preserves sparse provincial survey series and falls back to the published region", () => {
    const walloonBrabant = getEducationContext("Waals-Brabant", "Wallonië");
    expect(walloonBrabant.province?.earlyLeavers.length).toBeLessThan(5);
    const selected = getEducationSeriesWithRegionFallback(
      walloonBrabant.province?.earlyLeavers ?? [],
      walloonBrabant.region.earlyLeavers,
    );
    expect(selected.geography).toBe("region");
    expect(selected.series).toBe(walloonBrabant.region.earlyLeavers);
  });

  it("contains annual UOE enrolment by level and age, with transparent age-band totals", () => {
    for (const geography of [...EDUCATION_REGIONS, ...EDUCATION_PROVINCES]) {
      expect(geography.enrolmentByLevel.prePrimaryToTertiary.length).toBe(12);
      expect(geography.enrolmentByAge.age6to11.length).toBe(12);
      const total = getEducationLatest(geography.enrolmentByLevel.prePrimaryToTertiary)?.value;
      const ageTotal = [
        "under3", "age3to5", "age6to11", "age12to14", "age15to17",
        "age18to24", "age25to39", "age40plus", "unknown",
      ].reduce((sum, key) => sum + (getEducationLatest(geography.enrolmentByAge[key as keyof typeof geography.enrolmentByAge])?.value ?? 0), 0);
      expect(Math.abs((total ?? 0) - ageTotal) / Math.max(total ?? 0, 1)).toBeLessThan(0.001);
    }
  });

  it("publishes general/vocational orientation and participation at the correct geography", () => {
    for (const geography of [...EDUCATION_REGIONS, ...EDUCATION_PROVINCES]) {
      expect(geography.orientation.upperSecondaryGeneral.length).toBeGreaterThanOrEqual(10);
      expect(geography.orientation.upperSecondaryVocational.length).toBeGreaterThanOrEqual(10);
      const general = getEducationLatest(geography.orientation.upperSecondaryGeneral)?.value ?? 0;
      const vocational = getEducationLatest(geography.orientation.upperSecondaryVocational)?.value ?? 0;
      expect(Math.abs(general + vocational - 100)).toBeLessThan(0.2);
    }
    for (const geography of EDUCATION_REGIONS) {
      expect(geography.participationByAge.age4.length).toBe(12);
      expect(geography.participationByLevel.tertiary.length).toBe(12);
    }
    for (const geography of EDUCATION_PROVINCES) {
      expect(geography.participationByAge.age4).toEqual([]);
      expect(geography.participationByLevel.tertiary).toEqual([]);
    }
  });

  it("keeps the tertiary concentration index distinct from teacher capacity and adds no map layer", () => {
    for (const geography of [...EDUCATION_REGIONS, ...EDUCATION_PROVINCES]) {
      expect(geography.tertiaryStudentConcentration.length).toBe(12);
      expect(geography.tertiaryStudentConcentration.every((point) => point.value > 0)).toBe(true);
    }
    const ids = getLayers().map((layer) => layer.id);
    expect(ids).not.toContain("education");
    expect(ids).not.toContain("students");
    expect(ids).not.toContain("attainment");
  });
});
