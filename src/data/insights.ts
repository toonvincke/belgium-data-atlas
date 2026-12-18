import { getElectionResult } from "./elections";
import { getDerivedValue, getValue } from "./indicators";
import { getMunicipalities } from "./municipalities";
import type { Insight, MetricId } from "./types";

const INSIGHTS: Insight[] = [
  {
    id: "rail-density",
    title: "Spoorbereikbaarheid en bevolkingsdichtheid",
    question: "Zijn dichtbevolkte gemeenten beter bereikbaar per spoor?",
    x: "density",
    y: "railAccess",
    readings: [
      "Spoorlijnen werden vaak aangelegd tussen plaatsen die al dichtbevolkt waren.",
      "Goede verbindingen kunnen ook inwoners aantrekken, dus de richting is onduidelijk.",
    ],
    confounders: ["Historische opbouw van het net", "Reliëf", "Afstand tot Brussel", "Alternatieven met bus en tram"],
    dataStatus: "demo",
  },
  {
    id: "income-election",
    title: "Welvaart en concentratie van stemmen",
    question: "Hangt het aandeel van de grootste lijst bij de Kamerverkiezingen van 2024 samen met de fiscale welvaartsindex?",
    x: "income",
    y: "leadingListShare",
    readings: [
      "Een groot aandeel voor de grootste lijst wijst op minder versnipperde stemmen, niet op steun voor één specifieke ideologie.",
      "De grootste lijst kan per gemeente verschillen; deze maatstaf vergelijkt stemconcentratie, niet de populariteit van één partij.",
    ],
    confounders: ["Gewest en kieskring", "Taalgebied", "Stedelijkheid", "Lokale coalities", "Leeftijdsopbouw"],
    dataStatus: "real",
  },
];

export function getInsights(): Insight[] {
  return INSIGHTS;
}

export function getInsight(id: string | undefined): Insight | undefined {
  return INSIGHTS.find((i) => i.id === id);
}

/** Latest available value of any metric for a municipality. */
export function getMetricValue(municipalityId: string, metric: MetricId): number {
  switch (metric) {
    case "density":
    case "railAccess":
      return getDerivedValue(municipalityId, metric);
    case "leadingListShare":
      return getElectionResult(municipalityId, 2024)?.leadingListShare ?? 0;
    default:
      return getValue(municipalityId, metric) ?? 0;
  }
}

export interface InsightPoint {
  municipalityId: string;
  name: string;
  x: number;
  y: number;
}

export interface InsightStats {
  points: InsightPoint[];
  /** Pearson correlation coefficient computed on the selected dataset values. */
  r: number;
  slope: number;
  intercept: number;
}

export function pearson(xs: number[], ys: number[]): { r: number; slope: number; intercept: number } {
  const n = Math.min(xs.length, ys.length);
  if (n < 2) return { r: 0, slope: 0, intercept: 0 };
  const mx = xs.reduce((a, b) => a + b, 0) / n;
  const my = ys.reduce((a, b) => a + b, 0) / n;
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
  const points = getMunicipalities().map((m) => ({
    municipalityId: m.id,
    name: m.name,
    x: getMetricValue(m.id, insight.x),
    y: getMetricValue(m.id, insight.y),
  }));
  return { points, ...pearson(points.map((p) => p.x), points.map((p) => p.y)) };
}

export function describeStrength(r: number): string {
  const a = Math.abs(r);
  if (a < 0.2) return "Geen duidelijk verband";
  const strength = a < 0.45 ? "Zwak" : a < 0.7 ? "Matig" : "Sterk";
  return `${strength} ${r > 0 ? "positief" : "negatief"} verband`;
}
