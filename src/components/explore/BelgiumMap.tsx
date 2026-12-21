import { Maximize, Minus, Plus } from "lucide-react";

import { TransitAttribution } from "@/components/common/TransitAttribution";
import { memo, useCallback, useEffect, useMemo, useRef, useState, type MouseEvent, type PointerEvent as ReactPointerEvent } from "react";

import {
  BOUNDARY_NOTE,
  MAP_HEIGHT,
  MAP_WIDTH,
  clamp,
  formatValue,
  getElectionLists,
  getElectionListsByType,
  getElectionListColor,
  getLeadingListCounts,
  getLeadingListCountsByType,
  getElectionResult,
  getElectionResultByType,
  getFillLayer,
  getIndicator,
  getLayerScale,
  getMunicipalities,
  getMunicipality,
  getRailStationCount,
  getTransitStopCount,
  loadInfrabelNetwork,
  loadTransitStops,
  getValue,
  type InfrabelNetwork,
  type TransitStop,
  loadMunicipalityShapes,
  project,
  type LayerId,
  type MunicipalityShape,
} from "@/data";

const MIN_ZOOM = 1;
const MAX_ZOOM = 10;
const LAND = "var(--map-land)";
const TRANSIT_COLOURS: Record<TransitStop["operator"], string> = {
  delijn: "#2878c8",
  stibmivb: "#009b70",
  tec: "#e45151",
};

interface View {
  k: number;
  x: number;
  y: number;
}

const HOME: View = { k: 1, x: 0, y: 0 };

function pathForCoordinates(coordinates: [number, number][]): string {
  return coordinates
    .map(([lon, lat], index) => {
      const point = project(lon, lat);
      return `${index === 0 ? "M" : "L"}${point.x.toFixed(2)} ${point.y.toFixed(2)}`;
    })
    .join("");
}

function clampView(v: View): View {
  const k = clamp(v.k, MIN_ZOOM, MAX_ZOOM);
  return {
    k,
    x: clamp(v.x, MAP_WIDTH * 0.7 - MAP_WIDTH * k, MAP_WIDTH * 0.3),
    y: clamp(v.y, MAP_HEIGHT * 0.7 - MAP_HEIGHT * k, MAP_HEIGHT * 0.3),
  };
}

const NEIGHBOURS = [
  { label: "Noordzee", lon: 2.75, lat: 51.42 },
  { label: "Nederland", lon: 5.35, lat: 51.56 },
  { label: "Duitsland", lon: 6.38, lat: 50.95 },
  { label: "Luxemburg", lon: 6.2, lat: 49.78 },
  { label: "Frankrijk", lon: 3.6, lat: 50.05 },
];

