import { getElectionResult } from "./elections";
import { getValue } from "./indicators";
import { getMunicipalities } from "./municipalities";
import type { Insight, MetricId } from "./types";

const INSIGHTS: Insight[] = [
  {
    id: "density-age",
    title: "Bevolkingsdichtheid en leeftijd",
    question: "Hoe hangt de bevolkingsdichtheid samen met de mediane leeftijd van gemeenten op 1 januari 2026?",
    x: "density",
    y: "medianAge",
    sourceLabel: "Statbel",
    referencePeriod: "Bevolkingsdichtheid en leeftijdsstructuur op 1 januari 2026",
    readings: [
      "Een verschil tussen dichtbevolkte en dunbevolkte gemeenten kan samengaan met verschillen in leeftijdsopbouw.",
      "Dit is een vergelijking tussen gemeenten; ze zegt niets rechtstreeks over de leeftijd of woonkeuze van individuele inwoners.",
    ],
    confounders: ["Woningmarkt", "Studentenpopulatie", "Migratie", "Gezinssamenstelling", "Gewest en stedelijkheid"],
  },
  {
    id: "income-election",
    title: "Welvaart en concentratie van stemmen",
    question: "Hangt de fiscale welvaartsindex samen met het aandeel van de grootste lijst bij de Kamerverkiezingen van 2024?",
    x: "income",
    y: "leadingListShare",
    sourceLabel: "Statbel · FOD Binnenlandse Zaken",
    referencePeriod: "Fiscale inkomens 2024 · Kamerverkiezingen 9 juni 2024",
    readings: [
      "Een groter aandeel voor de grootste lijst wijst op minder versnipperde stemmen, niet op steun voor één specifieke ideologie.",
      "De grootste lijst kan per gemeente verschillen; deze maatstaf vergelijkt stemconcentratie, niet de populariteit van één partij.",
    ],
    confounders: ["Gewest en kieskring", "Taalgebied", "Stedelijkheid", "Lokale coalities", "Leeftijdsopbouw"],
  },
  {
    id: "employment-unemployment",
    title: "Werkgelegenheid en werkloosheid",
    question: "Hoe hangen de gemeentelijke werkgelegenheids- en werkloosheidsgraden uit de Statbel Census 2021 samen?",
    x: "employmentRate",
    y: "censusUnemploymentRate",
    sourceLabel: "Statbel · Census 2021",
    referencePeriod: "Arbeidsmarktpositie eind 2020 · Census-referentiejaar 2021",
    readings: [
      "De werkgelegenheidsgraad gebruikt de bevolking van 20–64 jaar als noemer; de werkloosheidsgraad gebruikt de actieve bevolking van 15–64 jaar.",
      "De twee percentages beschrijven verschillende populaties en noemers. Ze zijn dus niet elkaars complement.",
    ],
    confounders: ["Leeftijdsopbouw", "Opleidingsniveau", "Pendelmobiliteit", "Regionale arbeidsmarkt", "Economische structuur"],
  },
];

export function getInsights(): Insight[] {
  return INSIGHTS;
}

export function getInsight(id: string | undefined): Insight | undefined {
  return INSIGHTS.find((i) => i.id === id);
}

/** Return only observed, official values; missing values are never imputed as zero. */
export function getMetricValue(municipalityId: string, metric: MetricId): number | undefined {
  if (metric === "leadingListShare") return getElectionResult(municipalityId, 2024)?.leadingListShare;
  return getValue(municipalityId, metric);
}

export interface InsightPoint {
  municipalityId: string;
  name: string;
  x: number;
  y: number;
}

export interface InsightStats {
  points: InsightPoint[];
  /** Pearson correlation coefficient computed on municipalities with both observations. */
  r: number;
  slope: number;
  intercept: number;
}

export function pearson(xs: number[], ys: number[]): { r: number; slope: number; intercept: number } {
  const n = Math.min(xs.length, ys.length);
  if (n < 2) return { r: 0, slope: 0, intercept: 0 };
  const mx = xs.slice(0, n).reduce((a, b) => a + b, 0) / n;
  const my = ys.slice(0, n).reduce((a, b) => a + b, 0) / n;
  let sxy = 0;
  let sxx = 0;
  let syy = 0;
  for (let i = 0; i < n; i++) {
    const dx = (xs[i] ?? 0) - mx;
    const dy = (ys[i] ?? 0) - my;
    sxy += dx * dy;
    sxx += dx * dx;
    syy += dy * dy;
  }
  if (sxx === 0 || syy === 0) return { r: 0, slope: 0, intercept: my };
  const slope = sxy / sxx;
  return { r: sxy / Math.sqrt(sxx * syy), slope, intercept: my - slope * mx };
}

export function getInsightStats(insight: Insight): InsightStats {
  const points = getMunicipalities().flatMap((municipality) => {
    const x = getMetricValue(municipality.id, insight.x);
    const y = getMetricValue(municipality.id, insight.y);
    return x === undefined || y === undefined || !Number.isFinite(x) || !Number.isFinite(y)
      ? []
      : [{ municipalityId: municipality.id, name: municipality.name, x, y }];
  });
  return { points, ...pearson(points.map((point) => point.x), points.map((point) => point.y)) };
}

export function describeStrength(r: number): string {
  const a = Math.abs(r);
  if (a < 0.2) return "Geen duidelijk verband";
  const strength = a < 0.45 ? "Zwak" : a < 0.7 ? "Matig" : "Sterk";
  return `${strength} ${r > 0 ? "positief" : "negatief"} verband`;
}
