import { clamp, hash01, round } from "./demo";
import { getValue, latent } from "./indicators";
import { getMunicipalities } from "./municipalities";
import type { ElectionList, ElectionResult } from "./types";

/** Fictional lists: the prototype deliberately avoids real parties and real results. */
const LISTS: ElectionList[] = [
  { id: "A", label: "Lijst A" },
  { id: "B", label: "Lijst B" },
  { id: "C", label: "Lijst C" },
  { id: "D", label: "Lijst D" },
];

export const ELECTION_LABEL = "Voorbeeldverkiezing (fictieve lijsten)";

const RESULTS = new Map<string, ElectionResult>();
for (const m of getMunicipalities()) {
  const { urban, wealth } = latent(m);
  const age = clamp(((getValue(m.id, "medianAge") ?? 42) - 38) / 8, 0, 1);
  const raw = [
    0.08 + 0.22 * age + 0.07 * hash01(`${m.id}:A`),
    0.14 + 0.22 * urban + 0.07 * hash01(`${m.id}:B`),
    0.13 + 0.26 * wealth + 0.07 * hash01(`${m.id}:C`),
    0.08 + 0.1 * hash01(`${m.id}:D`),
  ];
  const total = raw.reduce((a, b) => a + b, 0);
  const shares = LISTS.map((l, i) => ({ listId: l.id, share: round(((raw[i] ?? 0) / total) * 100, 1) }));
  const leading = shares.reduce((best, s) => (s.share > best.share ? s : best));
  RESULTS.set(m.id, { municipalityId: m.id, shares, leadingListId: leading.listId });
}

export function getElectionLists(): ElectionList[] {
  return LISTS;
}

export function getElectionResult(municipalityId: string): ElectionResult | undefined {
  return RESULTS.get(municipalityId);
}
