import { describe, expect, it } from "vitest";

import { getDatasets, getFillLayer, getLayerRows, getMunicipalities, toggleLayer, getRailLinks, getSeries, getIndicators, getMunicipality, pearson, YEARS } from "@/data";

describe("demo data modules", () => {
  it("computes a Pearson correlation", () => {
    expect(pearson([1, 2, 3, 4], [2, 4, 6, 8]).r).toBeCloseTo(1);
    expect(pearson([1, 2, 3, 4], [8, 6, 4, 2]).r).toBeCloseTo(-1);
    expect(pearson([1, 2, 3], [5, 5, 5]).r).toBe(0);
  });

  it("has a full series for every municipality and indicator", () => {
    for (const m of getMunicipalities()) {
      for (const ind of getIndicators()) {
        expect(getSeries(m.id, ind.id).map((p) => p.year)).toEqual([...YEARS]);
      }
    }
  });

  it("only links municipalities that exist", () => {
    for (const l of getRailLinks()) {
      expect(getMunicipality(l.from)).toBeDefined();
      expect(getMunicipality(l.to)).toBeDefined();
    }
  });

  it("lists every Belgian municipality once", () => {
    const all = getMunicipalities();
    expect(all).toHaveLength(565);
    expect(new Set(all.map((m) => m.id)).size).toBe(565);
    expect(getLayerRows("population")).toHaveLength(565);
  });

  it("keeps only one colour layer on at a time", () => {
    const next = toggleLayer(["municipalities", "population", "rail"], "unemployment");
    expect(next).toEqual(["municipalities", "rail", "unemployment"]);
    expect(getFillLayer(next)).toBe("unemployment");
    expect(toggleLayer(next, "unemployment")).toEqual(["municipalities", "rail"]);
    expect(toggleLayer(["population"], "rail")).toEqual(["population", "rail"]);
  });

  it("covers the three proposed sources in the catalogue", () => {
    expect(new Set(getDatasets().map((d) => d.source))).toEqual(new Set(["statbel", "infrabel", "elections"]));
  });
});
