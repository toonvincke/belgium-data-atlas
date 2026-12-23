import { describe, expect, it } from "vitest";

import { getIndicators } from "./indicators";
import { getLayerGroups, getLayers } from "./layers";
import { getThemeForMetric, getThemes } from "./themes";

describe("shared theme taxonomy", () => {
  it("assigns every statistic to a shared theme", () => {
    const themes = new Set(getThemes().map((theme) => theme.id));
    for (const indicator of getIndicators()) expect(themes.has(getThemeForMetric(indicator.id))).toBe(true);
  });

  it("uses the same theme identifiers for map layers and statistics", () => {
    const themes = new Set(getThemes().map((theme) => theme.id));
    for (const layer of getLayers()) if (layer.themeId) expect(themes.has(layer.themeId)).toBe(true);
    expect(getLayerGroups().map((group) => group.id)).toEqual(getThemes().map((theme) => theme.id));
  });

  it("places each themed map layer in exactly one group", () => {
    const ids = getLayerGroups().flatMap((group) => group.layers).map((layer) => layer.id);
    expect(new Set(ids).size).toBe(ids.length);
    expect(ids.sort()).toEqual(getLayers().filter((layer) => layer.themeId).map((layer) => layer.id).sort());
  });
});