/** Fill colour per municipality for the active colour layer. */
function buildFills(layer: LayerId | undefined): Map<string, string> {
  const fills = new Map<string, string>();
  const all = getMunicipalities();
  if (layer === "population") {
    const sorted = all.map((m) => getValue(m.id, "population") ?? 0).sort((a, b) => a - b);
    for (const m of all) {
      const v = getValue(m.id, "population") ?? 0;
      const t = sorted.findIndex((x) => x >= v) / (sorted.length - 1 || 1);
      fills.set(m.id, `color-mix(in oklab, var(--scale-pop) ${Math.round(6 + t * 90)}%, ${LAND})`);
    }
  } else if (layer === "density") {
    const values = all.map((m) => getValue(m.id, "density") ?? 0);
    const sorted = [...values].sort((a, b) => a - b);
    all.forEach((m, i) => {
      const t = sorted.findIndex((x) => x >= (values[i] ?? 0)) / (sorted.length - 1 || 1);
      fills.set(m.id, `color-mix(in oklab, var(--scale-pop) ${Math.round(6 + t * 90)}%, ${LAND})`);
    });
  } else if (layer === "medianAge") {
    const values = all.map((m) => getValue(m.id, "medianAge") ?? 0);
    const sorted = [...values].sort((a, b) => a - b);
    all.forEach((m, i) => {
      const t = sorted.findIndex((x) => x >= (values[i] ?? 0)) / (sorted.length - 1 || 1);
      fills.set(m.id, `color-mix(in oklab, var(--scale-pop) ${Math.round(6 + t * 90)}%, ${LAND})`);
    });
  } else if (layer === "income") {
    const values = all.map((m) => getValue(m.id, "income") ?? 0);
    const sorted = [...values].sort((a, b) => a - b);
    all.forEach((m, i) => {
      const t = sorted.findIndex((x) => x >= (values[i] ?? 0)) / (sorted.length - 1 || 1);
      fills.set(m.id, `color-mix(in oklab, var(--scale-income) ${Math.round(6 + t * 90)}%, ${LAND})`);
    });
  } else if (layer === "employmentRate") {
    const values = all.map((m) => getValue(m.id, "employmentRate") ?? 0);
    const sorted = [...values].sort((a, b) => a - b);
    all.forEach((m, i) => {
      const t = sorted.findIndex((x) => x >= (values[i] ?? 0)) / (sorted.length - 1 || 1);
      fills.set(m.id, `color-mix(in oklab, var(--scale-employment) ${Math.round(6 + t * 90)}%, ${LAND})`);
    });
  } else if (layer === "censusUnemploymentRate") {
    const values = all.map((m) => getValue(m.id, "censusUnemploymentRate") ?? 0);
    const sorted = [...values].sort((a, b) => a - b);
    all.forEach((m, i) => {
      const t = sorted.findIndex((x) => x >= (values[i] ?? 0)) / (sorted.length - 1 || 1);
      fills.set(m.id, `color-mix(in oklab, var(--scale-rate) ${Math.round(6 + t * 90)}%, ${LAND})`);
    });
  } else if (layer === "unemployment") {
    const rates = all.map((m) => getValue(m.id, "unemployment") ?? 0);
    const min = Math.min(...rates);
    const span = Math.max(...rates) - min || 1;
    all.forEach((m, i) => {
      const t = ((rates[i] ?? 0) - min) / span;
      fills.set(m.id, `color-mix(in oklab, var(--scale-rate) ${Math.round(6 + t * 90)}%, ${LAND})`);
    });
  } else if (layer === "elections" || layer === "electionsEuropean" || layer === "electionsRegional") {
    for (const m of all) {
      const result = layer === "elections"
        ? getElectionResult(m.id)
        : getElectionResultByType(m.id, layer === "electionsEuropean" ? "european" : "regional");
      const leading = result?.leadingListId;
      fills.set(m.id, `color-mix(in oklab, ${getElectionListColor(leading ?? "unknown")} 82%, ${LAND})`);
    }
  }
  return fills;
}

/** All municipality outlines. Memoised so hovering and zooming never redraw 565 paths. */
const Shapes = memo(function Shapes({
  shapes,
  fills,
  borders,
  visibleIds,
}: {
  shapes: MunicipalityShape[];
  fills: Map<string, string>;
  borders: boolean;
  visibleIds: ReadonlySet<string> | undefined;
}) {
  return (
    <g strokeLinejoin="round" fillRule="evenodd">
      {shapes.map((s) => {
        const fill = fills.get(s.id) ?? LAND;
        return (
          <path
            key={s.id}
            d={s.d}
            data-id={s.id}
            fill={fill}
            stroke={borders ? "var(--map-line)" : fill}
            strokeWidth={borders ? 0.8 : 0.5}
            opacity={visibleIds && !visibleIds.has(s.id) ? 0.22 : 1}
            vectorEffect="non-scaling-stroke"
          />
        );
      })}
    </g>
  );
});

function idAt(target: EventTarget): string | undefined {
  return target instanceof Element ? (target.closest("[data-id]")?.getAttribute("data-id") ?? undefined) : undefined;
}

