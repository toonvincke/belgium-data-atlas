import type { Municipality } from "./types";

/**
 * A small sample of Belgian municipalities for the prototype.
 * Names, provinces and regions are real; positions are approximate and only
 * used to place nodes on the schematic map. No boundaries are included.
 */
const MUNICIPALITIES: Municipality[] = [
  { id: "brussels", name: "City of Brussels", province: "Brussels-Capital Region", region: "Brussels", lon: 4.35, lat: 50.85, sizeClass: 5, labelSide: "bottom" },
  { id: "antwerp", name: "Antwerp", province: "Antwerp", region: "Flanders", lon: 4.4, lat: 51.22, sizeClass: 5, labelSide: "left" },
  { id: "ghent", name: "Ghent", province: "East Flanders", region: "Flanders", lon: 3.72, lat: 51.05, sizeClass: 4, labelSide: "top" },
  { id: "charleroi", name: "Charleroi", province: "Hainaut", region: "Wallonia", lon: 4.44, lat: 50.41, sizeClass: 4, labelSide: "bottom" },
  { id: "liege", name: "Liège", province: "Liège", region: "Wallonia", lon: 5.57, lat: 50.63, sizeClass: 4, labelSide: "bottom" },
  { id: "bruges", name: "Bruges", province: "West Flanders", region: "Flanders", lon: 3.22, lat: 51.21, sizeClass: 3, labelSide: "right" },
  { id: "namur", name: "Namur", province: "Namur", region: "Wallonia", lon: 4.87, lat: 50.47, sizeClass: 3, labelSide: "right" },
  { id: "leuven", name: "Leuven", province: "Flemish Brabant", region: "Flanders", lon: 4.7, lat: 50.88, sizeClass: 3, labelSide: "right" },
  { id: "mons", name: "Mons", province: "Hainaut", region: "Wallonia", lon: 3.95, lat: 50.45, sizeClass: 3, labelSide: "bottom" },
  { id: "aalst", name: "Aalst", province: "East Flanders", region: "Flanders", lon: 4.04, lat: 50.94, sizeClass: 3, labelSide: "bottom" },
  { id: "mechelen", name: "Mechelen", province: "Antwerp", region: "Flanders", lon: 4.48, lat: 51.03, sizeClass: 3, labelSide: "right" },
  { id: "kortrijk", name: "Kortrijk", province: "West Flanders", region: "Flanders", lon: 3.26, lat: 50.83, sizeClass: 3, labelSide: "right" },
  { id: "hasselt", name: "Hasselt", province: "Limburg", region: "Flanders", lon: 5.34, lat: 50.93, sizeClass: 3, labelSide: "bottom" },
  { id: "ostend", name: "Ostend", province: "West Flanders", region: "Flanders", lon: 2.92, lat: 51.23, sizeClass: 3, labelSide: "bottom" },
  { id: "tournai", name: "Tournai", province: "Hainaut", region: "Wallonia", lon: 3.39, lat: 50.61, sizeClass: 3, labelSide: "right" },
  { id: "genk", name: "Genk", province: "Limburg", region: "Flanders", lon: 5.5, lat: 50.97, sizeClass: 3, labelSide: "top" },
  { id: "turnhout", name: "Turnhout", province: "Antwerp", region: "Flanders", lon: 4.94, lat: 51.32, sizeClass: 2, labelSide: "bottom" },
  { id: "wavre", name: "Wavre", province: "Walloon Brabant", region: "Wallonia", lon: 4.61, lat: 50.72, sizeClass: 2, labelSide: "right" },
  { id: "arlon", name: "Arlon", province: "Luxembourg", region: "Wallonia", lon: 5.82, lat: 49.68, sizeClass: 2, labelSide: "left" },
  { id: "eupen", name: "Eupen", province: "Liège", region: "Wallonia", lon: 6.04, lat: 50.63, sizeClass: 1, labelSide: "top" },
  { id: "bastogne", name: "Bastogne", province: "Luxembourg", region: "Wallonia", lon: 5.72, lat: 50.0, sizeClass: 1, labelSide: "left" },
  { id: "dinant", name: "Dinant", province: "Namur", region: "Wallonia", lon: 4.91, lat: 50.26, sizeClass: 1, labelSide: "right" },
];

const BY_ID = new Map(MUNICIPALITIES.map((m) => [m.id, m]));

export function getMunicipalities(): Municipality[] {
  return MUNICIPALITIES;
}

export function getMunicipality(id: string | undefined): Municipality | undefined {
  return id ? BY_ID.get(id) : undefined;
}
