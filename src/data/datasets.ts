import type { DataSource, Dataset, SourceId } from "./types";

/**
 * Dataset catalogue with explicit per-dataset ingestion status and provenance.
 */
const SOURCES: DataSource[] = [
  { id: "statbel", name: "Statbel", publisher: "Statbel, het Belgische statistiekbureau", portal: "statbel.fgov.be" },
  { id: "rva", name: "RVA", publisher: "Rijksdienst voor Arbeidsvoorziening", portal: "rva.be" },
  { id: "infrabel", name: "Infrabel", publisher: "Infrabel, de Belgische spoorweginfrastructuurbeheerder", portal: "opendata.infrabel.be" },
  { id: "ngi", name: "NGI-IGN", publisher: "Nationaal Geografisch Instituut", portal: "ngi.be" },
  { id: "elections", name: "Verkiezingsuitslagen", publisher: "Officiële Belgische verkiezingsuitslagen (FOD Binnenlandse Zaken)", portal: "elections.fgov.be" },
  { id: "mobility", name: "Belgian Mobility Open Data", publisher: "De Lijn, MIVB/STIB en TEC via Belgian Mobility", portal: "data.belgianmobility.io" },
];

export const DATASET_STATUS = "12 datasets ingeladen en gevalideerd";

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
    id: "statbel-population-density",
    title: "Bevolkingsdichtheid per gemeente",
    source: "statbel",
    theme: "Demografie",
    description: "Officiële bevolkingsdichtheid op 1 januari per gemeente, 1992–2026. De historische oppervlakte per jaar is mee opgenomen; alle 565 huidige gemeenten zijn gedekt en de nationale totalen sluiten aan op de Statbel-bron.",
    granularity: "565 huidige gemeenten",
    expectedFormat: "XLSX → JSON",
    expectedCadence: "Jaarlijks",
    feeds: ["Verkennen · Bevolkingsdichtheid", "Statistieken · Bevolkingsdichtheid", "Gemeenteprofiel · Indicatoren"],
    status: "validated",
    referencePeriod: "1 januari 1992–2026",
    license: "Statbel Open Data; gratis hergebruik voor commercieel en niet-commercieel gebruik, met bronvermelding.",
    sourceUrl: "https://statbel.fgov.be/nl/themas/bevolking/bevolkingsdichtheid",
  },
  {
    id: "statbel-age-structure",
    title: "Bevolkingsstructuur naar leeftijd en geslacht",
    source: "statbel",
    theme: "Demografie",
    description: "Statbel-bevolkingsaantallen per leeftijdsjaar en geslacht. Nationaliteits- en burgerlijke-staatcategorieën zijn samengevoegd; de mediane leeftijd is berekend en de gemeentelijke totalen sluiten aan op de officiële bevolking van 2026.",
    granularity: "565 gemeenten",
    expectedFormat: "TXT (ZIP) → JSON",
    expectedCadence: "Jaarlijks",
    feeds: ["Statistieken · Mediane leeftijd", "Inzichten · Leeftijdsopbouw"],
    status: "validated",
    referencePeriod: "1 januari 2026",
    license: "Statbel Open Data; hergebruik volgens de datasetvoorwaarden, met bronvermelding.",
    sourceUrl: "https://statbel.fgov.be/en/open-data?category=89",
  },
  {
    id: "statbel-labour",
    title: "Arbeidsmarktindicatoren",
    source: "statbel",
    theme: "Werk",
    description: "Statbel-enquête-indicatoren zijn niet beschikbaar op gemeentelijk niveau. Voor de gemeentelijke kaart gebruiken we daarom een apart, precies gelabeld RVA-administratief cijfer; dat is geen ILO-werkloosheidsgraad.",
    granularity: "Nationaal / gewestelijk",
    expectedFormat: "Tabel (CSV / XLSX)",
    expectedCadence: "Jaarlijks",
    feeds: ["Context · Nationale en gewestelijke arbeidsmarkt"],
    sourceUrl: "https://statbel.fgov.be/en/themes/work-training/labour-market/employment-and-unemployment",
  },
  {
    id: "rva-full-unemployment",
    title: "Uitkeringsgerechtigde volledig werklozen (UVW-WZ)",
    source: "rva",
    theme: "Werk",
    description: "Jaargemiddelde van het aantal uitkeringsgerechtigde volledig werklozen dat als werkzoekend geregistreerd staat, per gemeente. Dit is een administratieve telling, geen ILO-werkloosheidsgraad.",
    granularity: "565 gemeenten",
    expectedFormat: "XLS → JSON",
    expectedCadence: "Maandelijks bijgewerkt; hier als jaargemiddelde",
    feeds: ["Verkennen · RVA-werkzoekenden", "Statistieken · RVA-werkzoekenden"],
    status: "validated",
    referencePeriod: "Jaargemiddelden 2017–2026 (2026 t/m oktober)",
    license: "RVA-statistieken zijn gratis herbruikbaar; vermeld de bron en de update-datum.",
    sourceUrl: "https://www.rva.be/statistieken/maandelijkse-cijfers/cijfers-volgens-statuut-gemeente-arrondissement-en-provincie",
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
    id: "ngi-municipal-boundaries",
    title: "Gemeentegrenzen (NGI-IGN)",
    source: "ngi",
    theme: "Geografie",
    description: "De 2025-grenzen van de 565 Belgische gemeenten, vereenvoudigd voor de kaartweergave. Gedistribueerd via Opendatasoft; geproduceerd door NGI-IGN.",
    granularity: "565 gemeenten",
    expectedFormat: "GeoJSON",
    expectedCadence: "Jaarlijks",
    feeds: ["Verkennen · Steden en gemeenten", "Geografische koppeling"],
    status: "validated",
    referencePeriod: "2025",
    license: "NGI Standard Open — CC BY 4.0. Vermeld ©NGI-IGN, 2025, licentie CC BY 4.0.",
    sourceUrl: "https://public.opendatasoft.com/explore/dataset/georef-belgium-municipality/",
  },
  {
    id: "infrabel-stations",
    title: "Operationele stations en stopplaatsen",
    source: "infrabel",
    theme: "Mobiliteit",
    description: "Infrabel-operationele punten met classificatie Station of Stop in open track. De coördinaten zijn indicatief; bij grote stations kan de positie tot 3 km afwijken.",
    granularity: "750 punten",
    expectedFormat: "GeoJSON → JSON",
    expectedCadence: "Kwartaalupdate volgens de bron",
    feeds: ["Verkennen · Spoorwegnet", "Gemeenteprofiel · Spoorwegpunten"],
    status: "validated",
    referencePeriod: "Bron bijgewerkt 18 oktober 2026",
    license: "CC0 1.0 — vrij herbruikbaar.",
    sourceUrl: "https://opendata.infrabel.be/explore/dataset/operationele-punten-van-het-netwerk/information/",
  },
  {
    id: "infrabel-lines",
    title: "Hoofdsporen in exploitatie",
    source: "infrabel",
    theme: "Mobiliteit",
    description: "Infrabel-hoofdsporen die in exploitatie zijn. De geometrie is vereenvoudigd voor een vlotte kaartweergave en begrensd tot België.",
    granularity: "951 spoorsegmenten",
    expectedFormat: "GeoJSON → JSON",
    expectedCadence: "Halfjaarlijkse update volgens de bron",
    feeds: ["Verkennen · Spoorwegnet"],
    status: "validated",
    referencePeriod: "Bron bijgewerkt 15 juni 2026",
    license: "CC0 1.0 — vrij herbruikbaar.",
    sourceUrl: "https://opendata.infrabel.be/explore/dataset/geosporen/information/",
  },
  {
    id: "belgian-transit-stops",
    title: "Haltes van De Lijn, MIVB/STIB en TEC",
    source: "mobility",
    theme: "Mobiliteit",
    description: "GTFS-stoplocaties van de drie Belgische openbaarvervoeroperatoren. Alleen stopplaatsen en stations worden ingeladen; er worden geen dienstregelingen, ritten of reistijden verwerkt.",
    granularity: "Stoplocaties in 565 gemeenten",
    expectedFormat: "GTFS ZIP (stops.txt) → JSON",
    expectedCadence: "Periodieke handmatige refresh via GitHub Actions",
    feeds: ["Verkennen · OV-haltes", "Gemeenteprofiel · OV-haltes"],
    status: "validated",
    referencePeriod: "Feeddownload 2026",
    license: "Creative Commons Attribution 4.0 International (CC BY 4.0). Elke vervoersoperator is licentiegever; vermeld per operator de feed-update-datum volgens de portaalvoorwaarden.",
    sourceUrl: "https://data.belgianmobility.io/",
  },
  {
    id: "elections-chamber-2019-2024",
    title: "Federale Kamerverkiezingen 2019 en 2024",
    source: "elections",
    theme: "Verkiezingen",
    description: "Officiële resultaten per gemeente. De 581 gemeenten ten tijde van de verkiezingen zijn via de officiële Statbel-fusietabel geaggregeerd naar de huidige 565 gemeenten.",
    granularity: "565 huidige gemeenten",
    expectedFormat: "XML → JSON",
    expectedCadence: "Per verkiezing",
    feeds: ["Verkennen · Verkiezingsuitslagen", "Gemeenteprofiel · Verkiezingen", "Inzichten · Stemconcentratie"],
    status: "validated",
    referencePeriod: "Kamerverkiezingen 26 mei 2019 en 9 juni 2024",
    license: "IBZ heeft auteursrechten en naburige rechten op de officiële uitslagen opgegeven voor zover wettelijk mogelijk (public-domain dedication).",
    sourceUrl: "https://verkiezingsresultaten.belgium.be/nl/open-data",
  },
  {
    id: "elections-european-2024",
    title: "Europese verkiezingen 2024",
    source: "elections",
    theme: "Politiek",
    description: "Officiële resultaten voor het Europees Parlement op gemeentelijk niveau. De 581 bron-gemeenten zijn met de officiële Statbel-REFNIS-fusietabel geharmoniseerd naar de huidige 565 gemeenten; 12 E5-speciale stemcentra zijn uitgesloten.",
    granularity: "565 huidige gemeenten",
    expectedFormat: "XML → JSON",
    expectedCadence: "Per verkiezing",
    feeds: ["Verkennen · Europese verkiezingen", "Gemeenteprofiel · Verkiezingen"],
    status: "validated",
    referencePeriod: "9 juni 2024",
    license: "IBZ heeft auteursrechten en naburige rechten op de officiële uitslagen opgegeven voor zover wettelijk mogelijk (public-domain dedication).",
    sourceUrl: "https://verkiezingsresultaten.belgium.be/nl/XmlOverview/Index",
  },
  {
    id: "elections-regional",
    title: "Regionale parlementsverkiezingen 2024",
    source: "elections",
    theme: "Politiek",
    description: "Officiële uitslagen voor het Vlaams, Waals en Brussels Hoofdstedelijk Parlement. De huidige 565 gemeenten zijn gekoppeld aan het bevoegde regionale parlement; resultaten van het Parlement van de Duitstalige Gemeenschap zijn aanvullend beschikbaar voor 9 gemeenten.",
    granularity: "565 huidige gemeenten (+ 9 aanvullende Duitstalige Gemeenschap-resultaten)",
    expectedFormat: "XML → JSON",
    expectedCadence: "Per verkiezing",
    feeds: ["Verkennen · Regionale verkiezingen", "Gemeenteprofiel · Verkiezingen"],
    status: "validated",
    referencePeriod: "9 juni 2024",
    license: "IBZ heeft auteursrechten en naburige rechten op de officiële uitslagen opgegeven voor zover wettelijk mogelijk (public-domain dedication).",
    sourceUrl: "https://verkiezingsresultaten.belgium.be/nl/XmlOverview/Index",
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
