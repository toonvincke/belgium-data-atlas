import { getElectionLists, getElectionListsByType, getElectionResult, getElectionResultByType } from "./elections";
import { formatValue, getIndicator, getValue } from "./indicators";
import { getMunicipalities } from "./municipalities";
import { getRailStationCount } from "./infrabel";
import { getTransitStopCount } from "./transit";
import type { LayerGroup, LayerId, LayerRow, MapLayer } from "./types";

const LAYERS: MapLayer[] = [
  {
    id: "municipalities",
    label: "Steden en gemeenten",
    kind: "overlay",
    description: "2025-gemeentegrenzen van NGI-IGN, vereenvoudigd voor de kaartweergave.",
    proposedSource: "ngi",
  },
  {
    id: "population",
    label: "Bevolking",
    kind: "fill",
    description: "Officiële Statbel-bevolking op 1 januari 2026: gemeenten ingekleurd volgens het aantal inwoners. De tijdreeks loopt van 1992 tot 2026.",
    proposedSource: "statbel",
  },
  {
    id: "density",
    label: "Bevolkingsdichtheid",
    kind: "fill",
    description: "Officiële Statbel-bevolkingsdichtheid per km² op 1 januari. De historische tijdreeks loopt van 1992 tot 2026 en houdt rekening met de oppervlakte per jaar.",
    proposedSource: "statbel",
  },
  {
    id: "density",
    label: "Bevolkingsdichtheid",
    kind: "fill",
    description: "Officiële Statbel-bevolkingsdichtheid per km² op 1 januari. De historische tijdreeks loopt van 1992 tot 2026 en houdt rekening met de oppervlakte per jaar.",
    proposedSource: "statbel",
  },
  {
    id: "medianAge",
    label: "Mediane leeftijd",
    kind: "fill",
    description: "Statbel-mediane leeftijd per gemeente, berekend uit de leeftijdsverdeling op 1 januari 2026.",
    proposedSource: "statbel",
  },
  {
    id: "income",
    label: "Welvaartsindex",
    kind: "fill",
    description: "Statbel-welvaartsindex op basis van het gemiddeld fiscaal inkomen per inwoner in 2024. België = 100.",
    proposedSource: "statbel",
  },
  {
    id: "unemployment",
    label: "RVA-werkzoekenden",
    kind: "fill",
    description: "Gemeenten ingekleurd volgens het jaargemiddelde van RVA-werkzoekende uitkeringsgerechtigde volledig werklozen (UVW-WZ). Dit is een aantal, geen werkloosheidsgraad; 2026 t/m oktober.",
    proposedSource: "rva",
  },
  {
    id: "employmentRate",
    label: "Werkgelegenheidsgraad",
    kind: "fill",
    description: "Statbel Census 2021: werkende bevolking als aandeel van alle 20-64-jarigen.",
    proposedSource: "statbel",
  },
  {
    id: "censusUnemploymentRate",
    label: "Werkloosheidsgraad",
    kind: "fill",
    description: "Statbel Census 2021: werklozen als aandeel van de actieve bevolking van 15-64 jaar.",
    proposedSource: "statbel",
  },
  {
    id: "rail",
    label: "Spoorwegnet & stations",
    kind: "overlay",
    description: "Infrabel-hoofdsporen in exploitatie en operationele stations/stopplaatsen. De puntlocaties zijn indicatief.",
    proposedSource: "infrabel",
  },
  {
    id: "transitStops",
    label: "OV-haltes",
    kind: "overlay",
    description: "Stoplocaties van De Lijn, MIVB/STIB en TEC. Alleen haltes en stations; geen dienstregelingen of reistijden.",
    proposedSource: "mobility",
  },
  {
    id: "elections",
    label: "Kamerverkiezingen",
    kind: "fill",
    description: "Officiële federale Kamerverkiezingen van 2019 en 2024, geaggregeerd naar de huidige 565 gemeenten. Kleur = grootste lijst in 2024.",
    proposedSource: "elections",
  },
  {
    id: "electionsEuropean",
    label: "Europese verkiezingen",
    kind: "fill",
    description: "Officiële verkiezingen voor het Europees Parlement van 9 juni 2024, geharmoniseerd naar de huidige 565 gemeenten.",
    proposedSource: "elections",
  },
  {
    id: "electionsRegional",
    label: "Regionale verkiezingen",
    kind: "fill",
    description: "Officiële resultaten van het Vlaams, Waals en Brussels Hoofdstedelijk Parlement van 9 juni 2024. Elke gemeente wordt gekoppeld aan het bevoegde regionale parlement.",
    proposedSource: "elections",
  },
];

