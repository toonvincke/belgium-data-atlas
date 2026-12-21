import generated from "./generated/statbel-active-vat-enterprises-2025.json";

export interface ActiveVatEnterpriseMetadata {
  year: number;
  referenceDate: string;
  sourceUpdatedAt: string;
  retrievedAt?: string;
  dataUnit: string;
  definition: string;
  geographyNote: string;
  classificationNote: string;
  license: string;
  licenseUrl: string;
  sourceUrl: string;
  tableUrl: string;
  viewId: string;
}

export const ACTIVE_VAT_ENTERPRISES_METADATA = generated.metadata as ActiveVatEnterpriseMetadata;
export const ACTIVE_VAT_ENTERPRISES_AGGREGATES = generated.aggregates;

const VALUES: Record<string, number> = generated.values;

export function getActiveVatEnterpriseCount(municipalityId: string): number | undefined {
  return VALUES[municipalityId];
}

export function getActiveVatEnterpriseValues(): Record<string, number> {
  return { ...VALUES };
}
