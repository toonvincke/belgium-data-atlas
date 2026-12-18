import type { MunicipalityShape } from "./types";

export const MAP_WIDTH = 1000;
export const MAP_HEIGHT = 840;

export const BOUNDARY_NOTE = "Gemeentegrenzen ©NGI-IGN, 2025 · CC BY 4.0";

/** Simple equirectangular projection into the map's viewBox. */
export function project(lon: number, lat: number): { x: number; y: number } {
  return { x: (lon - 2.4) * 241.7, y: (51.62 - lat) * 380 };
}

type Ring = [number, number][];
interface BoundaryFile {
  features: {
    properties: { id: string };
    geometry: { type: "Polygon"; coordinates: Ring[] } | { type: "MultiPolygon"; coordinates: Ring[][] };
  }[];
}

function ringPath(ring: Ring): string {
  let d = "";
  ring.forEach(([lon, lat], i) => {
    const p = project(lon, lat);
    d += `${i === 0 ? "M" : "L"}${p.x.toFixed(2)} ${p.y.toFixed(2)}`;
  });
  return `${d}Z`;
}

let cache: Promise<MunicipalityShape[]> | undefined;

/**
 * Municipality outlines, read once from the static file public/data/municipalities.geojson
 * (same origin, so it works on any static host). Call from the browser only.
 */
export function loadMunicipalityShapes(): Promise<MunicipalityShape[]> {
  cache ??= fetch(`${import.meta.env.BASE_URL}data/municipalities.geojson`)
    .then((res) => {
      if (!res.ok) throw new Error(`Boundary file failed to load (${res.status})`);
      return res.json() as Promise<BoundaryFile>;
    })
    .then((file) =>
      file.features.map((f) => ({
        id: f.properties.id,
        d: (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates)
          .flatMap((polygon) => polygon.map(ringPath))
          .join(""),
      })),
    )
    .catch((error: unknown) => {
      cache = undefined;
      throw error;
    });
  return cache;
}
