import { describe, expect, it } from "vitest";

import {
  getLayers,
  getPovertyContext,
  getPovertyLatest,
  getPovertySeries,
  POVERTY_BELGIUM,
  POVERTY_INDICATORS,
  POVERTY_PROVINCES,
  POVERTY_REGIONS,
} from "@/data";

describe("Statbel EU-SILC poverty and inequality indicators", () => {
  it("contains five annual observations for all published regional and national indicators", () => {
    expect(POVERTY_INDICATORS).toHaveLength(6);
    expect(POVERTY_REGIONS).toHaveLength(3);
    for (const geography of [...POVERTY_REGIONS, POVERTY_BELGIUM]) {
      for (const indicator of POVERTY_INDICATORS) {
        const series = getPovertySeries(indicator.id, geography);
        expect(series.map((point) => point.year)).toEqual([2021, 2022, 2023, 2024, 2025]);
        expect(series.every((point) => Number.isFinite(point.value))).toBe(true);
      }
    }
  });

  it("contains province values only for the four published poverty indicators", () => {
    expect(POVERTY_PROVINCES).toHaveLength(10);
    for (const province of POVERTY_PROVINCES) {
      for (const indicator of POVERTY_INDICATORS) {
        const series = getPovertySeries(indicator.id, province);
        if (indicator.provinceAvailable) {
          expect(series.map((point) => point.year)).toEqual([2021, 2022, 2023, 2024, 2025]);
        } else {
          expect(series).toEqual([]);
        }
      }
    }
  });

  it("maps municipality provinces and Brussels to the published geography", () => {
    const antwerp = getPovertyContext("Antwerpen", "Vlaanderen");
    expect(antwerp.province?.name).toBe("Antwerpen");
    expect(antwerp.region.name).toBe("Vlaanderen");

    const brussels = getPovertyContext("Brussels Hoofdstedelijk Gewest", "Brussel");
    expect(brussels.province).toBeUndefined();
    expect(brussels.region.name).toBe("Brussel");
  });

  it("matches the 2025 national and regional reference values", () => {
    expect(getPovertyLatest("arope", POVERTY_BELGIUM)?.value).toBe(16.5);
    expect(getPovertyLatest("arop", POVERTY_BELGIUM)?.value).toBe(10.9);
    expect(getPovertyLatest("lwi", POVERTY_BELGIUM)?.value).toBe(11.0);
    expect(getPovertyLatest("smsd", POVERTY_BELGIUM)?.value).toBe(4.9);
    expect(getPovertyLatest("gini", POVERTY_BELGIUM)?.value).toBe(23.4);
    expect(getPovertyLatest("s80s20", POVERTY_BELGIUM)?.value).toBe(3.3);

    expect(getPovertyLatest("arope", getPovertyContext("Antwerpen", "Vlaanderen").region)?.value).toBe(11.4);
    expect(getPovertyLatest("arope", getPovertyContext("Henegouwen", "Wallonië").region)?.value).toBe(20.0);
    expect(getPovertyLatest("arope", getPovertyContext(undefined, "Brussel").region)?.value).toBe(33.6);
  });

  it("keeps poverty and inequality measures out of municipal map layers", () => {
    const ids = getLayers().map((layer) => layer.id);
    expect(ids).not.toContain("poverty");
    expect(ids).not.toContain("inequality");
    expect(ids).not.toContain("arope");
  });
});
