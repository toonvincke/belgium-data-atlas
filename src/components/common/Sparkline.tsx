import type { SeriesPoint } from "@/data";

/** Tiny trend line for a series; purely decorative next to the printed value. */
export function Sparkline({ series, className }: { series: SeriesPoint[]; className?: string }) {
  if (series.length < 2) return null;
  const w = 72;
  const h = 22;
  const values = series.map((p) => p.value);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const pts = series.map((p, i) => {
    const x = (i / (series.length - 1)) * (w - 4) + 2;
    const y = h - 3 - ((p.value - min) / span) * (h - 6);
    return [x, y] as const;
  });
  const last = pts[pts.length - 1];
  return (
    <svg viewBox={`0 0 ${w} ${h}`} width={w} height={h} className={className} aria-hidden>
      <polyline
        points={pts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ")}
        fill="none"
        stroke="var(--primary)"
        strokeOpacity={0.75}
        strokeWidth={1.25}
        strokeLinejoin="round"
        strokeLinecap="round"
      />
      {last && <circle cx={last[0]} cy={last[1]} r={1.8} fill="var(--primary)" />}
    </svg>
  );
}
