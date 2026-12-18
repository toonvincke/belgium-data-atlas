import type { ReactElement } from "react";
import { ResponsiveContainer } from "recharts";

import { useMounted } from "@/components/common/useMounted";
import { cn } from "@/lib/utils";

/** Fixed-height chart area. Charts measure the browser, so they render after mount. */
export function ChartFrame({ children, className }: { children: ReactElement; className?: string }) {
  const mounted = useMounted();
  return (
    <div className={cn("h-64 w-full", className)}>
      {mounted ? (
        <ResponsiveContainer width="100%" height="100%">
          {children}
        </ResponsiveContainer>
      ) : (
        <div className="h-full w-full animate-pulse rounded-md bg-muted/40" />
      )}
    </div>
  );
}

export const AXIS_TICK = { fill: "var(--subtle)", fontSize: 11, fontFamily: "var(--font-sans)" } as const;
export const GRID_STROKE = "var(--border)";
export const TOOLTIP_STYLE = {
  contentStyle: {
    background: "var(--popover)",
    border: "1px solid var(--input)",
    borderRadius: 6,
    fontSize: 12,
    padding: "6px 10px",
  },
  labelStyle: { color: "var(--subtle)", fontFamily: "var(--font-sans)", fontSize: 11, marginBottom: 2 },
  itemStyle: { color: "var(--foreground)", padding: 0 },
} as const;

export const SERIES_COLORS = ["var(--chart-1)", "var(--chart-2)", "var(--chart-3)", "var(--chart-4)"] as const;
