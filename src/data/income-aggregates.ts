import aggregateData from "./generated/statbel-fiscal-income-aggregates-2024.json";
import { getFiscalIncome } from "./indicators";
import { getMunicipality } from "./municipalities";
import type { Region } from "./types";

export interface FiscalIncomeAggregate {
  name: string;
  nisCode: string;
  zeroIncomeDeclarations: number;
  taxableDeclarations: number;
  totalDeclarations: number;
  residentPopulation: number;
  totalNetTaxableIncome: number;
  averageNetTaxableIncomePerDeclaration: number;
  medianNetTaxableIncomePerDeclaration: number;
  averageNetTaxableIncomePerResident: number;
  wealthIndex: number;
}

const BY_PROVINCE = new Map(
  aggregateData.provinces.map((row) => [row.name.replace("Provincie ", ""), row] as const),
);
const BY_REGION = new Map(
  aggregateData.regions.map((row) => [row.name as Region, row] as const),
);
const GERMAN_COMMUNITY = aggregateData.communities[0];
const GERMAN_COMMUNITY_IDS = new Set(aggregateData.metadata.germanCommunityMunicipalityIds);
const BELGIUM = aggregateData.belgium;

export function getProvinceIncomeAggregate(province: string): FiscalIncomeAggregate | undefined {
  return BY_PROVINCE.get(province);
}

export function getRegionalIncomeAggregate(region: Region): FiscalIncomeAggregate | undefined {
  return BY_REGION.get(region);
}

export function getBelgiumIncomeAggregate(): FiscalIncomeAggregate {
  return BELGIUM;
}

export function getGermanCommunityIncomeAggregate(): FiscalIncomeAggregate {
  return GERMAN_COMMUNITY;
}

/** Context uses official geographic aggregates; Brussels is never treated as a province. */
export function getFiscalIncomeContext(municipalityId: string) {
  const municipality = getMunicipality(municipalityId);
  const fiscalIncome = getFiscalIncome(municipalityId);
  const region = municipality ? getRegionalIncomeAggregate(municipality.region) : undefined;
  if (!municipality || !fiscalIncome || !region) return undefined;
  return {
    municipality: fiscalIncome,
    province: municipality.region === "Brussel" ? undefined : getProvinceIncomeAggregate(municipality.province),
    region,
    community: GERMAN_COMMUNITY_IDS.has(municipalityId) ? GERMAN_COMMUNITY : undefined,
    belgium: BELGIUM,
  };
}

export const FISCAL_INCOME_METADATA = {
  incomeYear: aggregateData.metadata.incomeYear,
  assessmentYear: aggregateData.metadata.assessmentYear,
  residentPopulationReferenceDate: "1 januari 2025",
  source: "Statbel",
  sourceUrl: aggregateData.metadata.sourcePage,
  definition: "Gemiddeld netto belastbaar inkomen per inwoner = totaal netto belastbaar inkomen gedeeld door de officiële residentiële bevolking op 1 januari van het aanslagjaar.",
  wealthIndex: "De welvaartsindex vergelijkt het gemiddelde netto belastbare inkomen per inwoner met België (België = 100).",
  limitation: "Deze fiscale statistiek omvat alleen inkomsten die onderworpen zijn aan de personenbelasting. Niet-belastbare inkomsten zijn niet inbegrepen. Dit is dus geen beschikbaar inkomen, armoedecijfer of vermogen.",
  communityAvailability: aggregateData.metadata.definitions.communityCoverage,
} as const;
