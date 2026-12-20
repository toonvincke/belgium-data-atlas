import generated from "./generated/statbel-labour-market.json";
import type { Region } from "./types";

export type LabourMarketMetricId = "employment20to64" | "unemployment15to64" | "activity15to64";
export type LabourMarketGeography = Region | "België";

export interface LabourMarketPoint {
  year: number;
  value: number;
}

type GeographyCode = keyof typeof GEOGRAPHIES;

const REGION_CODES: Record<Region, GeographyCode> = {
  Brussel: "BE10",
  Vlaanderen: "BE2",
  Wallonië: "BE3",
};

const GEOGRAPHIES = generated.geographies;

export const LABOUR_MARKET_METADATA = generated.metadata;

export const LABOUR_MARKET_METRICS: {
  id: LabourMarketMetricId;
  label: string;
  ageLabel: string;
  definition: string;
}[] = [
  {
    id: "employment20to64",
    label: "Werkzaamheidsgraad",
    ageLabel: "20–64 jaar",
    definition: "Werkenden als aandeel van de bevolking van 20 tot en met 64 jaar.",
  },
  {
    id: "unemployment15to64",
    label: "ILO-werkloosheidsgraad",
    ageLabel: "15–64 jaar",
    definition: "Werklozen als aandeel van de beroepsbevolking (werkenden en werklozen) van 15 tot en met 64 jaar.",
  },
  {
    id: "activity15to64",
    label: "Activiteitsgraad",
    ageLabel: "15–64 jaar",
    definition: "De beroepsbevolking (werkenden en werklozen) als aandeel van de bevolking van 15 tot en met 64 jaar.",
  },
];

function geographyCode(geography: LabourMarketGeography): GeographyCode {
  return geography === "België" ? "BE" : REGION_CODES[geography];
}

export function getLabourMarketSeries(
  metric: LabourMarketMetricId,
  geography: LabourMarketGeography,
): LabourMarketPoint[] {
  return GEOGRAPHIES[geographyCode(geography)][metric].map((point) => ({ ...point }));
}

export function getLabourMarketLatest(
  metric: LabourMarketMetricId,
  geography: LabourMarketGeography,
): number | undefined {
  return getLabourMarketSeries(metric, geography).at(-1)?.value;
}

export function getLabourMarketContext(region: Region) {
  return {
    region: GEOGRAPHIES[REGION_CODES[region]],
    belgium: GEOGRAPHIES.BE,
  };
}
