import householdData from "./generated/statbel-households-2026.json";
import type { Region } from "./types";

export interface HouseholdCounts {
  totalHouseholds: number;
  privateHouseholds: number;
  singlePerson: number;
  marriedCouplesWithoutChildren: number;
  marriedCouplesWithChildren: number;
  unmarriedCouplesWithoutChildren: number;
  unmarriedCouplesWithChildren: number;
  singleParent: number;
  otherPrivate: number;
  collectiveHouseholds: number;
}

export interface HouseholdComposition extends HouseholdCounts {
  singlePersonShare: number;
  marriedCouplesWithoutChildrenShare: number;
  marriedCouplesWithChildrenShare: number;
  unmarriedCouplesWithoutChildrenShare: number;
  unmarriedCouplesWithChildrenShare: number;
  singleParentShare: number;
  otherPrivateShare: number;
}

type HouseholdRow = (typeof householdData.municipalities)[number];

function share(value: number, denominator: number): number {
  return denominator > 0 ? Math.round((value / denominator) * 1000) / 10 : 0;
}

function compose(counts: HouseholdCounts): HouseholdComposition {
  const denominator = counts.privateHouseholds;
  return {
    ...counts,
    singlePersonShare: share(counts.singlePerson, denominator),
    marriedCouplesWithoutChildrenShare: share(counts.marriedCouplesWithoutChildren, denominator),
    marriedCouplesWithChildrenShare: share(counts.marriedCouplesWithChildren, denominator),
    unmarriedCouplesWithoutChildrenShare: share(counts.unmarriedCouplesWithoutChildren, denominator),
    unmarriedCouplesWithChildrenShare: share(counts.unmarriedCouplesWithChildren, denominator),
    singleParentShare: share(counts.singleParent, denominator),
    otherPrivateShare: share(counts.otherPrivate, denominator),
  };
}

const BY_MUNICIPALITY = new Map(
  householdData.municipalities.map((row) => [row.id, compose(row)] as const),
);
const BY_PROVINCE = new Map(
  householdData.provinces.map((row) => [row.name, compose(row)] as const),
);
const BY_REGION = new Map(
  householdData.regions.map((row) => [row.name as Region, compose(row)] as const),
);
const BELGIUM = compose(householdData.belgium);

export function getHouseholdComposition(municipalityId: string): HouseholdComposition | undefined {
  return BY_MUNICIPALITY.get(municipalityId);
}

export function getProvinceHouseholdComposition(province: string): HouseholdComposition | undefined {
  return BY_PROVINCE.get(province);
}

export function getRegionalHouseholdComposition(region: Region): HouseholdComposition | undefined {
  return BY_REGION.get(region);
}

export function getBelgiumHouseholdComposition(): HouseholdComposition {
  return BELGIUM;
}

/** All household-type percentages use private households as their denominator. */
export const HOUSEHOLD_METADATA = {
  referenceDate: "1 januari 2026",
  source: "Statbel",
  sourceUrl: householdData.sourceUrl,
  definition: "Statbel telt private huishoudens afzonderlijk van collectieve huishoudens. De categorieën private huishoudens zijn gebaseerd op de samenstelling van het huishouden.",
  denominator: "Alle percentages per huishoudtype zijn berekend op het totaal aantal private huishoudens, niet op alle huishoudens of inwoners.",
  communityAvailability: "De bron publiceert geen indeling naar Gemeenschap. Er worden daarom geen gemeenschapswaarden afgeleid; het Brussels Hoofdstedelijk Gewest blijft een afzonderlijke gewestelijke eenheid.",
  geography: householdData.geography,
} as const;

export type HouseholdRecord = HouseholdRow;
