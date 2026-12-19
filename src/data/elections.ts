import electionData from "./generated/elections-chamber-2019-2024.json";
import additionalElectionData from "./generated/elections-2024-european-regional.json";
import type { ElectionList, ElectionResult, ElectionResultType } from "./types";

export type ElectionYear = 2019 | 2024;
export const ELECTION_YEARS: ElectionYear[] = [2019, 2024];
export const ELECTION_LABEL = "Federale Kamerverkiezingen";

type ElectionRecord = (typeof electionData.municipalities)[number];
type AdditionalElectionRecord = (typeof additionalElectionData.municipalities)[number];
const RESULTS_BY_MUNICIPALITY = new Map(
  electionData.municipalities.map((row) => [row.id, row] as const),
);
const ADDITIONAL_RESULTS_BY_MUNICIPALITY = new Map(
  additionalElectionData.municipalities.map((row) => [row.id, row] as const),
);

function colourHash(value: string): number {
  let hash = 0;
  for (const char of value) hash = (hash * 31 + char.charCodeAt(0)) >>> 0;
  return hash;
}

/**
 * Recognisable Belgian party brand colours. Major parties use a fixed colour
 * across every election type and year; smaller/local lists retain a stable
 * generated fallback so they remain distinguishable.
 */
const PARTY_COLOURS: Record<string, string> = {
  "n-va": "#FFD500",
  "vlaams-belang": "#171717",
  "cd-v": "#F28C28",
  "vooruit": "#E94B35",
  "vooruit-brussels": "#E94B35",
  "ps": "#E30613",
  "mr": "#0756A5",
  "open-vld": "#1687C9",
  "groen": "#55A630",
  "ecolo": "#78BE20",
  "pvda": "#C8102E",
  "ptb": "#C8102E",
  "ptb-pvda": "#C8102E",
  "les-engages": "#00A6A6",
  "defi": "#D41480",
  "sp": "#E94B35",
};

export function getElectionListColor(listId: string): string {
  const normalized = listId.trim().toLocaleLowerCase("en");
  const partyColour = PARTY_COLOURS[normalized];
  if (partyColour) return partyColour;

  const hue = (colourHash(normalized) * 137.508) % 360;
  return `hsl(${hue.toFixed(0)} 62% 54%)`;
}

export function getElectionResult(
  municipalityId: string,
  year: ElectionYear = 2024,
): ElectionResult | undefined {
  const record = RESULTS_BY_MUNICIPALITY.get(municipalityId) as ElectionRecord | undefined;
  const raw = record?.elections[String(year) as "2019" | "2024"];
  if (!raw) return undefined;
  const shares = raw.lists.map((list) => ({
    listId: list.id,
    label: list.name,
    votes: list.votes,
    share: list.share,
  }));
  return {
    municipalityId,
    year,
    validVotes: raw.validVotes,
    blankVotes: raw.blankVotes,
    blankShare: raw.blankShare,
    shares,
    leadingListId: raw.leadingListId,
    leadingListShare: raw.leadingListShare,
  };
}

export function getElectionLists(year: ElectionYear = 2024): ElectionList[] {
  const labels = new Map<string, Map<string, number>>();
  for (const municipality of electionData.municipalities) {
    const raw = municipality.elections[String(year) as "2019" | "2024"];
    for (const list of raw.lists) {
      const variants = labels.get(list.id) ?? new Map<string, number>();
      variants.set(list.name, (variants.get(list.name) ?? 0) + 1);
      labels.set(list.id, variants);
    }
  }
  return [...labels.entries()]
    .map(([id, variants]) => {
      const label = [...variants.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], "nl"))[0]?.[0] ?? id;
      return { id, label, color: getElectionListColor(id) };
    })
    .sort((a, b) => a.label.localeCompare(b.label, "nl"));
}

export function getLeadingListCounts(year: ElectionYear = 2024): (ElectionList & { count: number })[] {
  const lists = new Map(getElectionLists(year).map((list) => [list.id, list] as const));
  const counts = new Map<string, number>();
  for (const municipality of electionData.municipalities) {
    const result = municipality.elections[String(year) as "2019" | "2024"];
    counts.set(result.leadingListId, (counts.get(result.leadingListId) ?? 0) + 1);
  }
  return [...counts.entries()]
    .map(([id, count]) => ({ ...(lists.get(id) ?? { id, label: id, color: getElectionListColor(id) }), count }))
    .sort((a, b) => b.count - a.count || a.label.localeCompare(b.label, "nl"))
    .slice(0, 6);
}


/** Official 2024 European, regional and German-speaking Community parliament results. */
export function getElectionResultByType(
  municipalityId: string,
  type: ElectionResultType,
): ElectionResult | undefined {
  const record = ADDITIONAL_RESULTS_BY_MUNICIPALITY.get(municipalityId) as AdditionalElectionRecord | undefined;
  const raw = record?.[type];
  if (!raw) return undefined;
  return {
    municipalityId,
    year: 2024,
    ...("parliament" in raw ? { parliament: raw.parliament } : {}),
    validVotes: raw.validVotes,
    blankVotes: raw.blankVotes,
    blankShare: raw.blankShare,
    shares: raw.lists.map((list) => ({
      listId: list.id,
      label: list.name,
      votes: list.votes,
      share: list.share,
    })),
    leadingListId: raw.leadingListId,
    leadingListShare: raw.leadingListShare,
  };
}

export function getElectionListsByType(type: ElectionResultType): ElectionList[] {
  const labels = new Map<string, Map<string, number>>();
  for (const municipality of additionalElectionData.municipalities) {
    const raw = municipality[type];
    if (!raw) continue;
    for (const list of raw.lists) {
      const variants = labels.get(list.id) ?? new Map<string, number>();
      variants.set(list.name, (variants.get(list.name) ?? 0) + 1);
      labels.set(list.id, variants);
    }
  }
  return [...labels.entries()]
    .map(([id, variants]) => {
      const label = [...variants.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], "nl"))[0]?.[0] ?? id;
      return { id, label, color: getElectionListColor(id) };
    })
    .sort((a, b) => a.label.localeCompare(b.label, "nl"));
}

export function getLeadingListCountsByType(type: ElectionResultType): (ElectionList & { count: number })[] {
  const lists = new Map(getElectionListsByType(type).map((list) => [list.id, list] as const));
  const counts = new Map<string, number>();
  for (const municipality of additionalElectionData.municipalities) {
    const result = municipality[type];
    if (!result) continue;
    counts.set(result.leadingListId, (counts.get(result.leadingListId) ?? 0) + 1);
  }
  return [...counts.entries()]
    .map(([id, count]) => ({ ...(lists.get(id) ?? { id, label: id, color: getElectionListColor(id) }), count }))
    .sort((a, b) => b.count - a.count || a.label.localeCompare(b.label, "nl"))
    .slice(0, 6);
}
