import adiData from "./generated/statbel-adi-2020-2024.json";
import { getMunicipality } from "./municipalities";
import type { Region, SeriesPoint } from "./types";

export type ADIValueKey = "medianIncome" | "administrativePovertyRisk";

export interface ADIRecord {
  year: number;
  municipalityId: string;
  municipalityName: string;
  eligiblePopulation: number;
  notEligiblePopulation: number;
  notEligibleShare: number;
  internationalEmploymentImputationShare: number;
  qualityStatus: "ok" | "warning" | "suppressed";
  medianIncome: number | null;
  administrativePovertyRisk: number | null;
  q1: number | null;
  q3: number | null;
  interquartileRange: number | null;
  includesHerstappe: boolean;
}

export interface ADIBenchmark {
  nisCode: string;
  name: string;
  notEligibleShare: number;
  personsInScope: number;
  q1: number;
  medianIncome: number;
  q3: number;
  interquartileRange: number;
  administrativePovertyRisk: number;
  benchmarkOnly: true;
}

const BY_MUNICIPALITY_YEAR = new Map(
  adiData.records.map((record) => [`${record.municipalityId}:${record.year}`, record] as const),
);
const BENCHMARKS_BY_NAME = new Map(
  adiData.benchmarks.map((record) => [record.name, record] as const),
);
const GERMAN_COMMUNITY_IDS = new Set(adiData.metadata.germanCommunityMunicipalityIds);
const REGION_BENCHMARK_NAMES: Record<Region, string> = {
  Vlaanderen: "Vlaams Gewest",
  Wallonië: "Waals Gewest",
  Brussel: "Brussels Hoofdstedelijk Gewest",
};

export function getADIRecord(municipalityId: string, year = 2024): ADIRecord | undefined {
  return BY_MUNICIPALITY_YEAR.get(`${municipalityId}:${year}`);
}

export function getADIValue(
  municipalityId: string,
  indicator: ADIValueKey,
  year: number,
): number | undefined {
  const record = getADIRecord(municipalityId, year);
  if (!record || record.qualityStatus === "suppressed") return undefined;
  return record[indicator] ?? undefined;
}

export function getADISeries(municipalityId: string, indicator: ADIValueKey): SeriesPoint[] {
  return adiData.metadata.referenceYears.flatMap((year) => {
    const value = getADIValue(municipalityId, indicator, year);
    return value === undefined ? [] : [{ year, value }];
  });
}

export function getADIBenchmarkContext(municipalityId: string) {
  const municipality = getMunicipality(municipalityId);
  if (!municipality) return undefined;
  return {
    province: municipality.region === "Brussel"
      ? undefined
      : BENCHMARKS_BY_NAME.get(`Provincie ${municipality.province}`),
    region: BENCHMARKS_BY_NAME.get(REGION_BENCHMARK_NAMES[municipality.region]),
    community: GERMAN_COMMUNITY_IDS.has(municipalityId)
      ? BENCHMARKS_BY_NAME.get("Duitstalige Gemeenschap")
      : undefined,
    belgium: BENCHMARKS_BY_NAME.get("België"),
  };
}

export function getADIProfileContext(municipalityId: string) {
  const municipality = getMunicipality(municipalityId);
  if (!municipality) return undefined;
  return {
    municipality: getADIRecord(municipalityId, 2024),
    benchmarks: getADIBenchmarkContext(municipalityId),
    herstappeCombined: municipalityId === adiData.metadata.combinedMunicipalityId,
    noSeparateRecord: adiData.metadata.notSeparatelyPublishedMunicipalityIds.includes(municipalityId),
  };
}

export const ADI_METADATA = {
  incomeYears: adiData.metadata.referenceYears,
  latestYear: 2024,
  populationReferenceDate: "1 januari 2025",
  administrativePovertyThreshold2024: adiData.metadata.administrativePovertyThreshold2024,
  source: "Statbel DataLab",
  sourceUrl: adiData.metadata.sourcePage,
  medianDefinition: "Mediaan equivalent administratief beschikbaar inkomen per persoon, gecorrigeerd voor de huishoudsamenstelling.",
  povertyDefinition: "Percentage personen met een equivalent administratief beschikbaar inkomen onder 60% van de nationale mediaan.",
  qualityDefinition: "Statbel controleert zowel het aandeel ontbrekende/niet-bruikbare inkomens als het aandeel imputaties wegens internationale tewerkstelling. 10–15% geeft een waarschuwing; boven 15% wordt niet gepubliceerd.",
  limitation: "ADI combineert belastbare, niet-belastbare en geselecteerde gesimuleerde inkomsten, maar omvat niet alle inkomenscomponenten van SILC. Het is geen perfecte vervanging van SILC. Medianen, kwartielen en armoederisico zijn bruikbaar; gemiddelden, Gini en S80/S20 worden niet berekend.",
  benchmarkNote: "ADI-cijfers op nationaal, gewestelijk en provinciaal niveau zijn uitsluitend benchmarks. Officiële armoedecijfers op die niveaus blijven gebaseerd op SILC.",
  communityNote: "Er is een afzonderlijke Duitstalige Gemeenschapsbenchmark. Er zijn geen aparte ADI-benchmarks voor de Vlaamse of Franse Gemeenschap.",
  herstappeNote: "Statbel voegt Herstappe samen met Tongeren-Borgloon. Voor Herstappe bestaat geen afzonderlijk ADI-cijfer; de waarde van Tongeren-Borgloon omvat Herstappe.",
} as const;
