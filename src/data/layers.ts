import { getElectionLists, getElectionResult } from "./elections";
import { formatValue, getIndicator, getValue } from "./indicators";
import { getMunicipalities } from "./municipalities";
import { hasStation } from "./rail";
import type { LayerId, LayerRow, MapLayer } from "./types";

const LAYERS: MapLayer[] = [
  {
    id: "municipalities",
    label: "Municipalities",
    kind: "overlay",
    description: "Boundaries and names of all Belgian municipalities.",
    proposedSource: "statbel",
  },
  {
    id: "population",
    label: "Population",
    kind: "fill",
    description: "Municipalities shaded by number of residents.",
    proposedSource: "statbel",
  },
  {
    id: "unemployment",
    label: "Unemployment",
    kind: "fill",
    description: "Municipalities shaded by unemployment rate.",
    proposedSource: "statbel",
  },
  {
    id: "rail",
    label: "Rail stations",
    kind: "overlay",
    description: "Markers and schematic links for a small sample of stations.",
    proposedSource: "infrabel",
  },
  {
    id: "elections",
    label: "Election results",
    kind: "fill",
    description: "Municipalities coloured by the leading list of a fictional sample election.",
    proposedSource: "elections",
  },
];

export const DEFAULT_LAYERS: LayerId[] = ["municipalities", "population"];

export function getLayers(): MapLayer[] {
  return LAYERS;
}

export function getLayer(id: string | undefined): MapLayer | undefined {
  return LAYERS.find((l) => l.id === id);
}

export function isLayerId(value: string): value is LayerId {
  return LAYERS.some((l) => l.id === value);
}

/** The layer that colours the municipalities, if any (the last one switched on wins). */
export function getFillLayer(active: readonly LayerId[]): LayerId | undefined {
  return [...active].reverse().find((id) => getLayer(id)?.kind === "fill");
}

/** Switch a layer on or off. Turning on a colour layer turns the other colour layers off. */
export function toggleLayer(active: readonly LayerId[], id: LayerId): LayerId[] {
  if (active.includes(id)) return active.filter((l) => l !== id);
  const keep = getLayer(id)?.kind === "fill" ? active.filter((l) => getLayer(l)?.kind !== "fill") : active;
  return [...keep, id];
}

/** Heading of the value column in a layer's full list; undefined when the layer has no value. */
export function getLayerColumn(id: LayerId): string | undefined {
  switch (id) {
    case "municipalities":
      return undefined;
    case "population":
      return "Population";
    case "unemployment":
      return "Unemployment rate";
    case "rail":
      return "Station";
    case "elections":
      return "Leading list";
  }
}

/** Every municipality with what the given layer shows for it. */
export function getLayerRows(id: LayerId): LayerRow[] {
  const lists = getElectionLists();
  return getMunicipalities().map((municipality) => {
    const mId = municipality.id;
    switch (id) {
      case "municipalities":
        return { municipality, value: undefined, sortValue: 0 };
      case "population":
      case "unemployment": {
        const indicator = getIndicator(id);
        const v = getValue(mId, id);
        const text = indicator ? formatValue(indicator, v) : "–";
        return { municipality, value: id === "unemployment" ? `${text} %` : text, sortValue: v ?? 0 };
      }
      case "rail": {
        const station = hasStation(mId);
        return { municipality, value: station ? "Sample station" : "–", sortValue: station ? 1 : 0 };
      }
      case "elections": {
        const result = getElectionResult(mId);
        const share = result?.shares.find((s) => s.listId === result.leadingListId)?.share ?? 0;
        const label = lists.find((l) => l.id === result?.leadingListId)?.label ?? "–";
        return { municipality, value: `${label} · ${share.toFixed(1)}%`, sortValue: share };
      }
    }
  });
}
