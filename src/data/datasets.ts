import type { DataSource, Dataset, SourceId } from "./types";

/**
 * Proposed sources for later ingestion. Nothing here has been downloaded,
 * licensed, ingested or validated yet; details are expectations to confirm.
 */
const SOURCES: DataSource[] = [
  { id: "statbel", name: "Statbel", publisher: "Statbel, the Belgian statistical office", portal: "statbel.fgov.be" },
  { id: "infrabel", name: "Infrabel", publisher: "Infrabel, Belgian rail infrastructure manager", portal: "opendata.infrabel.be" },
  { id: "elections", name: "Election results", publisher: "Official Belgian election results (FPS Interior)", portal: "elections.fgov.be" },
];

export const DATASET_STATUS = "Proposed · pending ingestion and validation";

export const PIPELINE_STEPS = ["Source identified", "Licence reviewed", "Ingested", "Validated"] as const;
/** Number of pipeline steps completed for every catalogue entry in this prototype. */
export const PIPELINE_DONE = 1;

const DATASETS: Dataset[] = [
  {
    id: "statbel-population",
    title: "Population by municipality",
    source: "statbel",
    theme: "Demography",
    description: "Resident population per municipality, intended for the Population layer and time series.",
    granularity: "Municipality",
    expectedFormat: "Tabular (CSV / XLSX)",
    expectedCadence: "Yearly",
    feeds: ["Explore · Population", "Statistics · Population"],
  },
  {
    id: "statbel-age-structure",
    title: "Population structure by age and sex",
    source: "statbel",
    theme: "Demography",
    description: "Age and sex breakdown per municipality, intended to derive median age.",
    granularity: "Municipality",
    expectedFormat: "Tabular (CSV / XLSX)",
    expectedCadence: "Yearly",
    feeds: ["Statistics · Median age", "Intelligence · Age structure"],
  },
  {
    id: "statbel-labour",
    title: "Labour market indicators",
    source: "statbel",
    theme: "Work",
    description: "Employment and unemployment indicators at the finest available geography.",
    granularity: "To be confirmed",
    expectedFormat: "Tabular (CSV / XLSX)",
    expectedCadence: "Yearly",
    feeds: ["Explore · Unemployment", "Statistics · Unemployment rate"],
  },
  {
    id: "statbel-fiscal-income",
    title: "Fiscal income statistics",
    source: "statbel",
    theme: "Income",
    description: "Net taxable income per declaration, intended for the income index.",
    granularity: "Municipality",
    expectedFormat: "Tabular (CSV / XLSX)",
    expectedCadence: "Yearly",
    feeds: ["Statistics · Median income index", "Intelligence · Income"],
  },
  {
    id: "statbel-boundaries",
    title: "Administrative boundaries of municipalities",
    source: "statbel",
    theme: "Geography",
    description: "Municipality boundary geometry, intended to replace the schematic map.",
    granularity: "Municipality",
    expectedFormat: "Geospatial (GeoJSON / Shapefile)",
    expectedCadence: "On boundary changes",
    feeds: ["Explore · Municipalities"],
  },
  {
    id: "infrabel-stations",
    title: "Stations and stopping points",
    source: "infrabel",
    theme: "Mobility",
    description: "Locations of passenger stations and stops, intended for the Rail stations layer.",
    granularity: "Point",
    expectedFormat: "Geospatial (GeoJSON / CSV)",
    expectedCadence: "To be confirmed",
    feeds: ["Explore · Rail stations", "Intelligence · Rail accessibility"],
  },
  {
    id: "infrabel-lines",
    title: "Railway line sections",
    source: "infrabel",
    theme: "Mobility",
    description: "Geometry of railway lines, intended to replace the schematic links.",
    granularity: "Line",
    expectedFormat: "Geospatial (GeoJSON)",
    expectedCadence: "To be confirmed",
    feeds: ["Explore · Rail stations"],
  },
  {
    id: "elections-federal",
    title: "Federal election results",
    source: "elections",
    theme: "Elections",
    description: "Results for the Chamber of Representatives at the finest published geography.",
    granularity: "To be confirmed",
    expectedFormat: "Tabular (CSV / XLSX)",
    expectedCadence: "Per election",
    feeds: ["Explore · Election results", "Intelligence · Election results"],
  },
  {
    id: "elections-regional",
    title: "Regional election results",
    source: "elections",
    theme: "Elections",
    description: "Results for the regional parliaments at the finest published geography.",
    granularity: "To be confirmed",
    expectedFormat: "Tabular (CSV / XLSX)",
    expectedCadence: "Per election",
    feeds: ["Explore · Election results"],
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
