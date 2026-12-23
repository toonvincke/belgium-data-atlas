import { getElectionLists, getElectionListsByType, getElectionResult, getElectionResultByType } from "./elections";
import { formatValue, getIndicator, getValue } from "./indicators";
import { getMunicipalities } from "./municipalities";
import { getRailStationCount } from "./infrabel";
import { getTransitStopCount } from "./transit";
import { getThemes } from "./themes";
import type { LayerGroup, LayerId, LayerRow, MapLayer } from "./types";

const LAYERS: MapLayer[] = [
  { id: "municipalities", label: "Gemeentegrenzen", kind: "overlay", description: "2025-gemeentegrenzen van NGI-IGN, vereenvoudigd voor de kaartweergave.", proposedSource: "ngi" },
  { id: "population", label: "Inwonersaantal", kind: "fill", themeId: "demography", indicatorId: "population", description: "Officiële Statbel-bevolking op 1 januari 2026. De tijdreeks loopt van 1992 tot 2026.", proposedSource: "statbel" },
  { id: "density", label: "Bevolkingsdichtheid", kind: "fill", themeId: "demography", indicatorId: "density", description: "Officiële Statbel-bevolkingsdichtheid per km² op 1 januari, 1992–2026.", proposedSource: "statbel" },
  { id: "medianAge", label: "Mediane leeftijd", kind: "fill", themeId: "demography", indicatorId: "medianAge", description: "Statbel-mediane leeftijd per gemeente, berekend uit de leeftijdsverdeling op 1 januari 2026.", proposedSource: "statbel" },
  { id: "nonBelgianShare", label: "Aandeel inwoners zonder Belgische nationaliteit", kind: "fill", themeId: "migration", indicatorId: "nonBelgianShare", description: "Aandeel inwoners zonder Belgische nationaliteit op 1 januari. Dit meet nationaliteit, niet geboorteland of migratieachtergrond.", proposedSource: "statbel" },
  { id: "internationalMigrationBalance", label: "Saldo internationale migratie", kind: "fill", themeId: "migration", indicatorId: "internationalMigrationBalance", description: "Internationale immigratie min internationale emigratie per kalenderjaar; geregistreerde bewegingen, geen unieke personen.", proposedSource: "statbel" },
  { id: "income", label: "Welvaartsindex", kind: "fill", themeId: "economy", indicatorId: "income", description: "Statbel-welvaartsindex op basis van het gemiddeld fiscaal inkomen per inwoner in 2024. België = 100.", proposedSource: "statbel" },
  { id: "adiPovertyRisk", label: "Administratief armoederisico", kind: "fill", themeId: "economy", indicatorId: "adiPovertyRisk", description: "Aandeel van de totale bevolking onder de administratieve armoededrempel volgens Statbel ADI, 2020–2024.", proposedSource: "statbel" },
  { id: "activeVatEnterprises", label: "Actieve ondernemingen", kind: "fill", themeId: "economy", indicatorId: "activeVatEnterprises", description: "Aantal actieve btw-plichtige ondernemingen op 31 december 2025, naar locatie van de hoofdzetel.", proposedSource: "statbel" },
  { id: "unemployment", label: "RVA-werkzoekenden", kind: "fill", themeId: "work", indicatorId: "unemployment", description: "Jaargemiddelde van RVA-werkzoekende uitkeringsgerechtigde volledig werklozen (UVW-WZ). Dit is een aantal, geen werkloosheidsgraad; 2026 t/m oktober.", proposedSource: "rva" },
  { id: "netCommutingBalance", label: "Netto pendelsaldo", kind: "fill", themeId: "work", indicatorId: "netCommutingBalance", description: "Verschil tussen werkenden met werkplaats in de gemeente en werkende inwoners. Statbel Census 2021; eenmalige momentopname.", proposedSource: "statbel" },
  { id: "localWorkplaceShare", label: "Werkenden die lokaal wonen", kind: "fill", themeId: "work", indicatorId: "localWorkplaceShare", description: "Aandeel van de werkenden met werkplaats in de gemeente dat ook in die gemeente woont. Statbel Census 2021.", proposedSource: "statbel" },
  { id: "dwellingStock", label: "Woningvoorraad", kind: "fill", themeId: "housing", indicatorId: "dwellingStock", description: "Aantal kadastrale woongelegenheden op 1 januari, 2023–2026. Dit is voorraad, niet uitsluitend bewoonde woningen.", proposedSource: "statbel" },
  { id: "apartmentShare", label: "Aandeel appartementen", kind: "fill", themeId: "housing", indicatorId: "apartmentShare", description: "Aandeel van de kadastrale woongelegenheden in gebouwen met appartementen, 2023–2026.", proposedSource: "statbel" },
  { id: "carsPer1000", label: "Personenwagens per 1.000 inwoners", kind: "fill", themeId: "mobility", indicatorId: "carsPer1000", description: "Aantal ingeschreven personenwagens per 1.000 inwoners. Dit meet de plaats van inschrijving, niet noodzakelijk het gebruik.", proposedSource: "statbel" },
  { id: "householdsWithoutCarPct", label: "Huishoudens zonder wagen", kind: "fill", themeId: "mobility", indicatorId: "householdsWithoutCarPct", description: "Aandeel huishoudens zonder aan het huishouden gekoppelde wagen, 2017–2025. Statbel DataLab-experimentele koppeling; sommige salariswagens ontbreken.", proposedSource: "statbel" },
  { id: "rail", label: "Spoorwegnet & stations", kind: "overlay", themeId: "mobility", description: "Infrabel-hoofdsporen in exploitatie en operationele stations/stopplaatsen. De puntlocaties zijn indicatief.", proposedSource: "infrabel" },
  { id: "transitStops", label: "Haltes openbaar vervoer", kind: "overlay", themeId: "mobility", description: "Stoplocaties van De Lijn, MIVB/STIB en TEC. Alleen haltes en stations; geen dienstregelingen of reistijden.", proposedSource: "mobility" },
  { id: "elections", label: "Kamerverkiezingen", kind: "fill", themeId: "politics", description: "Officiële federale Kamerverkiezingen van 2019 en 2024, geaggregeerd naar de huidige 565 gemeenten. Kleur = grootste lijst in 2024.", proposedSource: "elections" },
  { id: "electionsEuropean", label: "Europese verkiezingen", kind: "fill", themeId: "politics", description: "Officiële verkiezingen voor het Europees Parlement van 9 juni 2024, geharmoniseerd naar de huidige 565 gemeenten.", proposedSource: "elections" },
  { id: "electionsRegional", label: "Regionale verkiezingen", kind: "fill", themeId: "politics", description: "Officiële resultaten van het Vlaams, Waals en Brussels Hoofdstedelijk Parlement van 9 juni 2024.", proposedSource: "elections" },
];

