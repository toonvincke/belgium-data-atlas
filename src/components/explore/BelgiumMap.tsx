import { Maximize, Minus, Plus } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";

import { DemoBadge } from "@/components/common/DemoBadge";
import {
  BELGIUM_OUTLINE,
  MAP_HEIGHT,
  MAP_WIDTH,
  clamp,
  getElectionLists,
  getElectionResult,
  getMunicipalities,
  getRailLinks,
  getValue,
  hasStation,
  project,
  type LayerId,
} from "@/data";

const MIN_ZOOM = 1;
const MAX_ZOOM = 6;

interface View {
  k: number;
  x: number;
  y: number;
}

const HOME: View = { k: 1, x: 0, y: 0 };

function clampView(v: View): View {
  const k = clamp(v.k, MIN_ZOOM, MAX_ZOOM);
  return {
    k,
    x: clamp(v.x, MAP_WIDTH * 0.7 - MAP_WIDTH * k, MAP_WIDTH * 0.3),
    y: clamp(v.y, MAP_HEIGHT * 0.7 - MAP_HEIGHT * k, MAP_HEIGHT * 0.3),
  };
}

const OUTLINE_PATH =
  BELGIUM_OUTLINE.map(([lon, lat], i) => {
    const p = project(lon, lat);
    return `${i === 0 ? "M" : "L"}${p.x.toFixed(1)} ${p.y.toFixed(1)}`;
  }).join(" ") + " Z";

const MERIDIANS = [3, 4, 5, 6];
const PARALLELS = [50, 51];
const NEIGHBOURS = [
  { label: "North Sea", lon: 2.75, lat: 51.42 },
  { label: "Netherlands", lon: 5.35, lat: 51.52 },
  { label: "Germany", lon: 6.3, lat: 50.95 },
  { label: "Luxembourg", lon: 6.15, lat: 49.78 },
  { label: "France", lon: 3.6, lat: 50.08 },
];

export const LIST_COLORS: Record<string, string> = {
  A: "var(--chart-2)",
  B: "var(--chart-3)",
  C: "var(--chart-5)",
  D: "var(--chart-4)",
};

