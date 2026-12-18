import type { RailLink } from "./types";

/**
 * Schematic rail connections between the sample municipalities.
 * These are illustrative straight links for the prototype, NOT the Infrabel
 * network geometry and not a statement about actual lines or services.
 */
const LINKS: RailLink[] = [
  { from: "brussels", to: "leuven" },
  { from: "leuven", to: "liege" },
  { from: "liege", to: "eupen" },
  { from: "brussels", to: "mechelen" },
  { from: "mechelen", to: "antwerp" },
  { from: "antwerp", to: "turnhout" },
  { from: "brussels", to: "aalst" },
  { from: "aalst", to: "ghent" },
  { from: "ghent", to: "bruges" },
  { from: "bruges", to: "ostend" },
  { from: "ghent", to: "kortrijk" },
  { from: "kortrijk", to: "tournai" },
  { from: "tournai", to: "mons" },
  { from: "mons", to: "charleroi" },
  { from: "charleroi", to: "namur" },
  { from: "namur", to: "liege" },
  { from: "brussels", to: "wavre" },
  { from: "wavre", to: "namur" },
  { from: "namur", to: "dinant" },
  { from: "namur", to: "arlon" },
  { from: "leuven", to: "hasselt" },
  { from: "hasselt", to: "genk" },
  { from: "hasselt", to: "liege" },
  { from: "antwerp", to: "ghent" },
  { from: "brussels", to: "charleroi" },
];

export function getRailLinks(): RailLink[] {
  return LINKS;
}

export function getRailNeighbours(municipalityId: string): string[] {
  return LINKS.flatMap((l) =>
    l.from === municipalityId ? [l.to] : l.to === municipalityId ? [l.from] : [],
  );
}

export function hasStation(municipalityId: string): boolean {
  return getRailNeighbours(municipalityId).length > 0;
}
