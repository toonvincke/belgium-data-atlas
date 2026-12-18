import censusData from "./generated/census-labour-market-2021.json";

export interface CensusAgeGroup {
  totalPopulation: number;
  activePopulation: number;
  employedPopulation: number;
  unemployedPopulation: number;
  inactivePopulation: number;
  employmentRate: number;
  unemploymentRate: number | null;
  activityRate: number;
  sourceMunicipalityCount: number;
}

export interface CensusLabourMarketRecord {
  id: string;
  name: string;
  age15to64: CensusAgeGroup;
  age20to64: CensusAgeGroup;
}

const BY_MUNICIPALITY = new Map(
  censusData.municipalities.map((row) => [row.id, row] as const),
);

export function getCensusLabourMarket(municipalityId: string): CensusLabourMarketRecord | undefined {
  return BY_MUNICIPALITY.get(municipalityId) as CensusLabourMarketRecord | undefined;
}

export function getCensusLabourMarketRecords(): CensusLabourMarketRecord[] {
  return censusData.municipalities as CensusLabourMarketRecord[];
}
