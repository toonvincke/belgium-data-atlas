/**
 * Shared data types for Belgium Insight.
 *
 * Data consists of processed public datasets and documented derived indicators.
 * These types form the contract between ingestion and the UI.
 */

export type Region = "Vlaanderen" | "Wallonië" | "Brussel";

export type ThemeId = "demography" | "migration" | "politics" | "economy" | "work" | "housing" | "mobility" | "education" | "safety" | "environment";

export interface Municipality {
  /** NIS code of the municipality. */
  id: string;
  name: string;
  province: string;
  region: Region;
  /** Centre point of the municipality, used to place labels and markers. */
  lon: number;
  lat: number;
}

/** One municipality outline, already projected into the map's viewBox as an SVG path. */
export interface MunicipalityShape {
  id: string;
  d: string;
}

export type IndicatorId = "population" | "density" | "unemployment" | "income" | "medianAge" | "adiMedianIncome" | "adiPovertyRisk" | "nationalityAcquisitions" | "nonBelgianResidents" | "nonBelgianShare" | "belgianBackgroundResidents" | "belgianBackgroundShare" | "belgianForeignBackgroundResidents" | "belgianForeignBackgroundShare" | "bornAbroadResidents" | "bornAbroadShare" | "internalMigrationIn" | "internalMigrationOut" | "internalMigrationBalance" | "internationalImmigration" | "internationalEmigration" | "internationalMigrationBalance" | "dwellingStock" | "apartmentShare" | "ownerOccupiedShare" | "renterShare" | "unoccupiedDwellingsShare" | "newDwellingsPermitted" | "residentialRenovationPermits" | "medianHousePrice" | "medianApartmentPrice" | "activeVatEnterprises" | "carsPer1000" | "householdsWithoutCarPct" | "carsPerHousehold" | "netCommutingBalance" | "localWorkplaceShare" | "leadingListShare";
export type MetricId = IndicatorId;

export interface Metric {
  id: MetricId;
  label: string;
  shortLabel: string;
  unit: string;
  decimals: number;
  description: string;
  /** Source that provides this metric or is planned for future integration. */
  proposedSource: SourceId;
}

export interface Indicator extends Metric {
  id: IndicatorId;
}

export interface SeriesPoint {
  year: number;
  value: number;
}

export type LayerId = IndicatorId | "municipalities" | "rail" | "elections" | "electionsEuropean" | "electionsRegional" | "transitStops";

export interface MapLayer {
  id: LayerId;
  label: string;
  /** "fill" layers colour the municipalities, so only one can be on at a time. */
  kind: "fill" | "overlay";
  description: string;
  proposedSource: SourceId;
  themeId?: ThemeId;
  indicatorId?: IndicatorId;
}

/** A main theme in the layer list; `layers` empty means the entry is a single layer on its own. */
export interface LayerGroup {
  id: string;
  label: string;
  layers: MapLayer[];
}

export interface ElectionList {
  id: string;
  label: string;
  color: string;
}

export type ElectionResultType = "european" | "regional" | "germanCommunity";

export interface ElectionResult {
  municipalityId: string;
  year: 2019 | 2024;
  parliament?: string;
  validVotes: number;
  blankVotes: number | null;
  blankShare: number | null;
  shares: { listId: string; label: string; votes: number; share: number }[];
  leadingListId: string;
  leadingListShare: number;
}

export interface Insight {
  id: string;
  title: string;
  question: string;
  x: MetricId;
  y: MetricId;
  readings: string[];
  confounders: string[];
  sourceLabel: string;
  referencePeriod: string;
}

export type SourceId = "statbel" | "rva" | "infrabel" | "ngi" | "elections" | "mobility" | "eurostat" | "federalPolice" | "asylum";

export interface DataSource {
  id: SourceId;
  name: string;
  publisher: string;
  portal: string;
  /** Canonical official portal URL used by compact source-attribution links. */
  url: string;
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
  status?: "proposed" | "validated";
  referencePeriod?: string;
  license?: string;
  sourceUrl: string;
  /** Exact retrieval timestamp from the importer/source snapshot; never inferred from reference period or commit date. */
  retrievedAt?: string;
  /** Single-source update date/time supplied by the publisher, when available. */
  sourceUpdatedAt?: string;
  /** Per-publisher update dates for datasets assembled from multiple feeds. */
  sourceUpdateDetails?: { source: string; updatedAt: string }[];
}

/** One line of a layer's full list: a municipality and what the layer says about it. */
export interface LayerRow {
  municipality: Municipality;
  value: string | undefined;
  sortValue: number;
}