export const DEFAULT_LAYERS: LayerId[] = ["municipalities", "population"];

export function getLayers(): MapLayer[] {
  return LAYERS;
}

/** Layers that stand on their own at the top of the layer list. */
const STANDALONE: LayerId[] = ["municipalities", "population"];

/** Main themes, each with the layers that belong to it. */
const GROUPS: { id: string; label: string; layers: LayerId[] }[] = [
  { id: "demography", label: "Demografie", layers: ["medianAge", "density"] },
  { id: "welfare", label: "Welvaart", layers: ["income"] },
  { id: "work", label: "Werk", layers: ["employmentRate", "censusUnemploymentRate", "unemployment"] },
  { id: "mobility", label: "Mobiliteit", layers: ["rail", "transitStops"] },
  { id: "politics", label: "Politiek", layers: ["elections", "electionsEuropean", "electionsRegional"] },
];

const byId = (id: LayerId): MapLayer => LAYERS.find((l) => l.id === id) as MapLayer;

export function getStandaloneLayers(): MapLayer[] {
  return STANDALONE.map(byId);
}

export function getLayerGroups(): LayerGroup[] {
  return GROUPS.map((g) => ({ id: g.id, label: g.label, layers: g.layers.map(byId) }));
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
      return "Bevolking";
    case "medianAge":
      return "Mediane leeftijd";
    case "density":
      return "Inwoners per km²";
    case "density":
      return "Inwoners per km²";
    case "income":
      return "Welvaartsindex";
    case "unemployment":
      return "RVA-werkzoekenden (jaargem.)";
    case "employmentRate":
      return "Werkgelegenheidsgraad (20-64)";
    case "censusUnemploymentRate":
      return "Werkloosheidsgraad (15-64)";
    case "rail":
      return "Operationele punten";
    case "transitStops":
      return "OV-haltes";
    case "elections":
    case "electionsEuropean":
    case "electionsRegional":
      return "Grootste lijst";
  }
}

/** Every municipality with what the given layer shows for it. */
export function getLayerRows(id: LayerId): LayerRow[] {
  const lists = getElectionLists();
  const europeanLists = getElectionListsByType("european");
  const regionalLists = getElectionListsByType("regional");
  return getMunicipalities().map((municipality) => {
    const mId = municipality.id;
    switch (id) {
      case "municipalities":
        return { municipality, value: undefined, sortValue: 0 };
      case "population":
      case "density":
      case "medianAge":
      case "income":
      case "employmentRate":
      case "censusUnemploymentRate":
      case "unemployment": {
        const indicator = getIndicator(id);
        const v = getValue(mId, id);
        const text = indicator ? formatValue(indicator, v) : "–";
        return { municipality, value: text, sortValue: v ?? 0 };
      }
      case "rail": {
        const count = getRailStationCount(mId);
        return { municipality, value: String(count), sortValue: count };
      }
      case "transitStops": {
        const count = getTransitStopCount(mId);
        return { municipality, value: String(count), sortValue: count };
      }
      case "elections": {
        const result = getElectionResult(mId);
        const share = result?.leadingListShare ?? 0;
        const label = lists.find((l) => l.id === result?.leadingListId)?.label ?? "–";
        return { municipality, value: `${label} · ${formatValue({ decimals: 1 }, share)} %`, sortValue: share };
      }
      case "electionsEuropean":
      case "electionsRegional": {
        const type = id === "electionsEuropean" ? "european" : "regional";
        const result = getElectionResultByType(mId, type);
        const sourceLists = type === "european" ? europeanLists : regionalLists;
        const share = result?.leadingListShare ?? 0;
        const label = sourceLists.find((l) => l.id === result?.leadingListId)?.label ?? "–";
        return { municipality, value: `${label} · ${formatValue({ decimals: 1 }, share)} %`, sortValue: share };
      }
    }
  });
}

/** What the colours of a colour layer mean: lowest and highest value across all municipalities. */
export function getLayerScale(id: LayerId): { label: string; min: string; max: string } | undefined {
  if (id !== "population" && id !== "density" && id !== "medianAge" && id !== "income" && id !== "employmentRate" && id !== "censusUnemploymentRate" && id !== "unemployment") return undefined;
  const rows = getLayerRows(id);
  const sorted = [...rows].sort((a, b) => a.sortValue - b.sortValue);
  return {
    label: getIndicator(id)?.label ?? "",
    min: sorted[0]?.value ?? "–",
    max: sorted[sorted.length - 1]?.value ?? "–",
  };
}
