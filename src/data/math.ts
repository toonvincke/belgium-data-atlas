/** Small numeric helpers shared by map and data presentation code. */
export function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}
