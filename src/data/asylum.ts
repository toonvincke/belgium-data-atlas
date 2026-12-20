import generated from "./generated/dofi-cgrs-asylum-2016-2025.json";
import type { SeriesPoint } from "./types";

export type AsylumApplicationMetric = "firstApplications" | "subsequentApplications" | "totalPersons";
export type AsylumDecisionMetric =
  | "refugeeStatus"
  | "subsidiaryProtection"
  | "refusals"
  | "intermediaryDecisions"
  | "statusEndedOrRevoked"
  | "totalPersons";

export const ASYLUM_METADATA = generated.metadata;
export const ASYLUM_APPLICATIONS = generated.applications;
export const ASYLUM_DECISIONS = generated.decisions;

export function getAsylumApplicationSeries(metric: AsylumApplicationMetric = "totalPersons"): SeriesPoint[] {
  return ASYLUM_APPLICATIONS.map((point) => ({ year: point.year, value: point[metric] }));
}

export function getAsylumDecisionSeries(metric: AsylumDecisionMetric): SeriesPoint[] {
  return ASYLUM_DECISIONS.map((point) => ({ year: point.year, value: point[metric] }));
}

export function getAsylumRecognitionSeries(): SeriesPoint[] {
  return ASYLUM_DECISIONS.map((point) => ({
    year: point.year,
    value: point.refugeeStatus + point.subsidiaryProtection,
  }));
}

export function getAsylumLatest() {
  return {
    applications: ASYLUM_APPLICATIONS[ASYLUM_APPLICATIONS.length - 1],
    decisions: ASYLUM_DECISIONS[ASYLUM_DECISIONS.length - 1],
  };
}
