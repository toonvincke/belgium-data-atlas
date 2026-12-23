import { Link } from "@tanstack/react-router";
import { ChevronDown, ChevronRight, List, Search } from "lucide-react";
import { useEffect, useState } from "react";

import { Chip } from "@/components/common/Chip";
import { SectionLabel } from "@/components/common/Panel";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { filterMunicipalities, getLayerGroups, getMunicipalities, getProvinces, getRegions, getStandaloneLayers, type LayerId, type MapLayer, type Region } from "@/data";
import { cn } from "@/lib/utils";

function LayerRow({ layer, on, onToggle, nested = false }: { layer: MapLayer; on: boolean; onToggle: (id: LayerId) => void; nested?: boolean }) {
  return (
    <div className={cn("flex h-10 items-center pl-1", nested ? "gap-2" : "gap-2.5")}>
      <Switch id={`layer-${layer.id}`} checked={on} onCheckedChange={() => onToggle(layer.id)} className="shrink-0" />
      <label
        htmlFor={`layer-${layer.id}`}
        className={cn("min-w-0 flex-1 cursor-pointer truncate font-semibold", nested ? "text-[0.8125rem] tracking-tight" : "text-sm", on ? "text-foreground" : "text-muted-foreground")}
      >
        {layer.label}
      </label>
      <Link
        to="/layers/$layerId"
        params={{ layerId: layer.id }}
        aria-label={`Volledige lijst openen voor ${layer.label}`}
        title="Volledige lijst openen"
        className={cn("flex h-9 shrink-0 items-center justify-center text-subtle transition-colors hover:bg-accent hover:text-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring", nested ? "w-7" : "w-9")}
      >
        <ChevronRight className="size-4" aria-hidden />
      </Link>
    </div>
  );
}