export function BelgiumMap({
  layers,
  selectedId,
  onSelect,
}: {
  layers: ReadonlySet<LayerId>;
  selectedId: string | undefined;
  onSelect: (id: string) => void;
}) {
  const svgRef = useRef<SVGSVGElement>(null);
  const [view, setView] = useState<View>(HOME);
  const [pxPerUnit, setPxPerUnit] = useState(0.62);
  const [hoveredId, setHoveredId] = useState<string | undefined>();
  const pointers = useRef(new Map<number, { x: number; y: number }>());
  const moved = useRef(false);

  const municipalities = getMunicipalities();
  const nodes = useMemo(() => {
    const pops = municipalities.map((m) => getValue(m.id, "population") ?? 0);
    const rates = municipalities.map((m) => getValue(m.id, "unemployment") ?? 0);
    const maxPop = Math.max(...pops);
    const minRate = Math.min(...rates);
    const maxRate = Math.max(...rates);
    return municipalities.map((m, i) => ({
      m,
      ...project(m.lon, m.lat),
      popRadius: 7 + Math.sqrt((pops[i] ?? 0) / maxPop) * 30,
      rateT: ((rates[i] ?? 0) - minRate) / (maxRate - minRate || 1),
      leading: getElectionResult(m.id)?.leadingListId,
      station: hasStation(m.id),
    }));
  }, [municipalities]);
  const nodeById = useMemo(() => new Map(nodes.map((n) => [n.m.id, n])), [nodes]);

  /** Convert a screen position into the SVG's viewBox coordinates. */
  const toSvg = useCallback((clientX: number, clientY: number) => {
    const ctm = svgRef.current?.getScreenCTM();
    if (!ctm) return { x: 0, y: 0 };
    const p = new DOMPoint(clientX, clientY).matrixTransform(ctm.inverse());
    return { x: p.x, y: p.y };
  }, []);

  const zoomAt = useCallback((px: number, py: number, factor: number) => {
    setView((v) => {
      const k = clamp(v.k * factor, MIN_ZOOM, MAX_ZOOM);
      const r = k / v.k;
      return clampView({ k, x: px - (px - v.x) * r, y: py - (py - v.y) * r });
    });
  }, []);

  // Native, non-passive wheel listener so the page does not scroll or pinch-zoom behind the map.
  useEffect(() => {
    const el = svgRef.current;
    if (!el) return;
    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      const dy = e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? 100 : 1);
      const p = toSvg(e.clientX, e.clientY);
      zoomAt(p.x, p.y, Math.exp(-dy * (e.ctrlKey ? 0.01 : 0.0015)));
    };
    el.addEventListener("wheel", onWheel, { passive: false });
    return () => el.removeEventListener("wheel", onWheel);
  }, [toSvg, zoomAt]);

  // Track how many screen pixels one viewBox unit covers, so nodes and labels keep a fixed size.
  useEffect(() => {
    const el = svgRef.current;
    if (!el) return;
    const measure = () => {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) setPxPerUnit(Math.min(r.width / MAP_WIDTH, r.height / MAP_HEIGHT));
    };
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const onPointerDown = (e: ReactPointerEvent<SVGSVGElement>) => {
    pointers.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pointers.current.size === 1) moved.current = false;
  };

  const onPointerMove = (e: ReactPointerEvent<SVGSVGElement>) => {
    const prev = pointers.current.get(e.pointerId);
    if (!prev) return;
    const all = [...pointers.current.entries()];
    if (all.length === 1) {
      const dx = e.clientX - prev.x;
      const dy = e.clientY - prev.y;
      if (!moved.current && Math.hypot(dx, dy) < 4) return;
      if (!moved.current) {
        moved.current = true;
        e.currentTarget.setPointerCapture(e.pointerId);
      }
      const a = toSvg(prev.x, prev.y);
      const b = toSvg(e.clientX, e.clientY);
      setView((v) => clampView({ ...v, x: v.x + b.x - a.x, y: v.y + b.y - a.y }));
    } else if (all.length === 2) {
      const other = all.find(([id]) => id !== e.pointerId)?.[1];
      if (other) {
        moved.current = true;
        const before = Math.hypot(prev.x - other.x, prev.y - other.y);
        const after = Math.hypot(e.clientX - other.x, e.clientY - other.y);
        const mid = toSvg((e.clientX + other.x) / 2, (e.clientY + other.y) / 2);
        if (before > 0) zoomAt(mid.x, mid.y, after / before);
      }
    }
    pointers.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
  };

  const onPointerEnd = (e: ReactPointerEvent<SVGSVGElement>) => {
    pointers.current.delete(e.pointerId);
  };

  const select = (id: string) => {
    if (moved.current) return;
    onSelect(id);
  };

  const inv = 1 / (view.k * pxPerUnit);
  const show = (id: LayerId) => layers.has(id);
  const selected = nodeById.get(selectedId ?? "");
  const lists = getElectionLists();

  return (
    <div className="relative h-full w-full overflow-hidden bg-background">
      <svg
        ref={svgRef}
        viewBox={`0 0 ${MAP_WIDTH} ${MAP_HEIGHT}`}
        className="h-full w-full cursor-grab touch-none select-none active:cursor-grabbing"
        role="group"
        aria-label="Schematic map of Belgium with sample municipalities"
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerEnd}
        onPointerCancel={onPointerEnd}
      >
        <defs>
          <pattern id="map-dots" width="14" height="14" patternUnits="userSpaceOnUse">
            <circle cx="2" cy="2" r="1" fill="var(--foreground)" fillOpacity="0.09" />
          </pattern>
          <clipPath id="map-clip">
            <path d={OUTLINE_PATH} />
          </clipPath>
        </defs>

        <g transform={`translate(${view.x} ${view.y}) scale(${view.k})`}>
          {/* Graticule */}
          <g stroke="var(--foreground)" strokeOpacity="0.06" vectorEffect="non-scaling-stroke">
            {MERIDIANS.map((lon) => {
              const x = project(lon, 0).x;
              return <line key={lon} x1={x} x2={x} y1={-400} y2={MAP_HEIGHT + 400} vectorEffect="non-scaling-stroke" />;
            })}
            {PARALLELS.map((lat) => {
              const y = project(0, lat).y;
              return <line key={lat} x1={-400} x2={MAP_WIDTH + 400} y1={y} y2={y} vectorEffect="non-scaling-stroke" />;
            })}
          </g>
          {MERIDIANS.map((lon) => (
            <g key={lon} transform={`translate(${project(lon, 0).x} ${project(0, 49.42).y}) scale(${inv})`}>
              <text x={5} y={0} className="fill-subtle font-mono text-[9px]" opacity={0.7}>{`${lon}°E`}</text>
            </g>
          ))}
          {PARALLELS.map((lat) => (
            <g key={lat} transform={`translate(${project(2.42, 0).x} ${project(0, lat).y}) scale(${inv})`}>
              <text x={0} y={-5} className="fill-subtle font-mono text-[9px]" opacity={0.7}>{`${lat}°N`}</text>
            </g>
          ))}
          {NEIGHBOURS.map((n) => {
            const p = project(n.lon, n.lat);
            return (
              <g key={n.label} transform={`translate(${p.x} ${p.y}) scale(${inv})`}>
                <text textAnchor="middle" className="fill-subtle font-mono text-[9px] uppercase tracking-[0.2em]" opacity={0.55}>
                  {n.label}
                </text>
              </g>
            );
          })}

          {/* Land */}
          <path d={OUTLINE_PATH} fill="var(--map-land)" />
          <rect width={MAP_WIDTH} height={MAP_HEIGHT} fill="url(#map-dots)" clipPath="url(#map-clip)" />
          <path
            d={OUTLINE_PATH}
            fill="none"
            stroke="var(--map-line)"
            strokeWidth={1.25}
            strokeLinejoin="round"
            vectorEffect="non-scaling-stroke"
          />

          {/* Rail links */}
          {show("rail") &&
            getRailLinks().map((l) => {
              const a = nodeById.get(l.from);
              const b = nodeById.get(l.to);
              if (!a || !b) return null;
              const active = selectedId === l.from || selectedId === l.to;
              return (
                <line
                  key={`${l.from}-${l.to}`}
                  x1={a.x}
                  y1={a.y}
                  x2={b.x}
                  y2={b.y}
                  stroke={active ? "var(--primary)" : "var(--foreground)"}
                  strokeOpacity={active ? 0.8 : 0.22}
                  strokeWidth={active ? 1.5 : 1}
                  strokeDasharray="5 4"
                  vectorEffect="non-scaling-stroke"
                />
              );
            })}

          {/* Selection crosshair */}
          {selected && (
            <g stroke="var(--primary)" strokeOpacity="0.25" strokeDasharray="2 5">
              <line x1={selected.x} x2={selected.x} y1={-400} y2={MAP_HEIGHT + 400} vectorEffect="non-scaling-stroke" />
              <line x1={-400} x2={MAP_WIDTH + 400} y1={selected.y} y2={selected.y} vectorEffect="non-scaling-stroke" />
            </g>
          )}

          {/* Population halos sit below every node */}
          {show("population") &&
            nodes.map((n) => (
              <g key={n.m.id} transform={`translate(${n.x} ${n.y}) scale(${inv})`} pointerEvents="none">
                <circle r={n.popRadius} fill="var(--primary)" fillOpacity={0.09} stroke="var(--primary)" strokeOpacity={0.3} />
              </g>
            ))}

          {/* Nodes */}
          {nodes.map((n) => {
            const isSelected = n.m.id === selectedId;
            const isHovered = n.m.id === hoveredId;
            const showNode = show("municipalities") || isSelected;
            const hasOverlay = show("unemployment") || show("elections") || (show("rail") && n.station) || show("population");
            if (!showNode && !hasOverlay) return null;
            const fill = show("unemployment")
              ? `color-mix(in oklab, var(--scale-high) ${Math.round(n.rateT * 100)}%, var(--scale-low))`
              : isSelected
                ? "var(--primary)"
                : "var(--foreground)";
            const showLabel = isSelected || isHovered || (show("municipalities") && (n.m.sizeClass >= 3 || view.k >= 1.6));
            const side = n.m.labelSide;
            const offset = show("population") && !isSelected ? Math.min(n.popRadius, 14) + 4 : 12;
            const lx = side === "left" ? -offset : side === "right" ? offset : 0;
            const ly = side === "top" ? -offset : side === "bottom" ? offset + 9 : 4;
            return (
              <g
                key={n.m.id}
                transform={`translate(${n.x} ${n.y}) scale(${inv})`}
                role="button"
                tabIndex={0}
                aria-label={`Select ${n.m.name}`}
                aria-pressed={isSelected}
                className="cursor-pointer outline-hidden [&:focus-visible>circle.hit]:stroke-ring"
                onClick={() => select(n.m.id)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    onSelect(n.m.id);
                  }
                }}
                onPointerEnter={() => setHoveredId(n.m.id)}
                onPointerLeave={() => setHoveredId((h) => (h === n.m.id ? undefined : h))}
              >
                <circle className="hit" r={15} fill="transparent" strokeWidth={1.5} />
                {isSelected && <circle r={11} fill="none" stroke="var(--primary)" strokeWidth={1.5} className="map-pulse" />}
                {show("elections") && n.leading && (
                  <circle r={9} fill="none" stroke={LIST_COLORS[n.leading] ?? "var(--foreground)"} strokeWidth={2.5} />
                )}
                {show("rail") && n.station && (
                  <rect
                    x={-6.5}
                    y={-6.5}
                    width={13}
                    height={13}
                    transform="rotate(45)"
                    fill="var(--background)"
                    stroke="var(--foreground)"
                    strokeOpacity={0.7}
                    strokeWidth={1}
                  />
                )}
                {(showNode || show("unemployment")) && (
                  <circle
                    r={isSelected ? 5.5 : isHovered ? 5 : 4}
                    fill={fill}
                    stroke="var(--background)"
                    strokeWidth={1.5}
                    className="transition-[r] duration-150"
                  />
                )}
                {showLabel && (
                  <text
                    x={lx}
                    y={ly}
                    textAnchor={side === "left" ? "end" : side === "right" ? "start" : "middle"}
                    className={isSelected ? "fill-primary text-[12px] font-medium" : "fill-foreground text-[11px]"}
                    stroke="var(--map-land)"
                    strokeWidth={3}
                    paintOrder="stroke"
                    pointerEvents="none"
                  >
                    {n.m.name}
                  </text>
                )}
              </g>
            );
          })}
        </g>
      </svg>

      {/* Map furniture */}
      <div className="pointer-events-none absolute left-3 right-14 top-3 flex flex-wrap items-center gap-2">
        <span className="rounded-sm border border-border bg-background/80 px-1.5 py-0.5 font-mono text-[0.625rem] uppercase tracking-wider text-muted-foreground backdrop-blur-sm">
          Schematic map · not to survey accuracy
        </span>
        <DemoBadge />
      </div>

      <div className="absolute right-3 top-3 flex flex-col overflow-hidden rounded-md border border-border bg-card/90 backdrop-blur-sm">
        {[
          { label: "Zoom in", icon: Plus, run: () => zoomAt(MAP_WIDTH / 2, MAP_HEIGHT / 2, 1.5) },
          { label: "Zoom out", icon: Minus, run: () => zoomAt(MAP_WIDTH / 2, MAP_HEIGHT / 2, 1 / 1.5) },
          { label: "Reset view", icon: Maximize, run: () => setView(HOME) },
        ].map(({ label, icon: Icon, run }) => (
          <button
            key={label}
            type="button"
            aria-label={label}
            title={label}
            onClick={run}
            className="flex size-8 items-center justify-center text-muted-foreground transition-colors hover:bg-accent hover:text-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring [&+&]:border-t [&+&]:border-border"
          >
            <Icon className="size-4" aria-hidden />
          </button>
        ))}
      </div>

      <div className="pointer-events-none absolute bottom-3 left-3 right-3 flex flex-wrap items-end justify-between gap-2">
        <div className="flex max-w-full flex-wrap gap-x-4 gap-y-1.5 rounded-md border border-border bg-card/90 px-3 py-2 text-[0.6875rem] text-muted-foreground backdrop-blur-sm">
          {layers.size === 0 && <span>No layers active. Turn one on in the layer panel.</span>}
          {show("population") && (
            <span className="flex items-center gap-1.5">
              <svg width="16" height="16" aria-hidden>
                <circle cx="8" cy="8" r="7" fill="var(--primary)" fillOpacity="0.12" stroke="var(--primary)" strokeOpacity="0.4" />
              </svg>
              Halo size = population
            </span>
          )}
          {show("unemployment") && (
            <span className="flex items-center gap-1.5">
              <span className="h-1.5 w-12 rounded-full bg-linear-to-r from-scale-low to-scale-high" aria-hidden />
              Unemployment, low to high
            </span>
          )}
          {show("rail") && (
            <span className="flex items-center gap-1.5">
              <svg width="14" height="14" aria-hidden>
                <rect x="3" y="3" width="8" height="8" transform="rotate(45 7 7)" fill="none" stroke="var(--foreground)" strokeOpacity="0.7" />
              </svg>
              Station · dashed = schematic link
            </span>
          )}
          {show("elections") && (
            <span className="flex flex-wrap items-center gap-x-2.5 gap-y-1">
              Leading list
              {lists.map((l) => (
                <span key={l.id} className="flex items-center gap-1">
                  <span className="size-2.5 rounded-full border-2" style={{ borderColor: LIST_COLORS[l.id] }} aria-hidden />
                  {l.id}
                </span>
              ))}
            </span>
          )}
        </div>
        <span className="rounded-sm bg-background/70 px-1.5 py-0.5 font-mono text-[0.625rem] text-subtle">
          {`zoom ${view.k.toFixed(1)}×`}
        </span>
      </div>
    </div>
  );
}
