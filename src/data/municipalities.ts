import generated from "./generated/municipalities.json";
import type { Municipality, Region } from "./types";

/**
 * All Belgian municipalities (2025 list). Names, NIS codes, provinces, regions
 * and centre points are real and come from scripts/build-boundaries.py.
 */
const MUNICIPALITIES: Municipality[] = generated.map((g) => ({
  id: g.id,
  name: g.name,
  province: g.province,
  region: g.region as Region,
  lon: g.lon,
  lat: g.lat,
}));

const BY_ID = new Map(MUNICIPALITIES.map((m) => [m.id, m]));

export function getMunicipalities(): Municipality[] {
  return MUNICIPALITIES;
}

export function getMunicipality(id: string | undefined): Municipality | undefined {
  return id ? BY_ID.get(id) : undefined;
}

const REGIONS: Region[] = ["Vlaanderen", "Wallonië", "Brussel"];

export function getRegions(): Region[] {
  return REGIONS;
}

export function getRegion(value: string | undefined): Region | undefined {
  return REGIONS.find((r) => r === value);
}

/** Province names in alphabetical order, optionally only those of one region. */
export function getProvinces(region?: Region | undefined): string[] {
  const names = new Set(MUNICIPALITIES.filter((m) => !region || m.region === region).map((m) => m.province));
  return [...names].sort((a, b) => a.localeCompare(b, "nl"));
}

export interface MunicipalityFilter {
  region?: Region | undefined;
  province?: string | undefined;
  /** Free text matched against name, province and NIS code. */
  query?: string | undefined;
}

/** Whether a municipality passes the region, province and text filters. */
export function matchesFilter(m: Municipality, filter: MunicipalityFilter): boolean {
  const q = (filter.query ?? "").trim().toLowerCase();
  return (
    (!filter.region || m.region === filter.region) &&
    (!filter.province || m.province === filter.province) &&
    (!q || `${m.name} ${m.province} ${m.id}`.toLowerCase().includes(q))
  );
}

/** Municipalities passing the filter, sorted by name. */
export function filterMunicipalities(filter: MunicipalityFilter): Municipality[] {
  return MUNICIPALITIES.filter((m) => matchesFilter(m, filter)).sort((a, b) => a.name.localeCompare(b.name, "nl"));
}