export function LayerPanel({
  layers,
  onToggleLayer,
  selectedId,
  onSelect,
  region,
  province,
  onFilter,
  preferredTheme,
}: {
  layers: ReadonlySet<LayerId>;
  onToggleLayer: (id: LayerId) => void;
  selectedId: string | undefined;
  onSelect: (id: string) => void;
  region: Region | undefined;
  province: string | undefined;
  onFilter: (next: { region: Region | undefined; province: string | undefined }) => void;
  preferredTheme?: string;
}) {
  const [query, setQuery] = useState("");
  // A theme starts open when one of its layers is already on.
  const [openGroups, setOpenGroups] = useState<ReadonlySet<string>>(
    () => new Set(getLayerGroups().filter((g) => g.layers.some((l) => layers.has(l.id))).map((g) => g.id)),
  );
  useEffect(() => {
    if (preferredTheme) setOpenGroups((prev) => new Set([...prev, preferredTheme]));
  }, [preferredTheme]);
  const groups = preferredTheme ? [...getLayerGroups()].sort((a, b) => Number(b.id === preferredTheme) - Number(a.id === preferredTheme)) : getLayerGroups();
  const toggleGroup = (id: string) =>
    setOpenGroups((prev) => {
      const next = new Set(prev);
      if (!next.delete(id)) next.add(id);
      return next;
    });
  const results = filterMunicipalities({ region, province, query });

  return (
    <div className="flex flex-col gap-6 p-4 lg:h-full">
      <section aria-labelledby="layers-heading">
        <SectionLabel className="mb-2">
          <span id="layers-heading">Kaartlagen</span>
        </SectionLabel>
        <ul className="divide-y divide-border border-y border-border">
          {getStandaloneLayers().map((layer) => (
            <li key={layer.id}>
              <LayerRow layer={layer} on={layers.has(layer.id)} onToggle={onToggleLayer} />
            </li>
          ))}
          {groups.map((group) => {
            const activeCount = group.layers.filter((l) => layers.has(l.id)).length;
            const open = openGroups.has(group.id);
            return (
              <li key={group.id}>
                <button
                  type="button"
                  aria-expanded={open}
                  aria-controls={`group-${group.id}`}
                  onClick={() => toggleGroup(group.id)}
                  className="grid h-10 w-full grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-2 pl-1 pr-2.5 text-left text-sm font-bold text-foreground transition-colors hover:bg-accent/60 focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring"
                >
                  <ChevronDown className={cn("size-4 text-subtle transition-transform", !open && "-rotate-90")} aria-hidden />
                  <span className="truncate">{group.label}</span>
                  {activeCount > 0 && (
                    <span className="rounded-full bg-primary px-1.5 py-0.5 text-[0.625rem] font-bold leading-none text-primary-foreground tabular-nums">
                      <span className="sr-only">Actieve lagen: </span>
                      {activeCount}
                    </span>
                  )}
                </button>
                {open && (
                  <ul id={`group-${group.id}`} className="border-t border-border bg-background/60 pl-1.5">
                    {group.layers.length === 0 && <li className="px-3 py-2 text-xs text-subtle">Er zijn nog geen gemeentelijke kaartlagen voor dit thema.</li>}
                    {group.layers.map((layer) => (
                      <li key={layer.id}>
                        <LayerRow layer={layer} on={layers.has(layer.id)} onToggle={onToggleLayer} nested />
                      </li>
                    ))}
                  </ul>
                )}
              </li>
            );
          })}
        </ul>
      </section>

      <section aria-labelledby="find-heading" className="flex min-h-0 flex-col lg:flex-1">
        <SectionLabel className="mb-2">
          <span id="find-heading">Steden en gemeenten</span>
        </SectionLabel>
        <div className="relative">
          <Search className="pointer-events-none absolute left-2.5 top-1/2 size-3.5 -translate-y-1/2 text-subtle" aria-hidden />
          <Input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Zoek op naam of provincie"
            aria-label="Steden en gemeenten zoeken"
            className="h-9 bg-card pl-8 text-sm"
          />
        </div>
        <div className="mt-2 flex flex-wrap gap-1.5" role="group" aria-label="Gewest">
          <Chip active={!region} onClick={() => onFilter({ region: undefined, province: undefined })}>
            Alles
          </Chip>
          {getRegions().map((r) => (
            <Chip key={r} active={region === r} onClick={() => onFilter({ region: region === r ? undefined : r, province: undefined })}>
              {r}
            </Chip>
          ))}
        </div>
        <Select value={province ?? "all"} onValueChange={(v) => onFilter({ region, province: v === "all" ? undefined : v })}>
          <SelectTrigger aria-label="Provincie" className="mt-2 h-9 bg-card text-sm">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Alle provincies</SelectItem>
            {getProvinces(region).map((p) => (
              <SelectItem key={p} value={p}>
                {p}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <ul
          className="mt-3 max-h-64 min-h-0 overflow-y-auto border-y border-border lg:max-h-none lg:flex-1"
          aria-label="Steden en gemeenten"
        >
          {results.length === 0 && <li className="px-3 py-3 text-xs text-subtle">Geen gemeente gevonden.</li>}
          {results.map((m) => {
            const active = m.id === selectedId;
            return (
              <li key={m.id}>
                <button
                  type="button"
                  aria-pressed={active}
                  onClick={() => onSelect(m.id)}
                  className={cn(
                    "grid w-full grid-cols-[minmax(0,1fr)_auto] items-baseline gap-2 border-l-2 px-2 py-2 text-left text-sm transition-colors focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring",
                    active ? "border-primary bg-primary/12 font-semibold text-primary" : "border-transparent text-foreground hover:bg-accent/60",
                  )}
                >
                  <span className="truncate">{m.name}</span>
                  <span className="text-[0.6875rem] text-subtle">{m.province}</span>
                </button>
              </li>
            );
          })}
        </ul>
        <div className="mt-2 grid grid-cols-[minmax(0,1fr)_auto] items-center gap-2">
          <p className="truncate text-xs text-subtle" aria-live="polite">{`${results.length} van ${getMunicipalities().length}`}</p>
          <Link
            to="/layers/$layerId"
            params={{ layerId: "municipalities" }}
            search={{ region, prov: province }}
            className="inline-flex items-center gap-1.5 rounded-md px-1.5 py-1 text-xs font-semibold text-primary transition-colors hover:bg-primary/10 focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
          >
            <List className="size-3.5" aria-hidden />
            Volledige lijst
          </Link>
        </div>
      </section>
    </div>
  );
}
