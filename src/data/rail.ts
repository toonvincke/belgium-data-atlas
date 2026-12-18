import type { RailLink } from "./types";

/**
 * Schematic rail connections between a small sample of municipalities (NIS codes).
 * These are illustrative straight links for the prototype, NOT the Infrabel
 * network geometry and not a statement about actual lines or services.
 */
const LINKS: RailLink[] = [
  { from: "21004", to: "24062" },
  { from: "24062", to: "62063" },
  { from: "62063", to: "63023" },
  { from: "21004", to: "12025" },
  { from: "12025", to: "11002" },
  { from: "11002", to: "13040" },
  { from: "21004", to: "41002" },
  { from: "41002", to: "44021" },
  { from: "44021", to: "31005" },
  { from: "31005", to: "35013" },
  { from: "44021", to: "34022" },
  { from: "34022", to: "57081" },
  { from: "57081", to: "53053" },
  { from: "53053", to: "52011" },
  { from: "52011", to: "92094" },
  { from: "92094", to: "62063" },
  { from: "21004", to: "25112" },
  { from: "25112", to: "92094" },
  { from: "92094", to: "91034" },
  { from: "92094", to: "81001" },
  { from: "24062", to: "71072" },
  { from: "71072", to: "71016" },
  { from: "71072", to: "62063" },
  { from: "11002", to: "44021" },
  { from: "21004", to: "52011" },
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
