import ageStructureData from "./generated/statbel-age-structure-2026.json";
import { getMunicipalities } from "./municipalities";
import type { Region } from "./types";

type AgeStructureRow = (typeof ageStructureData.municipalities)[number];

export interface AgeComposition {
  totalPopulation: number;
  under18: number;
  under18Share: number;
  age18to64: number;
  age18to64Share: number;
  age65plus: number;
  age65plusShare: number;
  age80plus: number;
  age80plusShare: number;
  age20to64: number;
  greyPressure: number;
}

function sumAgeRange(ages: number[], counts: number[], min: number, max = Number.POSITIVE_INFINITY): number {
  return ages.reduce((total, age, index) => {
    if (age < min || age > max) return total;
    return total + (counts[index] ?? 0);
  }, 0);
}

function percentage(value: number, total: number): number {
  return total > 0 ? Math.round((value / total) * 1000) / 10 : 0;
}

export function calculateAgeComposition(ages: number[], maleByAge: number[], femaleByAge: number[]): AgeComposition {
  if (ages.length !== maleByAge.length || ages.length !== femaleByAge.length) {
    throw new Error("Statbel age codes and sex-specific counts must have matching lengths.");
  }
  const combined = ages.map((_, index) => (maleByAge[index] ?? 0) + (femaleByAge[index] ?? 0));
  const totalPopulation = combined.reduce((sum, value) => sum + value, 0);
  const under18 = sumAgeRange(ages, combined, 0, 17);
  const age18to64 = sumAgeRange(ages, combined, 18, 64);
  const age20to64 = sumAgeRange(ages, combined, 20, 64);
  const age65plus = sumAgeRange(ages, combined, 65);
  const age80plus = sumAgeRange(ages, combined, 80);
  return {
    totalPopulation, under18, under18Share: percentage(under18, totalPopulation),
    age18to64, age18to64Share: percentage(age18to64, totalPopulation),
    age65plus, age65plusShare: percentage(age65plus, totalPopulation),
    age80plus, age80plusShare: percentage(age80plus, totalPopulation),
    age20to64, greyPressure: age20to64 > 0 ? Math.round((age65plus / age20to64) * 1000) / 10 : 0,
  };
}

const AGE_CODES = ageStructureData.ages;
const BY_MUNICIPALITY = new Map(
  ageStructureData.municipalities.map((row) => [row.id, calculateAgeComposition(AGE_CODES, row.maleByAge, row.femaleByAge)] as const),
);

export function getAgeComposition(municipalityId: string): AgeComposition | undefined {
  return BY_MUNICIPALITY.get(municipalityId);
}

/** Aggregate counts first, then recalculate shares and ratios from combined denominators. */
function aggregateAgeCompositions(values: AgeComposition[]): AgeComposition | undefined {
  if (values.length === 0) return undefined;
  const totalPopulation = values.reduce((sum, value) => sum + value.totalPopulation, 0);
  const under18 = values.reduce((sum, value) => sum + value.under18, 0);
  const age18to64 = values.reduce((sum, value) => sum + value.age18to64, 0);
  const age20to64 = values.reduce((sum, value) => sum + value.age20to64, 0);
  const age65plus = values.reduce((sum, value) => sum + value.age65plus, 0);
  const age80plus = values.reduce((sum, value) => sum + value.age80plus, 0);
  return {
    totalPopulation, under18, under18Share: percentage(under18, totalPopulation),
    age18to64, age18to64Share: percentage(age18to64, totalPopulation),
    age65plus, age65plusShare: percentage(age65plus, totalPopulation),
    age80plus, age80plusShare: percentage(age80plus, totalPopulation),
    age20to64, greyPressure: age20to64 > 0 ? Math.round((age65plus / age20to64) * 1000) / 10 : 0,
  };
}

/** Return a complete regional aggregate; incomplete municipal coverage is never silently summed. */
export function getRegionalAgeComposition(region: Region): AgeComposition | undefined {
  const municipalities = getMunicipalities().filter((municipality) => municipality.region === region);
  const values = municipalities.map((municipality) => BY_MUNICIPALITY.get(municipality.id));
  if (municipalities.length === 0 || values.some((value) => value === undefined)) return undefined;
  return aggregateAgeCompositions(values as AgeComposition[]);
}

/** Return a complete provincial aggregate; incomplete municipal coverage is never silently summed. */
export function getProvinceAgeComposition(province: string): AgeComposition | undefined {
  const municipalities = getMunicipalities().filter((municipality) => municipality.province === province);
  const values = municipalities.map((municipality) => BY_MUNICIPALITY.get(municipality.id));
  if (municipalities.length === 0 || values.some((value) => value === undefined)) return undefined;
  return aggregateAgeCompositions(values as AgeComposition[]);
}

/** Return a national aggregate only when all 565 current municipalities are represented. */
export function getBelgiumAgeComposition(): AgeComposition | undefined {
  const municipalities = getMunicipalities();
  const values = municipalities.map((municipality) => BY_MUNICIPALITY.get(municipality.id));
  if (municipalities.length !== 565 || values.some((value) => value === undefined)) return undefined;
  return aggregateAgeCompositions(values as AgeComposition[]);
}

export const AGE_COMPOSITION_METADATA = {
  referenceDate: "1 januari 2026",
  source: "Statbel",
  sourceUrl: "https://statbel.fgov.be/en/open-data?category=89",
  geography: "Huidige 565 Belgische gemeenten (REFNIS 2025)",
  definition: "Leeftijd op 1 januari van het referentiejaar. De aantallen per leeftijdsjaar zijn opgeteld over alle nationaliteits- en burgerlijke-staatcategorieën en beide geslachten.",
  greyPressure: "Aantal inwoners van 65 jaar en ouder per 100 inwoners van 20 tot en met 64 jaar. De noemer is dus 20–64 jaar, niet 18–64 jaar.",
  aggregation: "Gewestelijke en nationale totalen zijn berekend door de gemeentelijke aantallen per leeftijdsjaar op te tellen. Percentages en grijze druk zijn daarna opnieuw berekend met de geaggregeerde noemers.",
  communityAvailability: "De gebruikte Statbel-tabel bevat gemeentelijke gegevens, maar geen indeling naar Gemeenschap. Daarom wordt geen gemeenschapswaarde afgeleid en worden Brusselse inwoners niet aan een Gemeenschap toegewezen.",
} as const;

export type AgeStructureRecord = AgeStructureRow;
