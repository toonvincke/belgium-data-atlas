import { getElectionResult } from "./elections";
import { getDerivedValue, getValue } from "./indicators";
import { getMunicipalities } from "./municipalities";
import type { Insight, MetricId } from "./types";

const INSIGHTS: Insight[] = [
  {
    id: "income-unemployment",
    title: "Income vs unemployment",
    question: "Do municipalities with higher incomes tend to have lower unemployment?",
    x: "income",
    y: "unemployment",
    readings: [
      "Local labour markets may shape both what people earn and how many are out of work.",
      "The pattern could differ strongly between regions and between cities and smaller towns.",
    ],
    confounders: ["Education levels", "Sector mix of local employers", "Commuting to nearby cities", "Age structure"],
  },
  {
    id: "rail-density",
    title: "Rail accessibility vs population density",
    question: "Are denser municipalities better connected by rail?",
    x: "density",
    y: "railAccess",
    readings: [
      "Rail lines were often built to connect places that were already dense.",
      "Good connections can also attract residents, so the direction is unclear.",
    ],
    confounders: ["Historical network design", "Topography", "Distance to Brussels", "Bus and tram alternatives"],
  },
  {
    id: "age-election",
    title: "Age structure vs election results",
    question: "Does a municipality's median age relate to the vote share of a given list?",
    x: "medianAge",
    y: "listAShare",
    readings: [
      "Voting patterns can vary with age, but municipalities are not individuals.",
      "A municipal pattern says nothing certain about how any one person voted.",
    ],
    confounders: ["Region and language community", "Income and housing", "Urban or rural setting", "Local candidates"],
  },
  {
    id: "size-age",
    title: "Population size vs median age",
    question: "Are larger municipalities younger on average?",
    x: "population",
    y: "medianAge",
    readings: [
      "Cities with universities and jobs may draw younger residents.",
      "Families may move out to smaller municipalities later in life.",
    ],
    confounders: ["Student populations", "Housing prices", "Migration flows", "Care facilities"],
  },
];

export function getInsights(): Insight[] {
  return INSIGHTS;
}

export function getInsight(id: string | undefined): Insight | undefined {
  return INSIGHTS.find((i) => i.id === id);
}

/** Latest demo value of any metric for a municipality. */
export function getMetricValue(municipalityId: string, metric: MetricId): number {
  switch (metric) {
    case "density":
    case "railAccess":
      return getDerivedValue(municipalityId, metric);
    case "listAShare":
      return getElectionResult(municipalityId)?.shares.find((s) => s.listId === "A")?.share ?? 0;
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
  /** Pearson correlation coefficient computed on the demo values. */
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
  const strength = a < 0.2 ? "No clear" : a < 0.45 ? "Weak" : a < 0.7 ? "Moderate" : "Strong";
  if (a < 0.2) return `${strength} relationship`;
  return `${strength} ${r > 0 ? "positive" : "negative"} relationship`;
}
