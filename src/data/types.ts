/**
 * Shared data types for Belgium Insight.
 *
 * Everything in src/data is local, illustrative demo data. The types are the
 * contract: replace the modules' contents with processed JSON/GeoJSON later
 * and the UI keeps working.
 */

export type Region = "Flanders" | "Wallonia" | "Brussels";

export interface Municipality {
  id: string;
  name: string;
  province: string;
  region: Region;
  /** Approximate, hand-placed position used only to lay out the schematic map. */
  lon: number;
  lat: number;
  /** 1 (small) to 5 (large): drives demo value ranges, not a real classification. */
  sizeClass: 1 | 2 | 3 | 4 | 5;
  labelSide: "left" | "right" | "top" | "bottom";
}

export type IndicatorId = "population" | "unemployment" | "income" | "medianAge";
export type MetricId = IndicatorId | "density" | "railAccess" | "listAShare";

export interface Metric {
  id: MetricId;
  label: string;
  shortLabel: string;
  unit: string;
  decimals: number;
  description: string;
  /** Where real values are expected to come from once ingested. */
  proposedSource: SourceId;
}

export interface Indicator extends Metric {
  id: IndicatorId;
}

export interface SeriesPoint {
  year: number;
  value: number;
}

export type LayerId = "municipalities" | "population" | "unemployment" | "rail" | "elections";

export interface MapLayer {
  id: LayerId;
  label: string;
  description: string;
  proposedSource: SourceId;
}

export interface RailLink {
  from: string;
  to: string;
}

export interface ElectionList {
  id: string;
  label: string;
}

export interface ElectionResult {
  municipalityId: string;
  shares: { listId: string; share: number }[];
  leadingListId: string;
}

export interface Insight {
  id: string;
  title: string;
  question: string;
  x: MetricId;
  y: MetricId;
  readings: string[];
  confounders: string[];
}

export type SourceId = "statbel" | "infrabel" | "elections";

export interface DataSource {
  id: SourceId;
  name: string;
  publisher: string;
  portal: string;
}

export interface Dataset {
  id: string;
  title: string;
  source: SourceId;
  theme: string;
  description: string;
  granularity: string;
  expectedFormat: string;
  expectedCadence: string;
  feeds: string[];
}
