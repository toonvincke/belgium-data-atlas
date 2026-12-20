import { describe, expect, it } from "vitest";

import {
  EDUCATION_ATTAINMENT_BELGIUM,
  EDUCATION_ATTAINMENT_LATEST_YEAR,
  EDUCATION_ATTAINMENT_MUNICIPALITIES,
  EDUCATION_ATTAINMENT_PROVINCES,
  EDUCATION_ATTAINMENT_REGIONS,
  EDUCATION_ATTAINMENT_YEARS,
  REGIONAL_EDUCATION_INDICATORS,
  getEducationAttainmentContext,
  getEducationAttainmentLatest,
  getEducationAttainmentSeries,
  getLayers,
  getRegionalEducationIndicatorLatest,
  getRegionalEducationIndicatorSeries,
} from "@/data";

describe("Statbel education indicators", () => {
  it("provides complete 2011–2023 educational-attainment series for all current municipalities", () => {
    expect(EDUCATION_ATTAINMENT_MUNICIPALITIES).toHaveLength(565);
    expect(EDUCATION_ATTAINMENT_YEARS).toEqual(Array.from({ length: 13 }, (_, index) => 2011 + index));
    expect(EDUCATION_ATTAINMENT_LATEST_YEAR).toBe(2023);

    for (const geography of [
      ...EDUCATION_ATTAINMENT_MUNICIPALITIES,
      ...EDUCATION_ATTAINMENT_PROVINCES,
      ...EDUCATION_ATTAINMENT_REGIONS,
      EDUCATION_ATTAINMENT_BELGIUM,
    ]) {
      const series = getEducationAttainmentSeries(geography);
      expect(series.map((point) => point.year)).toEqual(EDUCATION_ATTAINMENT_YEARS);
      for (const point of series) {
        expect(point.total).toBe(point.knownTotal + point.unknown);
        expect(point.highShare + point.mediumShare + point.lowShare).toBeCloseTo(100, 0);
        expect(point.unknownShare).toBeGreaterThanOrEqual(0);
        expect(point.unknownShare).toBeLessThanOrEqual(100);
        expect(point.highShare).toBeGreaterThanOrEqual(0);
        expect(point.highShare).toBeLessThanOrEqual(100);
      }
    }
  });

  it("reproduces Statbel's published 2021 higher-education shares", () => {
    const expected = {
      België: 36.7,
      Vlaanderen: 37.7,
      Wallonië: 33.4,
      Brussel: 41.6,
    };
    const geographies = [
      EDUCATION_ATTAINMENT_BELGIUM,
      ...EDUCATION_ATTAINMENT_REGIONS,
    ];
    for (const geography of geographies) {
      const point = getEducationAttainmentSeries(geography).find((item) => item.year === 2021);
      expect(point?.highShare).toBeCloseTo(expected[geography.name as keyof typeof expected], 1);
    }
  });

  it("maps municipal attainment to the correct current province and region", () => {
    const antwerp = getEducationAttainmentContext("11002");
    expect(antwerp?.municipality.name).toBe("Antwerpen");
    expect(antwerp?.province?.name).toBe("Antwerpen");
    expect(antwerp?.region.name).toBe("Vlaanderen");

    const beveren = getEducationAttainmentContext("46030");
    expect(beveren?.province?.name).toBe("Oost-Vlaanderen");
    expect(beveren?.region.name).toBe("Vlaanderen");

    const brussels = getEducationAttainmentContext("21004");
    expect(brussels?.province).toBeUndefined();
    expect(brussels?.region.name).toBe("Brussel");
  });

  it("includes the latest official regional early-leaver, NEET and lifelong-learning indicators", () => {
    expect(getRegionalEducationIndicatorLatest("earlySchoolLeavers", "Vlaanderen")).toEqual({ year: 2025, value: 5.5 });
    expect(getRegionalEducationIndicatorLatest("earlySchoolLeavers", "Wallonië")).toEqual({ year: 2025, value: 9.8 });
    expect(getRegionalEducationIndicatorLatest("earlySchoolLeavers", "Brussel")).toEqual({ year: 2025, value: 8.8 });

    expect(getRegionalEducationIndicatorLatest("neet15to29", "Vlaanderen")).toEqual({ year: 2025, value: 7.3 });
    expect(getRegionalEducationIndicatorLatest("neet15to29", "Wallonië")).toEqual({ year: 2025, value: 13.1 });
    expect(getRegionalEducationIndicatorLatest("neet15to29", "Brussel")).toEqual({ year: 2025, value: 12.8 });

    expect(getRegionalEducationIndicatorLatest("lifelongLearning12Months", "Vlaanderen")).toEqual({ year: 2025, value: 45 });
    expect(getRegionalEducationIndicatorLatest("lifelongLearning12Months", "Wallonië")).toEqual({ year: 2025, value: 32.6 });
    expect(getRegionalEducationIndicatorLatest("lifelongLearning12Months", "Brussel")).toEqual({ year: 2025, value: 40.8 });
  });

  it("records methodological breaks and keeps education indicators off the map-layer catalogue", () => {
    expect(REGIONAL_EDUCATION_INDICATORS.earlySchoolLeavers.breakYears).toContain(2021);
    expect(REGIONAL_EDUCATION_INDICATORS.neet15to29.breakYears).toContain(2021);
    expect(REGIONAL_EDUCATION_INDICATORS.lifelongLearning12Months.breakYears).toEqual([2024]);
    expect(getRegionalEducationIndicatorSeries("earlySchoolLeavers", "Vlaanderen").at(-1)?.year).toBe(2025);
    expect(getLayers().some((layer) => String(layer.id) === "educationAttainment")).toBe(false);
  });

  it("exposes the latest municipality-level value for the profile", () => {
    const context = getEducationAttainmentContext("21004");
    expect(context).toBeDefined();
    expect(getEducationAttainmentLatest(context!.municipality)?.year).toBe(2023);
  });
});
