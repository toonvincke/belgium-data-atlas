import { hash01 } from "./demo";
import generated from "./generated/municipalities.json";
import type { Municipality, Region } from "./types";

/**
 * All Belgian municipalities (2025 list). Names, NIS codes, provinces, regions
 * and centre points are real and come from scripts/build-boundaries.py.
 * The size class is NOT real: it only steers the generated demo values.
 */
const FEATURED_SIZE: Record<string, Municipality["sizeClass"]> = {
  "21004": 5, "11002": 5,
  "44021": 4, "52011": 4, "62063": 4,
  "31005": 3, "92094": 3, "24062": 3, "53053": 3, "41002": 3, "12025": 3, "34022": 3,
  "71072": 3, "35013": 3, "57081": 3, "71016": 3,
  "13040": 2, "25112": 2, "81001": 2,
  "63023": 1, "82039": 1, "91034": 1,
};

function demoSizeClass(id: string): Municipality["sizeClass"] {
  const featured = FEATURED_SIZE[id];
  if (featured) return featured;
  const n = hash01(`${id}:size`);
  return n < 0.7 ? 1 : 2;
}

const MUNICIPALITIES: Municipality[] = generated.map((g) => ({
  id: g.id,
  name: g.name,
  province: g.province,
  region: g.region as Region,
  lon: g.lon,
  lat: g.lat,
  sizeClass: demoSizeClass(g.id),
}));

const BY_ID = new Map(MUNICIPALITIES.map((m) => [m.id, m]));

export function getMunicipalities(): Municipality[] {
  return MUNICIPALITIES;
}

export function getMunicipality(id: string | undefined): Municipality | undefined {
  return id ? BY_ID.get(id) : undefined;
}
