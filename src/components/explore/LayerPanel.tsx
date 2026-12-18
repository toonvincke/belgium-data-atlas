import { Search } from "lucide-react";
import { useState } from "react";

import { Chip } from "@/components/common/Chip";
import { SourceTag } from "@/components/common/DemoBadge";
import { SectionLabel } from "@/components/common/Panel";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { getLayers, getMunicipalities, type LayerId, type Region } from "@/data";
import { cn } from "@/lib/utils";

const REGIONS: Region[] = ["Flanders", "Wallonia", "Brussels"];

export function LayerPanel({
  layers,
  onToggleLayer,
  selectedId,
  onSelect,
}: {
  layers: ReadonlySet<LayerId>;
  onToggleLayer: (id: LayerId) => void;
  selectedId: string | undefined;
  onSelect: (id: string) => void;
}) {
  const [query, setQuery] = useState("");
  const [region, setRegion] = useState<Region | undefined>();

  const q = query.trim().toLowerCase();
  const results = getMunicipalities()
    .filter((m) => (!region || m.region === region) && (!q || `${m.name} ${m.province}`.toLowerCase().includes(q)))
    .sort((a, b) => a.name.localeCompare(b.name));

  return (
    <div className="flex flex-col gap-5 p-3.5">
      <section aria-labelledby="layers-heading">
        <SectionLabel className="mb-2">
          <span id="layers-heading">Map layers</span>
        </SectionLabel>
        <ul className="divide-y divide-border overflow-hidden rounded-md border border-border bg-card">
          {getLayers().map((layer) => {
            const on = layers.has(layer.id);
            return (
              <li key={layer.id}>
                <label
                  htmlFor={`layer-${layer.id}`}
                  className="flex cursor-pointer items-start gap-3 px-3 py-2.5 transition-colors hover:bg-accent/40"
                >
                  <span className="min-w-0 flex-1">
                    <span className={cn("block text-[0.8125rem] font-medium", on ? "text-foreground" : "text-muted-foreground")}>
                      {layer.label}
                    </span>
                    <span className="mt-0.5 block text-xs text-subtle">{layer.description}</span>
                    <SourceTag source={layer.proposedSource} className="mt-1 block" />
                  </span>
                  <Switch
                    id={`layer-${layer.id}`}
                    checked={on}
                    onCheckedChange={() => onToggleLayer(layer.id)}
                    className="mt-0.5 shrink-0"
                  />
                </label>
              </li>
            );
          })}
        </ul>
      </section>

      <section aria-labelledby="find-heading">
        <SectionLabel className="mb-2">
          <span id="find-heading">Find a municipality</span>
        </SectionLabel>
        <div className="relative">
          <Search className="pointer-events-none absolute left-2.5 top-1/2 size-3.5 -translate-y-1/2 text-subtle" aria-hidden />
          <Input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search name or province"
            aria-label="Search municipalities"
            className="h-8 bg-card pl-8 text-[0.8125rem]"
          />
        </div>
        <div className="mt-2 flex flex-wrap gap-1.5">
          <Chip active={!region} onClick={() => setRegion(undefined)}>
            All
          </Chip>
          {REGIONS.map((r) => (
            <Chip key={r} active={region === r} onClick={() => setRegion(region === r ? undefined : r)}>
              {r}
            </Chip>
          ))}
        </div>
        <ul className="mt-2 max-h-64 overflow-y-auto rounded-md border border-border bg-card lg:max-h-none" aria-label="Municipalities">
          {results.length === 0 && <li className="px-3 py-3 text-xs text-subtle">No sample municipality matches.</li>}
          {results.map((m) => {
            const active = m.id === selectedId;
            return (
              <li key={m.id}>
                <button
                  type="button"
                  aria-pressed={active}
                  onClick={() => onSelect(m.id)}
                  className={cn(
                    "grid w-full grid-cols-[minmax(0,1fr)_auto] items-baseline gap-2 border-l-2 px-3 py-1.5 text-left text-[0.8125rem] transition-colors focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring",
                    active
                      ? "border-primary bg-primary/10 text-primary"
                      : "border-transparent text-foreground hover:bg-accent/50",
                  )}
                >
                  <span className="truncate">{m.name}</span>
                  <span className="font-mono text-[0.625rem] uppercase tracking-wider text-subtle">{m.region}</span>
                </button>
              </li>
            );
          })}
        </ul>
        <p className="mt-2 text-xs text-subtle">
          {`${getMunicipalities().length} sample municipalities. The full set follows once boundaries are ingested.`}
        </p>
      </section>
    </div>
  );
}
