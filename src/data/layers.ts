import type { LayerId, MapLayer } from "./types";

const LAYERS: MapLayer[] = [
  {
    id: "municipalities",
    label: "Municipalities",
    description: "Sample municipalities as selectable nodes.",
    proposedSource: "statbel",
  },
  {
    id: "population",
    label: "Population",
    description: "Halo sized by number of residents.",
    proposedSource: "statbel",
  },
  {
    id: "unemployment",
    label: "Unemployment",
    description: "Node colour from low to high rate.",
    proposedSource: "statbel",
  },
  {
    id: "rail",
    label: "Rail stations",
    description: "Station markers and schematic links.",
    proposedSource: "infrabel",
  },
  {
    id: "elections",
    label: "Election results",
    description: "Ring colour shows the leading list.",
    proposedSource: "elections",
  },
];

export const DEFAULT_LAYERS: LayerId[] = ["municipalities", "population", "rail"];

export function getLayers(): MapLayer[] {
  return LAYERS;
}

export function isLayerId(value: string): value is LayerId {
  return LAYERS.some((l) => l.id === value);
}