export const DEFAULT_LAYERS: LayerId[] = ["municipalities", "population"];
const STANDALONE: LayerId[] = ["municipalities"];

export function getLayers(): MapLayer[] { return LAYERS; }
export function getStandaloneLayers(): MapLayer[] {
  return STANDALONE.map((id) => LAYERS.find((layer) => layer.id === id) as MapLayer);
}
export function getLayerGroups(): LayerGroup[] {
  return getThemes().map((theme) => ({ id: theme.id, label: theme.label, layers: LAYERS.filter((layer) => layer.themeId === theme.id) }));
}
export function getLayer(id: string | undefined): MapLayer | undefined { return LAYERS.find((layer) => layer.id === id); }
export function isLayerId(value: string): value is LayerId { return LAYERS.some((layer) => layer.id === value); }
export function getFillLayer(active: readonly LayerId[]): LayerId | undefined {
  return [...active].reverse().find((id) => getLayer(id)?.kind === "fill");
}
export function toggleLayer(active: readonly LayerId[], id: LayerId): LayerId[] {
  if (active.includes(id)) return active.filter((layer) => layer !== id);
  const keep = getLayer(id)?.kind === "fill" ? active.filter((layer) => getLayer(layer)?.kind !== "fill") : active;
  return [...keep, id];
}
export function getLayerColumn(id: LayerId): string | undefined {
  const layer = getLayer(id);
  if (layer?.indicatorId) {
    const indicator = getIndicator(layer.indicatorId);
    return indicator ? `${indicator.label} (${indicator.unit})` : undefined;
  }
  switch (id) {
    case "rail": return "Operationele punten";
    case "transitStops": return "OV-haltes";
    case "elections":
    case "electionsEuropean":
    case "electionsRegional": return "Grootste lijst";
    default: return undefined;
  }
}
export function getLayerRows(id: LayerId): LayerRow[] {
  const layer = getLayer(id);
  if (layer?.indicatorId) {
    const indicator = getIndicator(layer.indicatorId);
    return getMunicipalities().map((municipality) => {
      const value = getValue(municipality.id, layer.indicatorId!);
      return { municipality, value: value === undefined ? "–" : indicator ? formatValue(indicator, value) : String(value), sortValue: value ?? Number.NEGATIVE_INFINITY };
    });
  }
  const lists = getElectionLists();
  const europeanLists = getElectionListsByType("european");
  const regionalLists = getElectionListsByType("regional");
  return getMunicipalities().map((municipality) => {
    const mId = municipality.id;
    switch (id) {
      case "municipalities": return { municipality, value: undefined, sortValue: 0 };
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
        const share = result?.leadingListShare;
        const label = lists.find((list) => list.id === result?.leadingListId)?.label ?? "–";
        return { municipality, value: share === undefined ? "–" : `${label} · ${formatValue({ decimals: 1 }, share)} %`, sortValue: share ?? Number.NEGATIVE_INFINITY };
      }
      case "electionsEuropean":
      case "electionsRegional": {
        const type = id === "electionsEuropean" ? "european" : "regional";
        const result = getElectionResultByType(mId, type);
        const sourceLists = type === "european" ? europeanLists : regionalLists;
        const share = result?.leadingListShare;
        const label = sourceLists.find((list) => list.id === result?.leadingListId)?.label ?? "–";
        return { municipality, value: share === undefined ? "–" : `${label} · ${formatValue({ decimals: 1 }, share)} %`, sortValue: share ?? Number.NEGATIVE_INFINITY };
      }
      default: return { municipality, value: "–", sortValue: Number.NEGATIVE_INFINITY };
    }
  });
}
export function getLayerScale(id: LayerId): { label: string; min: string; max: string } | undefined {
  const layer = getLayer(id);
  if (!layer?.indicatorId) return undefined;
  const indicator = getIndicator(layer.indicatorId);
  const values = getLayerRows(id).filter((row) => Number.isFinite(row.sortValue)).sort((a, b) => a.sortValue - b.sortValue);
  return { label: indicator?.label ?? layer.label, min: values[0]?.value ?? "–", max: values[values.length - 1]?.value ?? "–" };
}