export function BelgiumMap({
  layers,
  selectedId,
  onSelect,
  visibleIds,
}: {
  layers: ReadonlySet<LayerId>;
  selectedId: string | undefined;
  onSelect: (id: string) => void;
  /** When set, municipalities outside this set are dimmed (region or province filter). */
  visibleIds?: ReadonlySet<string> | undefined;
}) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const tipRef = useRef<HTMLDivElement>(null);
  const [view, setView] = useState<View>(HOME);
  const [pxPerUnit, setPxPerUnit] = useState(0.62);
  const [hoveredId, setHoveredId] = useState<string | undefined>();
  const [shapes, setShapes] = useState<MunicipalityShape[]>([]);
  const [loadFailed, setLoadFailed] = useState(false);
  const [infrabel, setInfrabel] = useState<InfrabelNetwork | null>(null);
  const [railLoadFailed, setRailLoadFailed] = useState(false);
  const [transitStops, setTransitStops] = useState<TransitStop[]>([]);
  const [transitLoadFailed, setTransitLoadFailed] = useState(false);
  const pointers = useRef(new Map<number, { x: number; y: number }>());
  const moved = useRef(false);

  useEffect(() => {
    let alive = true;
    loadMunicipalityShapes().then(
      (s) => alive && setShapes(s),
      () => alive && setLoadFailed(true),
    );
    return () => {
      alive = false;
    };
  }, []);

  const show = (id: LayerId) => layers.has(id);

  useEffect(() => {
    if (!layers.has("rail") || infrabel) return;
    let alive = true;
    loadInfrabelNetwork().then(
      (network) => alive && setInfrabel(network),
      () => alive && setRailLoadFailed(true),
    );
    return () => {
      alive = false;
    };
  }, [layers, infrabel]);

  useEffect(() => {
    if (!layers.has("transitStops") || transitStops.length > 0) return;
    let alive = true;
    loadTransitStops().then(
      (data) => alive && setTransitStops(data.stops),
      () => alive && setTransitLoadFailed(true),
    );
    return () => {
      alive = false;
    };
  }, [layers, transitStops.length]);

  const projectedRailLines = useMemo(
    () => (infrabel?.lines ?? []).map((line) => ({
      id: line.id,
      d: line.paths.map(pathForCoordinates).join(""),
    })),
    [infrabel],
  );
  const projectedStations = useMemo(
    () => (infrabel?.stations ?? []).map((station) => ({
      ...station,
      ...project(station.lon, station.lat),
    })),
    [infrabel],
  );
  const stationMunicipalityIds = useMemo(
    () => new Set(projectedStations.map((station) => station.municipalityId).filter((id): id is string => Boolean(id))),
    [projectedStations],
  );
  const projectedTransitStops = useMemo(
    () => transitStops.map((stop) => ({ ...stop, ...project(stop.lon, stop.lat) })),
    [transitStops],
  );
  const visibleTransitStops = useMemo(
    () => projectedTransitStops.filter((stop) => {
      const x = stop.x * view.k + view.x;
      const y = stop.y * view.k + view.y;
      return x >= -12 && x <= MAP_WIDTH + 12 && y >= -12 && y <= MAP_HEIGHT + 12;
    }),
    [projectedTransitStops, view],
  );

  const displayedTransitStops = useMemo(() => {
    const cellSize = view.k >= 5 ? 0 : view.k >= 3.5 ? 2.5 : 5;
    if (cellSize === 0) return visibleTransitStops;
    const clusters = new Map<string, {
      id: string;
      name: string;
      operator: TransitStop["operator"];
      operatorLabel: string;
      municipalityId: string | null;
      sumX: number;
      sumY: number;
      memberCount: number;
      stopCount: number;
    }>();
    for (const stop of visibleTransitStops) {
      const key = `${stop.operator}:${Math.floor(stop.x / cellSize)}:${Math.floor(stop.y / cellSize)}`;
      const cluster = clusters.get(key);
      if (cluster) {
        cluster.sumX += stop.x;
        cluster.sumY += stop.y;
        cluster.memberCount += 1;
        cluster.stopCount += stop.stopCount;
        if (cluster.municipalityId !== stop.municipalityId) cluster.municipalityId = null;
      } else {
        clusters.set(key, {
          id: key,
          name: stop.name,
          operator: stop.operator,
          operatorLabel: stop.operatorLabel,
          municipalityId: stop.municipalityId,
          sumX: stop.x,
          sumY: stop.y,
          memberCount: 1,
          stopCount: stop.stopCount,
        });
      }
    }
    return [...clusters.values()].map((cluster) => ({
      ...cluster,
      x: cluster.sumX / cluster.memberCount,
      y: cluster.sumY / cluster.memberCount,
    }));
  }, [visibleTransitStops, view.k]);

  const fillLayer = getFillLayer([...layers]);
  const fills = useMemo(() => buildFills(fillLayer), [fillLayer]);
  const scale = useMemo(() => (fillLayer ? getLayerScale(fillLayer) : undefined), [fillLayer]);
  // One outline of the whole country, used for the shadow, the raised edge and the light on top.
  const landPath = useMemo(() => shapes.map((s) => s.d).join(""), [shapes]);
  const shapeById = useMemo(() => new Map(shapes.map((s) => [s.id, s])), [shapes]);
  const nodes = useMemo(() => getMunicipalities().map((m) => ({ m, ...project(m.lon, m.lat) })), []);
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

  // Track how many screen pixels one viewBox unit covers, so labels and markers keep a fixed size.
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
    if (!prev) {
      // Plain mouse hover: show the info card next to the cursor.
      if (e.pointerType !== "mouse") return;
      const id = idAt(e.target);
      setHoveredId(id);
      const wrap = wrapRef.current?.getBoundingClientRect();
      const tip = tipRef.current;
      if (id && wrap && tip) {
        const x = e.clientX - wrap.left;
        const y = e.clientY - wrap.top;
        const left = x + 16 + 232 > wrap.width ? x - 16 - 232 : x + 16;
        const top = clamp(y + 16, 8, Math.max(8, wrap.height - 150));
        tip.style.transform = `translate(${Math.max(8, left)}px, ${top}px)`;
      }
      return;
    }
    const all = [...pointers.current.entries()];
    if (all.length === 1) {
      const dx = e.clientX - prev.x;
      const dy = e.clientY - prev.y;
      if (!moved.current && Math.hypot(dx, dy) < 4) return;
      if (!moved.current) {
        moved.current = true;
        setHoveredId(undefined);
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

  const onClick = (e: MouseEvent<SVGSVGElement>) => {
    if (moved.current) return;
    const id = idAt(e.target);
    if (id) onSelect(id);
  };

  const inv = 1 / (view.k * pxPerUnit);
  const selected = nodeById.get(selectedId ?? "");
  const selectedShape = shapeById.get(selectedId ?? "");
  const hoveredShape = shapeById.get(hoveredId ?? "");
  const hovered = getMunicipality(hoveredId);
  const lists = getElectionLists(2024);
  const europeanLists = getElectionListsByType("european");
  const regionalLists = getElectionListsByType("regional");
  const activeElectionLists = fillLayer === "electionsEuropean" ? europeanLists : fillLayer === "electionsRegional" ? regionalLists : lists;
  const leadingLists = fillLayer === "electionsEuropean"
    ? getLeadingListCountsByType("european")
    : fillLayer === "electionsRegional"
      ? getLeadingListCountsByType("regional")
      : getLeadingListCounts(2024);
  const minLabelSize = view.k >= 5 ? 1 : view.k >= 3 ? 2 : view.k >= 1.7 ? 3 : 4;
  const population = getIndicator("population");
  const density = getIndicator("density");
  const medianAge = getIndicator("medianAge");
  const unemployment = getIndicator("unemployment");
  const income = getIndicator("income");
  const employmentRate = getIndicator("employmentRate");
  const censusUnemploymentRate = getIndicator("censusUnemploymentRate");
  const hoveredElection = fillLayer === "electionsEuropean"
    ? getElectionResultByType(hoveredId ?? "", "european")
    : fillLayer === "electionsRegional"
      ? getElectionResultByType(hoveredId ?? "", "regional")
      : getElectionResult(hoveredId ?? "", 2024);
  const hoveredLeading = hoveredElection?.leadingListId;

  return (
    <div ref={wrapRef} className="relative h-full w-full overflow-hidden rounded-md border border-border shadow-depth [background:var(--map-backdrop)]">
      <svg
        ref={svgRef}
        viewBox={`0 0 ${MAP_WIDTH} ${MAP_HEIGHT}`}
        className="h-full w-full cursor-grab touch-none select-none active:cursor-grabbing"
        role="group"
        aria-label="Kaart van België met alle steden en gemeenten. Gebruik de lijst om er één te kiezen met het toetsenbord."
        data-ready={shapes.length > 0}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerEnd}
        onPointerCancel={onPointerEnd}
        onPointerLeave={() => setHoveredId(undefined)}
        onClick={onClick}
      >
        <defs>
          <pattern id="atlas-grid" width="72" height="72" patternUnits="userSpaceOnUse">
            <path d="M72 0H0V72" fill="none" stroke="var(--foreground)" strokeOpacity={0.045} strokeWidth={1} />
          </pattern>
          <linearGradient id="land-light" gradientUnits="userSpaceOnUse" x1={0} y1={0} x2={MAP_WIDTH * 0.55} y2={MAP_HEIGHT}>
            <stop offset="0" stopColor="var(--map-highlight)" stopOpacity={0.35} />
            <stop offset="0.45" stopColor="var(--map-highlight)" stopOpacity={0} />
            <stop offset="1" stopColor="var(--map-shadow)" stopOpacity={0.12} />
          </linearGradient>
        </defs>
        <rect width={MAP_WIDTH} height={MAP_HEIGHT} fill="url(#atlas-grid)" pointerEvents="none" aria-hidden />
        <g transform={`translate(${view.x} ${view.y}) scale(${view.k})`}>
          {NEIGHBOURS.map((n) => {
            const p = project(n.lon, n.lat);
            return (
              <g key={n.label} transform={`translate(${p.x} ${p.y}) scale(${inv})`} pointerEvents="none">
                <text textAnchor="middle" className="fill-subtle text-[10px] font-semibold uppercase tracking-[0.18em]" opacity={0.5}>
                  {n.label}
                </text>
              </g>
            );
          })}

          {/* Depth: a soft shadow and a raised edge under the country, light falling from the top left */}
          {landPath && (
            <g pointerEvents="none" aria-hidden>
              {[4, 3, 2, 1].map((i) => (
                <path
                  key={i}
                  d={landPath}
                  transform={`translate(0 ${(8 + 4 * i) * inv})`}
                  fill="var(--map-shadow)"
                  stroke="var(--map-shadow)"
                  strokeWidth={6 * i}
                  strokeLinejoin="round"
                  vectorEffect="non-scaling-stroke"
                  opacity={0.17}
                />
              ))}
              <path
                d={landPath}
                transform={`translate(0 ${6 * inv})`}
                fill="var(--map-edge)"
                stroke="var(--map-edge)"
                strokeWidth={1}
                strokeLinejoin="round"
                vectorEffect="non-scaling-stroke"
              />
            </g>
          )}

          <g className="cursor-pointer">
            <Shapes shapes={shapes} fills={fills} borders={show("municipalities")} visibleIds={visibleIds} />
          </g>
          {landPath && <path d={landPath} fill="url(#land-light)" pointerEvents="none" aria-hidden />}

          {hoveredShape && hoveredId !== selectedId && (
            <g pointerEvents="none">
              <path d={hoveredShape.d} fill="var(--map-shadow)" fillOpacity={0.6} fillRule="evenodd" transform={`translate(0 ${3 * inv})`} />
              <g transform={`translate(0 ${-2.5 * inv})`}>
                <path d={hoveredShape.d} fill={fills.get(hoveredId ?? "") ?? LAND} fillRule="evenodd" />
                <path
                  d={hoveredShape.d}
                  fill="var(--foreground)"
                  fillOpacity={0.14}
                  fillRule="evenodd"
                  stroke="var(--foreground)"
                  strokeWidth={1.5}
                  strokeLinejoin="round"
                  vectorEffect="non-scaling-stroke"
                />
              </g>
            </g>
          )}
          {selectedShape && (
            <path
              d={selectedShape.d}
              fill="var(--primary)"
              fillOpacity={0.25}
              fillRule="evenodd"
              stroke="var(--primary)"
              strokeWidth={2.5}
              strokeLinejoin="round"
              vectorEffect="non-scaling-stroke"
              pointerEvents="none"
            />
          )}

          {/* Infrabel main tracks and operational stations/stops */}
          {show("rail") && infrabel && (
            <g pointerEvents="none">
              {projectedRailLines.map((line) => (
                <path
                  key={line.id}
                  d={line.d}
                  fill="none"
                  stroke="var(--foreground)"
                  strokeOpacity={0.52}
                  strokeWidth={1.1}
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  vectorEffect="non-scaling-stroke"
                />
              ))}
              {projectedStations
                .filter((station) => station.type === "station" || view.k >= 2.2)
                .map((station) => (
                  <circle
                    key={station.id}
                    cx={station.x}
                    cy={station.y}
                    r={(station.type === "station" ? 2.2 : 1.6) * inv}
                    fill={selectedId === station.municipalityId ? "var(--primary)" : "var(--background)"}
                    stroke={selectedId === station.municipalityId ? "var(--primary)" : "var(--foreground)"}
                    strokeWidth={1}
                    vectorEffect="non-scaling-stroke"
                  />
                ))}
              {selectedId && view.k >= 3.5 && projectedStations
                .filter((station) => station.municipalityId === selectedId && station.type === "station")
                .map((station) => (
                  <text
                    key={`${station.id}-label`}
                    x={station.x + 5 * inv}
                    y={station.y - 5 * inv}
                    className="fill-foreground text-[9px] font-semibold"
                    stroke="var(--background)"
                    strokeWidth={2.5}
                    paintOrder="stroke"
                  >
                    {station.name}
                  </text>
                ))}
            </g>
          )}
          {show("rail") && !infrabel && (
            <text x={MAP_WIDTH / 2} y={MAP_HEIGHT / 2} textAnchor="middle" className="fill-muted-foreground text-sm" pointerEvents="none">
              {railLoadFailed ? "Infrabel-gegevens konden niet geladen worden." : "Infrabel-spoorwegnet laden…"}
            </text>
          )}

          {show("transitStops") && view.k >= 2.2 && (
            <g pointerEvents="none">
              {displayedTransitStops.map((stop) => (
                <circle
                  key={stop.id}
                  cx={stop.x}
                  cy={stop.y}
                  r={(1.35 + (view.k >= 5 ? 0 : Math.min(2, Math.sqrt(stop.stopCount) * 0.18))) * inv}
                  fill={selectedId === stop.municipalityId ? "var(--primary)" : TRANSIT_COLOURS[stop.operator]}
                  stroke="var(--background)"
                  strokeWidth={0.45}
                  vectorEffect="non-scaling-stroke"
                  opacity={selectedId && stop.municipalityId !== selectedId ? 0.55 : 0.9}
                >
                  <title>{`${stop.stopCount} ${stop.operatorLabel} halte(n)`}</title>
                </circle>
              ))}
            </g>
          )}
          {show("transitStops") && transitStops.length === 0 && view.k >= 2.2 && (
            <text x={MAP_WIDTH / 2} y={MAP_HEIGHT / 2} textAnchor="middle" className="fill-muted-foreground text-sm" pointerEvents="none">
              {transitLoadFailed ? "OV-haltes konden niet geladen worden." : "OV-haltes laden…"}
            </text>
          )}

          {/* Names: more appear as you zoom in */}
          <g pointerEvents="none">
            {nodes.map((n) => {
              const isSelected = n.m.id === selectedId;
              if (!isSelected && !(show("municipalities") && n.m.sizeClass >= minLabelSize)) return null;
              return (
                <g key={n.m.id} transform={`translate(${n.x} ${n.y}) scale(${inv})`}>
                  <text
                    y={show("rail") && stationMunicipalityIds.has(n.m.id) ? -11 : 4}
                    textAnchor="middle"
                    className={isSelected ? "fill-foreground text-[13px] font-bold" : "fill-foreground text-[11px] font-semibold"}
                    stroke="var(--background)"
                    strokeOpacity={0.85}
                    strokeWidth={3}
                    paintOrder="stroke"
                  >
                    {n.m.name}
                  </text>
                </g>
              );
            })}
          </g>
          {selected && !selectedShape && <circle cx={selected.x} cy={selected.y} r={4 * inv} fill="var(--primary)" />}
        </g>
      </svg>

      {shapes.length === 0 && (
        <p className="pointer-events-none absolute inset-0 flex items-center justify-center text-sm text-muted-foreground" role="status">
          {loadFailed ? "De gemeentegrenzen konden niet geladen worden. Herlaad de pagina om opnieuw te proberen." : "Gemeentegrenzen laden…"}
        </p>
      )}

      {/* Hover card */}
      <div
        ref={tipRef}
        data-testid="map-hover-card"
        className={`pointer-events-none absolute left-0 top-0 w-58 rounded-md border border-border bg-popover p-3 shadow-depth transition-opacity duration-100 ${hovered ? "opacity-100" : "opacity-0"}`}
        aria-hidden
      >
        {hovered && (
          <>
            <p className="truncate text-sm font-bold">{hovered.name}</p>
            <p className="truncate text-xs text-muted-foreground">{`${hovered.province} · ${hovered.region}`}</p>
            <dl className="mt-2 grid grid-cols-[minmax(0,1fr)_auto] gap-x-3 gap-y-0.5 text-xs">
              <dt className="text-muted-foreground">Bevolking (2026)</dt>
              <dd className="text-right font-semibold tabular-nums">{population ? formatValue(population, getValue(hovered.id, "population")) : "–"}</dd>
              {fillLayer === "density" && density && <><dt className="text-muted-foreground">Bevolkingsdichtheid</dt><dd className="text-right font-semibold tabular-nums">{formatValue(density, getValue(hovered.id, "density"))} inw./km²</dd></>}
              {fillLayer === "medianAge" && medianAge && <><dt className="text-muted-foreground">Mediane leeftijd</dt><dd className="text-right font-semibold tabular-nums">{formatValue(medianAge, getValue(hovered.id, "medianAge"))} jaar</dd></>}
              {show("unemployment") && (
                <>
                  <dt className="text-muted-foreground">RVA-werkzoekenden</dt>
                  <dd className="text-right font-semibold tabular-nums">
                    {unemployment ? formatValue(unemployment, getValue(hovered.id, "unemployment")) : "–"}
                  </dd>
                </>
              )}
              {show("rail") && (
                <>
                  <dt className="text-muted-foreground">Stations en stopplaatsen</dt>
                  <dd className="text-right font-semibold tabular-nums">{getRailStationCount(hovered.id)}</dd>
                </>
              )}
              {show("transitStops") && (
                <>
                  <dt className="text-muted-foreground">OV-haltes</dt>
                  <dd className="text-right font-semibold tabular-nums">{getTransitStopCount(hovered.id)}</dd>
                </>
              )}
              {show("income") && (
                <>
                  <dt className="text-muted-foreground">Welvaartsindex (2024)</dt>
                  <dd className="text-right font-semibold tabular-nums">{income ? formatValue(income, getValue(hovered.id, "income")) : "–"}</dd>
                </>
              )}
              {show("employmentRate") && (
                <>
                  <dt className="text-muted-foreground">Werkgelegenheidsgraad 20-64 (2021)</dt>
                  <dd className="text-right font-semibold tabular-nums">{employmentRate ? `${formatValue(employmentRate, getValue(hovered.id, "employmentRate"))}%` : "–"}</dd>
                </>
              )}
              {show("censusUnemploymentRate") && (
                <>
                  <dt className="text-muted-foreground">Werkloosheidsgraad 15-64 (2021)</dt>
                  <dd className="text-right font-semibold tabular-nums">{censusUnemploymentRate ? `${formatValue(censusUnemploymentRate, getValue(hovered.id, "censusUnemploymentRate"))}%` : "–"}</dd>
                </>
              )}
              {(show("elections") || show("electionsEuropean") || show("electionsRegional")) && hoveredLeading && (
                <>
                  <dt className="text-muted-foreground">Grootste lijst</dt>
                  <dd className="flex items-center justify-end gap-1.5 font-semibold">
                    <span className="size-2 rounded-full" style={{ background: getElectionListColor(hoveredLeading) }} />
                    {activeElectionLists.find((l) => l.id === hoveredLeading)?.label} · {formatValue({ decimals: 1 }, hoveredElection?.leadingListShare)}%
                  </dd>
                </>
              )}
            </dl>
            <p className="mt-2 text-[0.6875rem] font-semibold uppercase tracking-wider text-muted-foreground">Klik voor meer informatie</p>
          </>
        )}
      </div>

      {/* Map furniture */}
      <div className="pointer-events-none absolute left-3 right-14 top-3 flex flex-wrap items-center gap-2">
        <span className="rounded-sm border border-border bg-background/85 px-1.5 py-0.5 text-[0.6875rem] font-semibold uppercase tracking-wider text-muted-foreground backdrop-blur-sm">
          {BOUNDARY_NOTE}
        </span>
      </div>

      <div className="absolute right-3 top-3 flex flex-col overflow-hidden rounded-md border border-border bg-card/95 backdrop-blur-sm">
        {[
          { label: "Inzoomen", icon: Plus, run: () => zoomAt(MAP_WIDTH / 2, MAP_HEIGHT / 2, 1.6) },
          { label: "Uitzoomen", icon: Minus, run: () => zoomAt(MAP_WIDTH / 2, MAP_HEIGHT / 2, 1 / 1.6) },
          { label: "Beeld herstellen", icon: Maximize, run: () => setView(HOME) },
        ].map(({ label, icon: Icon, run }) => (
          <button
            key={label}
            type="button"
            aria-label={label}
            title={label}
            onClick={run}
            className="flex size-9 items-center justify-center text-muted-foreground transition-colors hover:bg-accent hover:text-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring [&+&]:border-t [&+&]:border-border"
          >
            <Icon className="size-4" aria-hidden />
          </button>
        ))}
      </div>

      <div className="pointer-events-none absolute bottom-3 left-3 right-3 flex flex-wrap items-end justify-between gap-2">
        <div className="flex max-w-full flex-wrap gap-x-4 gap-y-1.5 rounded-md border border-border bg-card/95 px-3 py-2 text-xs font-medium text-muted-foreground shadow-depth backdrop-blur-sm">
          {layers.size === 0 && <span>Geen lagen actief. Zet er een aan in de lagenlijst.</span>}
          {layers.size > 0 && !fillLayer && !show("rail") && !show("transitStops") && <span>Beweeg over een gemeente voor details, klik om ze te selecteren.</span>}
          {scale && (
            <span className="flex flex-col gap-1" data-testid="map-legend">
              <span className="font-bold text-foreground">{`Kleur = ${scale.label}`}</span>
              <span className="flex items-center gap-1.5 tabular-nums">
                {`laag · ${scale.min}`}
                <span
                  className="h-2 w-20 rounded-full"
                  style={{ background: `linear-gradient(to right, ${LAND}, var(${(fillLayer === "population" || fillLayer === "density" || fillLayer === "medianAge") ? "--scale-pop" : fillLayer === "income" ? "--scale-income" : fillLayer === "employmentRate" ? "--scale-employment" : "--scale-rate"}))` }}
                  aria-hidden
                />
                {`${scale.max} · hoog`}
              </span>
            </span>
          )}
          {(fillLayer === "elections" || fillLayer === "electionsEuropean" || fillLayer === "electionsRegional") && (
            <span className="flex flex-wrap items-center gap-x-2.5 gap-y-1" data-testid="map-legend">
              <span className="font-bold text-foreground">Kleur = grootste lijst</span>
              {leadingLists.map((l) => (
                <span key={l.id} className="flex items-center gap-1">
                  <span className="size-2.5 rounded-sm" style={{ background: l.color }} aria-hidden />
                  {l.label} ({l.count})
                </span>
              ))}
            </span>
          )}
          {show("transitStops") && (
            <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1">
              <span className="font-bold text-foreground">OV-haltes</span>
              <span className="flex items-center gap-1"><span className="size-2.5 rounded-full" style={{ background: TRANSIT_COLOURS.delijn }} aria-hidden />De Lijn</span>
              <span className="flex items-center gap-1"><span className="size-2.5 rounded-full" style={{ background: TRANSIT_COLOURS.stibmivb }} aria-hidden />MIVB/STIB</span>
              <span className="flex items-center gap-1"><span className="size-2.5 rounded-full" style={{ background: TRANSIT_COLOURS.tec }} aria-hidden />TEC</span>
              <span className="text-subtle">{view.k < 2.2 ? "Zoom in om haltes te zien" : transitLoadFailed ? "Gegevens niet geladen" : `${displayedTransitStops.length.toLocaleString("nl-BE")} markers · ${visibleTransitStops.length.toLocaleString("nl-BE")} locaties`}</span>
              <TransitAttribution compact className="basis-full" />
            </div>
          )}
          {show("rail") && (
            <span className="flex items-center gap-1.5">
              <svg width="22" height="14" aria-hidden>
                <path d="M1 7H21" fill="none" stroke="var(--foreground)" strokeWidth="1.5" />
                <circle cx="11" cy="7" r="2.5" fill="var(--background)" stroke="var(--foreground)" strokeWidth="1.2" />
              </svg>
              Infrabel-hoofdsporen · stations en stopplaatsen
            </span>
          )}
        </div>
        <span className="rounded-sm bg-background/80 px-1.5 py-0.5 text-[0.6875rem] font-medium tabular-nums text-subtle">
          {`zoom ${view.k.toFixed(1).replace(".", ",")}×`}
        </span>
      </div>
    </div>
  );
}
