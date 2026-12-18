import type { DataSource, Dataset, SourceId } from "./types";

/**
 * Proposed sources for later ingestion. Nothing here has been downloaded,
 * licensed, ingested or validated yet; details are expectations to confirm.
 */
const SOURCES: DataSource[] = [
  { id: "statbel", name: "Statbel", publisher: "Statbel, het Belgische statistiekbureau", portal: "statbel.fgov.be" },
  { id: "infrabel", name: "Infrabel", publisher: "Infrabel, de Belgische spoorweginfrastructuurbeheerder", portal: "opendata.infrabel.be" },
  { id: "elections", name: "Verkiezingsuitslagen", publisher: "Officiële Belgische verkiezingsuitslagen (FOD Binnenlandse Zaken)", portal: "elections.fgov.be" },
];

export const DATASET_STATUS = "Voorgesteld · nog niet ingeladen of gevalideerd";

export const PIPELINE_STEPS = ["Bron gevonden", "Licentie nagekeken", "Ingeladen", "Gevalideerd"] as const;
/** Number of pipeline steps completed for every catalogue entry in this prototype. */
export const PIPELINE_DONE = 1;

const DATASETS: Dataset[] = [
  {
    id: "statbel-population",
    title: "Bevolking per gemeente",
    source: "statbel",
    theme: "Demografie",
    description: "Aantal inwoners per gemeente, bedoeld voor de laag Bevolking en de tijdreeksen.",
    granularity: "Gemeente",
    expectedFormat: "Tabel (CSV / XLSX)",
    expectedCadence: "Jaarlijks",
    feeds: ["Verkennen · Bevolking", "Statistieken · Bevolking"],
  },
  {
    id: "statbel-age-structure",
    title: "Bevolkingsstructuur naar leeftijd en geslacht",
    source: "statbel",
    theme: "Demografie",
    description: "Verdeling naar leeftijd en geslacht per gemeente, bedoeld om de mediane leeftijd af te leiden.",
    granularity: "Gemeente",
    expectedFormat: "Tabel (CSV / XLSX)",
    expectedCadence: "Jaarlijks",
    feeds: ["Statistieken · Mediane leeftijd", "Inzichten · Leeftijdsopbouw"],
  },
  {
    id: "statbel-labour",
    title: "Arbeidsmarktindicatoren",
    source: "statbel",
    theme: "Werk",
    description: "Indicatoren over werk en werkloosheid op het fijnste beschikbare niveau.",
    granularity: "Te bevestigen",
    expectedFormat: "Tabel (CSV / XLSX)",
    expectedCadence: "Jaarlijks",
    feeds: ["Verkennen · Werkloosheid", "Statistieken · Werkloosheidsgraad"],
  },
  {
    id: "statbel-fiscal-income",
    title: "Fiscale inkomensstatistiek",
    source: "statbel",
    theme: "Inkomen",
    description: "Netto belastbaar inkomen per aangifte, bedoeld voor de inkomensindex.",
    granularity: "Gemeente",
    expectedFormat: "Tabel (CSV / XLSX)",
    expectedCadence: "Jaarlijks",
    feeds: ["Statistieken · Index mediaan inkomen", "Inzichten · Inkomen"],
  },
  {
    id: "statbel-boundaries",
    title: "Administratieve grenzen van de gemeenten",
    source: "statbel",
    theme: "Geografie",
    description: "Officiële gemeentegrenzen, bedoeld om de huidige vereenvoudigde grenzen te vervangen.",
    granularity: "Gemeente",
    expectedFormat: "Geodata (GeoJSON / Shapefile)",
    expectedCadence: "Bij grenswijzigingen",
    feeds: ["Verkennen · Steden en gemeenten"],
  },
  {
    id: "infrabel-stations",
    title: "Stations en stopplaatsen",
    source: "infrabel",
    theme: "Mobiliteit",
    description: "Ligging van reizigersstations en stopplaatsen, bedoeld voor de laag Treinstations.",
    granularity: "Punt",
    expectedFormat: "Geodata (GeoJSON / CSV)",
    expectedCadence: "Te bevestigen",
    feeds: ["Verkennen · Treinstations", "Inzichten · Spoorbereikbaarheid"],
  },
  {
    id: "infrabel-lines",
    title: "Spoorlijnsecties",
    source: "infrabel",
    theme: "Mobiliteit",
    description: "Verloop van de spoorlijnen, bedoeld om de schematische verbindingen te vervangen.",
    granularity: "Lijn",
    expectedFormat: "Geodata (GeoJSON)",
    expectedCadence: "Te bevestigen",
    feeds: ["Verkennen · Treinstations"],
  },
  {
    id: "elections-federal",
    title: "Federale verkiezingsuitslagen",
    source: "elections",
    theme: "Verkiezingen",
    description: "Uitslagen voor de Kamer van volksvertegenwoordigers op het fijnste gepubliceerde niveau.",
    granularity: "Te bevestigen",
    expectedFormat: "Tabel (CSV / XLSX)",
    expectedCadence: "Per verkiezing",
    feeds: ["Verkennen · Verkiezingsuitslagen", "Inzichten · Verkiezingsuitslagen"],
  },
  {
    id: "elections-regional",
    title: "Regionale verkiezingsuitslagen",
    source: "elections",
    theme: "Verkiezingen",
    description: "Uitslagen voor de gewestparlementen op het fijnste gepubliceerde niveau.",
    granularity: "Te bevestigen",
    expectedFormat: "Tabel (CSV / XLSX)",
    expectedCadence: "Per verkiezing",
    feeds: ["Verkennen · Verkiezingsuitslagen"],
  },
];

export function getSources(): DataSource[] {
  return SOURCES;
}

export function getSource(id: SourceId): DataSource {
  const s = SOURCES.find((x) => x.id === id);
  if (!s) throw new Error(`Unknown source: ${id}`);
  return s;
}

export function getDatasets(): Dataset[] {
  return DATASETS;
}

export function getDataset(id: string | undefined): Dataset | undefined {
  return DATASETS.find((d) => d.id === id);
}
