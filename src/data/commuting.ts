import generated from "./generated/statbel-commuting-2021.json";
import type { SeriesPoint } from "./types";

export type CommutingMetric =
  | "netCommutingBalance"
  | "shareOfWorkplaceWorkersLivingLocallyPercent";

export type CommutingMunicipality = (typeof generated.municipalities)[number];

export const COMMUTING_METADATA = generated.metadata;
export const COMMUTING_REFERENCE_YEAR = generated.metadata.referenceYear;

const BY_MUNICIPALITY = new Map(
  generated.municipalities.map((item) => [item.id, item] as const),
);

export function getCommutingMunicipality(
  municipalityId: string,
): CommutingMunicipality | undefined {
  return BY_MUNICIPALITY.get(String(municipalityId).padStart(5, "0"));
}

export function getCommutingSeries(
  municipalityId: string,
  metric: CommutingMetric,
): SeriesPoint[] {
  const record = getCommutingMunicipality(municipalityId);
  if (!record) return [];
  const value = record[metric];
  return typeof value === "number"
    ? [{ year: COMMUTING_REFERENCE_YEAR, value }]
    : [];
}
