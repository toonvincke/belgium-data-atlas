import type { DataSource, Dataset, SourceId } from "./types";

/**
 * Dataset catalogue with explicit per-dataset ingestion status and provenance.
 */
const SOURCES: DataSource[] = [
  { id: "statbel", name: "Statbel", publisher: "Statbel, het Belgische statistiekbureau", portal: "statbel.fgov.be" },
  { id: "infrabel", name: "Infrabel", publisher: "Infrabel, de Belgische spoorweginfrastructuurbeheerder", portal: "opendata.infrabel.be" },
  { id: "elections", name: "Verkiezingsuitslagen", publisher: "Officiële Belgische verkiezingsuitslagen (FOD Binnenlandse Zaken)", portal: "elections.fgov.be" },
];

export const DATASET_STATUS = "2 datasets ingeladen en gevalideerd";

export const PIPELINE_STEPS = ["Bron gevonden", "Licentie nagekeken", "Ingeladen", "Gevalideerd"] as const;
/** Number of pipeline steps completed for every catalogue entry in this prototype. */
export const PIPELINE_DONE = 1;

const DATASETS: Dataset[] = [
  {
    id: "statbel-population",
    title: "Bevolking per gemeente",
    source: "statbel",
    theme: "Demografie",
    description: "Officiële bevolking op 1 januari per gemeente, 1992-2026. Historische gemeentecijfers zijn via de officiële REFNIS-fusietabellen geharmoniseerd naar de huidige 565 gemeenten.",
    granularity: "565 gemeenten",
    expectedFormat: "XLSX → JSON",
    expectedCadence: "Jaarlijks",
    feeds: ["Verkennen · Bevolking", "Statistieken · Bevolking"],
    status: "validated",
    referencePeriod: "1 januari 1992–2026",
    license: "Statbel Open Data — gratis herbruikbaar voor commercieel en niet-commercieel gebruik.",
    sourceUrl: "https://statbel.fgov.be/en/themes/population/structure-population",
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
    description: "Statbel-fiscale inkomensstatistieken per gemeente. De welvaartsindex vergelijkt het gemiddelde fiscale inkomen per inwoner met het Belgische gemiddelde (België = 100).",
    granularity: "565 gemeenten",
    expectedFormat: "XLSX → JSON",
    expectedCadence: "Jaarlijks",
    feeds: ["Statistieken · Welvaartsindex", "Profiel · Gemeente"],
    status: "validated",
    referencePeriod: "Inkomstenjaar 2024",
    license: "Statbel Open Data — gratis herbruikbaar voor commercieel en niet-commercieel gebruik.",
    sourceUrl: "https://statbel.fgov.be/en/themes/households/taxable-income",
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
