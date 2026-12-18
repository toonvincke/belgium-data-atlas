/** Deterministic helpers for generating illustrative demo values (no randomness at runtime). */

export const DEMO_NOTICE =
  "Illustratieve voorbeelddata. De waarden zijn gegenereerde invulwaarden, geen echte Belgische statistieken.";

/** Stable pseudo-random number in [0, 1) derived from a string key. */
export function hash01(key: string): number {
  let h = 2166136261;
  for (let i = 0; i < key.length; i++) {
    h ^= key.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  h ^= h >>> 15;
  h = Math.imul(h, 2246822519);
  h ^= h >>> 13;
  h = Math.imul(h, 3266489917);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}

export function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

export function round(value: number, decimals: number): number {
  const f = 10 ** decimals;
  return Math.round(value * f) / f;
}
