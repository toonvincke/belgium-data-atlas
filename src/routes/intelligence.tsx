import { createFileRoute } from "@tanstack/react-router";
import { TriangleAlert } from "lucide-react";
import { CartesianGrid, ReferenceLine, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from "recharts";
import { z } from "zod";

import { AXIS_TICK, ChartFrame, GRID_STROKE, TOOLTIP_STYLE } from "@/components/charts/ChartFrame";
import { DemoBadge, SourceTag } from "@/components/common/DemoBadge";
import { Panel, SectionLabel } from "@/components/common/Panel";
import {
  describeStrength,
  formatValue,
  getInsight,
  getInsightStats,
  getInsights,
  getMetricInfo,
  type Insight,
  type InsightStats,
} from "@/data";
import { cn } from "@/lib/utils";

const searchSchema = z.object({ insight: z.string().optional() });

export const Route = createFileRoute("/intelligence")({
  validateSearch: searchSchema,
  head: () => ({
    meta: [
      { title: "Intelligence · Belgium Insight" },
      {
        name: "description",
        content: "Discovery cards for possible relationships in Belgian public data. Correlation does not prove causation. Illustrative demo data.",
      },
      { property: "og:title", content: "Intelligence · Belgium Insight" },
      {
        property: "og:description",
        content: "Possible relationships worth a closer look. Correlation does not prove causation. Illustrative demo data.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: IntelligencePage,
});

function MiniScatter({ stats }: { stats: InsightStats }) {
  const w = 120;
  const h = 64;
  const xs = stats.points.map((p) => p.x);
  const ys = stats.points.map((p) => p.y);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="h-16 w-[7.5rem] shrink-0" aria-hidden>
      <path d={`M0.5 0V${h - 0.5}H${w}`} fill="none" stroke="var(--input)" />
      {stats.points.map((p) => (
        <circle
          key={p.municipalityId}
          cx={6 + ((p.x - x0) / (x1 - x0 || 1)) * (w - 12)}
          cy={h - 6 - ((p.y - y0) / (y1 - y0 || 1)) * (h - 12)}
          r={2}
          fill="var(--primary)"
          fillOpacity={0.8}
        />
      ))}
    </svg>
  );
}

function InsightDetail({ insight, stats }: { insight: Insight; stats: InsightStats }) {
  const x = getMetricInfo(insight.x);
  const y = getMetricInfo(insight.y);
  const xs = stats.points.map((p) => p.x);
  const [xMin, xMax] = [Math.min(...xs), Math.max(...xs)];
  const compact = (v: number) => new Intl.NumberFormat("en-GB", { notation: "compact" }).format(v);

  return (
    <Panel
      title={insight.title}
      aside={<DemoBadge label="Computed on demo data" />}
      bodyClassName="grid gap-5 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]"
    >
      <div className="min-w-0">
        <p className="text-[0.8125rem] text-muted-foreground">{insight.question}</p>
        <ChartFrame className="mt-3 h-80">
          <ScatterChart margin={{ top: 8, right: 16, bottom: 22, left: 4 }}>
            <CartesianGrid stroke={GRID_STROKE} />
            <XAxis
              type="number"
              dataKey="x"
              name={x.shortLabel}
              domain={["auto", "auto"]}
              tick={AXIS_TICK}
              tickLine={false}
              axisLine={{ stroke: GRID_STROKE }}
              tickFormatter={compact}
              label={{ value: `${x.label} (${x.unit})`, position: "bottom", offset: 4, fill: "var(--muted-foreground)", fontSize: 11 }}
            />
            <YAxis
              type="number"
              dataKey="y"
              name={y.shortLabel}
              domain={["auto", "auto"]}
              tick={AXIS_TICK}
              tickLine={false}
              axisLine={false}
              width={48}
              tickFormatter={compact}
            />
            <Tooltip
              cursor={{ stroke: "var(--input)", strokeDasharray: "3 3" }}
              content={({ active, payload }) => {
                const p = payload?.[0]?.payload as { name: string; x: number; y: number } | undefined;
                if (!active || !p) return null;
                return (
                  <div style={TOOLTIP_STYLE.contentStyle}>
                    <p className="font-medium">{p.name}</p>
                    <p className="mt-0.5 font-mono text-[0.6875rem] text-muted-foreground">
                      {`${x.shortLabel} ${formatValue(x, p.x)} · ${y.shortLabel} ${formatValue(y, p.y)}`}
                    </p>
                  </div>
                );
              }}
            />
            <ReferenceLine
              segment={[
                { x: xMin, y: stats.intercept + stats.slope * xMin },
                { x: xMax, y: stats.intercept + stats.slope * xMax },
              ]}
              stroke="var(--demo)"
              strokeDasharray="5 4"
              strokeOpacity={0.7}
              ifOverflow="extendDomain"
            />
            <Scatter data={stats.points} fill="var(--primary)" fillOpacity={0.85} isAnimationActive={false} />
          </ScatterChart>
        </ChartFrame>
        <p className="mt-1 text-xs text-subtle">
          {`Vertical axis: ${y.label} (${y.unit}). Each dot is one sample municipality; the dashed line is a simple linear fit.`}
        </p>
      </div>

      <div className="flex min-w-0 flex-col gap-4">
        <div className="rounded-md border border-border bg-background p-3">
          <SectionLabel>Pattern in the demo data</SectionLabel>
          <p className="mt-1.5 text-[0.9375rem] font-medium">{describeStrength(stats.r)}</p>
          <p className="mt-0.5 font-mono text-xs tabular-nums text-muted-foreground">
            {`r = ${stats.r.toFixed(2)} · n = ${stats.points.length} municipalities`}
          </p>
        </div>

        <div className="rounded-md border border-demo/30 bg-demo/5 p-3">
          <p className="flex items-center gap-1.5 text-[0.8125rem] font-medium text-demo">
            <TriangleAlert className="size-4" aria-hidden />
            Correlation does not prove causation
          </p>
          <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">
            Two things moving together can share a hidden cause, influence each other in either direction, or line up by
            chance. With only {stats.points.length} generated sample points, this pattern is a prompt for a question, not
            a finding.
          </p>
        </div>

        <div>
          <SectionLabel className="mb-1.5">Ways to read it</SectionLabel>
          <ul className="flex flex-col gap-1.5 text-[0.8125rem] text-muted-foreground">
            {insight.readings.map((r) => (
              <li key={r} className="border-l border-input pl-2.5">
                {r}
              </li>
            ))}
          </ul>
        </div>

        <div>
          <SectionLabel className="mb-1.5">What else could explain it</SectionLabel>
          <ul className="flex flex-wrap gap-1.5">
            {insight.confounders.map((c) => (
              <li key={c} className="rounded-full border border-border px-2 py-0.5 text-xs text-muted-foreground">
                {c}
              </li>
            ))}
          </ul>
        </div>

        <div className="mt-auto flex flex-col gap-0.5 border-t border-border pt-3">
          <SourceTag source={x.proposedSource} />
          {y.proposedSource !== x.proposedSource && <SourceTag source={y.proposedSource} />}
        </div>
      </div>
    </Panel>
  );
}

function IntelligencePage() {
  const search = Route.useSearch();
  const insights = getInsights();
  const active = getInsight(search.insight) ?? insights[0];

  return (
    <div className="mx-auto flex max-w-[90rem] flex-col gap-4 p-3 md:p-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="min-w-0">
          <h1 className="text-lg font-semibold tracking-tight">Possible relationships</h1>
          <p className="mt-0.5 max-w-2xl text-[0.8125rem] text-muted-foreground">
            Pairs of indicators that might be worth a closer look. Each card is a question to investigate, never a
            conclusion: correlation does not prove causation.
          </p>
        </div>
        <DemoBadge label="Patterns computed on demo data" />
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {insights.map((insight) => {
          const stats = getInsightStats(insight);
          const isActive = insight.id === active?.id;
          return (
            <Route.Link
              key={insight.id}
              to="."
              search={{ insight: insight.id }}
              replace
              resetScroll={false}
              aria-current={isActive ? "true" : undefined}
              className={cn(
                "group flex flex-col rounded-lg border bg-card p-3.5 text-left transition-colors focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring",
                isActive ? "border-primary/60 bg-primary/5" : "border-border hover:border-input",
              )}
            >
              <span className="label-caps">
                {`${getMetricInfo(insight.x).shortLabel} × ${getMetricInfo(insight.y).shortLabel}`}
              </span>
              <span className={cn("mt-1.5 text-[0.9375rem] font-medium leading-snug", isActive && "text-primary")}>
                {insight.title}
              </span>
              <span className="mt-1 text-xs leading-relaxed text-muted-foreground">{insight.question}</span>
              <span className="mt-3 flex items-end justify-between gap-3">
                <MiniScatter stats={stats} />
                <span className="text-right">
                  <span className="block font-mono text-sm tabular-nums">{`r = ${stats.r.toFixed(2)}`}</span>
                  <span className="block text-[0.6875rem] text-subtle">demo data</span>
                </span>
              </span>
            </Route.Link>
          );
        })}
      </div>

      {active && <InsightDetail insight={active} stats={getInsightStats(active)} />}
    </div>
  );
}
