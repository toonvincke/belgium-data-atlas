/**
 * Hand-simplified, schematic outline of Belgium as [lon, lat] pairs.
 * It is deliberately coarse and NOT survey-accurate: it only gives the map
 * canvas a recognisable shape. Replace with official boundary GeoJSON later.
 */
export const BELGIUM_OUTLINE: [number, number][] = [
  [2.55, 51.09], [2.9, 51.24], [3.12, 51.33], [3.37, 51.37], [3.38, 51.27], [3.52, 51.25],
  [3.8, 51.26], [3.98, 51.22], [4.22, 51.36], [4.43, 51.37], [4.47, 51.47], [4.67, 51.43],
  [4.77, 51.5], [4.84, 51.42], [5.04, 51.47], [5.12, 51.32], [5.24, 51.26], [5.48, 51.3],
  [5.57, 51.22], [5.84, 51.16], [5.79, 51.08], [5.72, 50.96], [5.65, 50.82], [5.7, 50.76],
  [5.9, 50.75], [6.02, 50.75], [6.12, 50.72], [6.27, 50.63], [6.2, 50.52], [6.37, 50.45],
  [6.4, 50.33], [6.18, 50.24], [6.13, 50.13], [5.97, 50.17], [5.89, 50.08], [5.74, 49.9],
  [5.74, 49.83], [5.9, 49.66], [5.82, 49.55], [5.47, 49.5], [5.4, 49.62], [5.16, 49.7],
  [4.87, 49.79], [4.88, 50.15], [4.7, 50.06], [4.45, 49.94], [4.15, 49.98], [4.14, 50.13],
  [4.2, 50.27], [4.03, 50.35], [3.71, 50.31], [3.66, 50.45], [3.52, 50.5], [3.29, 50.52],
  [3.25, 50.71], [3.15, 50.79], [2.9, 50.7], [2.63, 50.81], [2.6, 50.9],
];

export const MAP_WIDTH = 1000;
export const MAP_HEIGHT = 840;

/** Simple equirectangular projection into the map's viewBox. */
export function project(lon: number, lat: number): { x: number; y: number } {
  return { x: (lon - 2.4) * 241.7, y: (51.62 - lat) * 380 };
}
