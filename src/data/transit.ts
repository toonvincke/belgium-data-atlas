import stopCounts from "./generated/transit-stop-counts.json";

export type TransitOperator = "delijn" | "stibmivb" | "tec";

export interface TransitOperatorFeedMetadata {
  operator: TransitOperator;
  operatorLabel: string;
  feedUrl: string;
  feedUpdateDate: string;
  feedVersion: string | null;
  lastModified: string | null;
  zipBytes: number;
  stopsFile: string;
  sourceStopRows: number;
  selectedBelgianLocations: number;
  excludedLocationTypes: number;
  excludedOutsideBelgium: number;
}

export interface TransitStop {
  id: string;
  name: string;
  operator: TransitOperator;
  operatorLabel: string;
  lat: number;
  lon: number;
  municipalityId: string | null;
  stopCount: number;
}

export interface TransitStopsData {
  metadata: {
    publisher: string;
    license: string;
    attribution: string;
    sourceStopCount: number;
    uniqueMapLocationCount: number;
    unassignedStopCount: number;
    retrievedAt: string;
    operators: TransitOperatorFeedMetadata[];
  };
  stops: TransitStop[];
}

/** Feed-level publisher, licence and source-update metadata for visible attribution. */
export const TRANSIT_SOURCE_METADATA = stopCounts.metadata as typeof stopCounts.metadata & { operators: TransitOperatorFeedMetadata[] };

const COUNTS_BY_MUNICIPALITY = new Map(
  stopCounts.municipalities.map((row) => [row.id, row] as const),
);

export interface MunicipalityTransitCounts {
  total: number;
  delijn: number;
  stibmivb: number;
  tec: number;
}

export function getTransitStopCounts(municipalityId: string): MunicipalityTransitCounts {
  const row = COUNTS_BY_MUNICIPALITY.get(municipalityId);
  return {
    total: row?.total ?? 0,
    delijn: row?.delijn ?? 0,
    stibmivb: row?.stibmivb ?? 0,
    tec: row?.tec ?? 0,
  };
}

export function getTransitStopCount(municipalityId: string): number {
  return getTransitStopCounts(municipalityId).total;
}

let cache: Promise<TransitStopsData> | undefined;

/** Load static GTFS stop locations only when the user enables the transit overlay. */
export function loadTransitStops(): Promise<TransitStopsData> {
  cache ??= fetch(`${import.meta.env.BASE_URL}data/transit-stops.json`)
    .then((response) => {
      if (!response.ok) throw new Error(`Transit stops failed to load (${response.status})`);
      return response.json() as Promise<TransitStopsData>;
    })
    .catch((error: unknown) => {
      cache = undefined;
      throw error;
    });
  return cache;
}
