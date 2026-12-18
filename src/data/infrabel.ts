import stationCounts from "./generated/infrabel-station-counts.json";

type Coordinate = [number, number];

export interface InfrabelLine {
  id: string;
  lineNumber: number | null;
  lineCode: string | null;
  trackCode: string | null;
  trackName: string | null;
  paths: Coordinate[][];
}

export interface InfrabelStation {
  id: string;
  name: string;
  type: "station" | "stop";
  classification: string;
  taftapCode: string | null;
  lon: number;
  lat: number;
  municipalityId: string | null;
}

export interface InfrabelNetwork {
  metadata: {
    publisher: string;
    license: string;
    locationCaveat: string;
    trackFeatureCount: number;
    stationAndStopCount: number;
  };
  lines: InfrabelLine[];
  stations: InfrabelStation[];
}

const STATION_COUNTS = new Map(
  stationCounts.municipalities.map((row) => [row.id, row.stationAndStopCount] as const),
);

let cache: Promise<InfrabelNetwork> | undefined;

/** Number of Infrabel operational points (stations and stops) assigned to a municipality. */
export function getRailStationCount(municipalityId: string): number {
  return STATION_COUNTS.get(municipalityId) ?? 0;
}

/** Load the static, simplified Infrabel network once; compatible with static hosting. */
export function loadInfrabelNetwork(): Promise<InfrabelNetwork> {
  cache ??= fetch(`${import.meta.env.BASE_URL}data/infrabel-network.json`)
    .then((response) => {
      if (!response.ok) throw new Error(`Infrabel network failed to load (${response.status})`);
      return response.json() as Promise<InfrabelNetwork>;
    })
    .catch((error: unknown) => {
      cache = undefined;
      throw error;
    });
  return cache;
}
