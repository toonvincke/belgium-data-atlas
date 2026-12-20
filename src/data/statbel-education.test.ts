import { describe, expect, it } from "vitest";

import {
  getMunicipalities,
  getStatbelEducationContext,
  getStatbelEducationMunicipality,
  getStatbelNeetSeries,
  getStatbelLifelongLearningSeries,
  STATBEL_EDUCATION_METADATA,
} from "@/data";

describe("Statbel municipal educational attainment", () => {
  it("covers all current municipalities with complete annual 2011–2023 data", () => {
    const municipalities = getMunicipalities();
    expect(municipalities).toHaveLength(565);
    expect(STATBEL_EDUCATION_METADATA.attainmentYears).toEqual(
      Array.from({ length: 13 }, (_, index) => 2011 + index),
    );

    for (const municipality of municipalities) {
      const record = getStatbelEducationMunicipality(municipality.id);
      expect(record).toBeDefined();
      expect(record?.values.map((point) => point.year)).toEqual(
        STATBEL_EDUCATION_METADATA.attainmentYears,
      );
      for (const point of record?.values ?? []) {
        expect(point.total).toBe(point.low + point.medium + point.high + point.unknown);
        expect(point.knownTotal).toBe(point.low + point.medium + point.high);
        expect(point.lowShare + point.mediumShare + point.highShare).toBeCloseTo(100, 0);
        expect(point.unknownShare).toBeGreaterThanOrEqual(0);
        expect(point.unknownShare).toBeLessThanOrEqual(100);
      }
    }
  });

  it("provides municipality, province and region context without inventing municipal values", () => {
    const aartselaar = getStatbelEducationContext("11001", "Antwerpen", "Vlaanderen");
    expect(aartselaar.municipality?.name).toBe("Aartselaar");
    expect(aartselaar.province?.name).toBe("Antwerpen");
    expect(aartselaar.region.name).toBe("Vlaanderen");

    const brussels = getStatbelEducationContext(
      "21001",
      "Brussels Hoofdstedelijk Gewest",
      "Brussel",
    );
    expect(brussels.municipality).toBeDefined();
    expect(brussels.province).toBeUndefined();
    expect(brussels.region.name).toBe("Brussel");
  });

  it("retains the 2025 cross-province merger adjustment and source reconciliation notes", () => {
    expect(STATBEL_EDUCATION_METADATA.attainmentGeography).toContain(
      "Beveren-Kruibeke-Zwijndrecht",
    );
    expect(STATBEL_EDUCATION_METADATA.attainmentValidation).toContain(
      "581 bronmunicipaliteiten",
    );
  });

  it("exposes Statbel's regional NEET series only from the comparable 2021 methodology onward", () => {
    for (const region of ["Vlaanderen", "Wallonië", "Brussel"] as const) {
      const series = getStatbelNeetSeries(region);
      expect(series.map((point) => point.year)).toEqual([2021, 2022, 2023, 2024, 2025]);
      expect(series.every((point) => point.value >= 0 && point.value <= 100)).toBe(true);
    }
  });

  it("keeps the Statbel 12-month lifelong-learning series on the 2024+ side of its methodology break", () => {
    for (const region of ["Vlaanderen", "Wallonië", "Brussel"] as const) {
      const series = getStatbelLifelongLearningSeries(region);
      expect(series.map((point) => point.year)).toEqual([2024, 2025]);
      expect(series.every((point) => point.value >= 0 && point.value <= 100)).toBe(true);
    }
  });
});
