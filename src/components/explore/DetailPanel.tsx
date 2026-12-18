import { Link } from "@tanstack/react-router";
import { ArrowUpRight, MapPin, MousePointerClick, TrainFront, X } from "lucide-react";

import { DemoBadge, SourceTag } from "@/components/common/DemoBadge";
import { SectionLabel } from "@/components/common/Panel";
import { Sparkline } from "@/components/common/Sparkline";
import {
  ELECTION_LABEL,
  FIRST_YEAR,
  LATEST_YEAR,
  formatValue,
  getDerivedValue,
  getElectionLists,
  getElectionResult,
  getIndicators,
  getMunicipalities,
  getMunicipality,
  getRailNeighbours,
  getSeries,
  getValue,
  type Municipality,
} from "@/data";

import { LIST_COLORS } from "./BelgiumMap";

function Overview({ onSelect }: { onSelect: (id: string) => void }) {
  const ranked = getMunicipalities()
    .map((m) => ({ m, rate: getValue(m.id, "unemployment") ?? 0, pop: getValue(m.id, "population") ?? 0 }))
    .sort((a, b) => b.rate - a.rate);
  const prompts = [
    { label: "Highest unemployment in the sample", item: ranked[0] },
    { label: "Lowest unemployment in the sample", item: ranked[ranked.length - 1] },
    { label: "Largest population in the sample", item: [...ranked].sort((a, b) => b.pop - a.pop)[0] },
  ];
  return (
    <div className="flex flex-col gap-5 p-4">
      <div>
        <div className="flex size-9 items-center justify-center rounded-md border border-border bg-card text-primary">
          <MousePointerClick className="size-4" aria-hidden />
        </div>
        <h2 className="mt-3 text-base font-semibold tracking-tight">Pick a place to begin</h2>
        <p className="mt-1 text-[0.8125rem] leading-relaxed text-muted-foreground">
          Select a municipality on the map or from the list to see its profile. Switch layers on and off to look at the
          same places from different angles.
        </p>
      </div>
      <div>
        <SectionLabel className="mb-2">Starting points</SectionLabel>
        <ul className="flex flex-col gap-1.5">
          {prompts.map(({ label, item }) =>
            item ? (
              <li key={label}>
                <button
                  type="button"
                  onClick={() => onSelect(item.m.id)}
                  className="group grid w-full grid-cols-[minmax(0,1fr)_auto] items-center gap-2 rounded-md border border-border bg-card px-3 py-2 text-left transition-colors hover:border-primary/40 focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
                >
                  <span className="min-w-0">
                    <span className="block text-xs text-subtle">{label}</span>
                    <span className="block truncate text-[0.8125rem] font-medium">{item.m.name}</span>
                  </span>
                  <ArrowUpRight className="size-4 text-subtle transition-colors group-hover:text-primary" aria-hidden />
                </button>
              </li>
            ) : null,
          )}
        </ul>
      </div>
      <p className="rounded-md border border-demo/25 bg-demo/5 p-3 text-xs leading-relaxed text-muted-foreground">
        <span className="font-medium text-demo">Everything here is illustrative.</span> Values are generated
        placeholders so the interface can be explored. They are not real Belgian statistics.
      </p>
    </div>
  );
}

function Profile({ m, onSelect, onClear }: { m: Municipality; onSelect: (id: string) => void; onClear: () => void }) {
  const election = getElectionResult(m.id);
  const lists = getElectionLists();
  const neighbours = getRailNeighbours(m.id)
    .map((id) => getMunicipality(id))
    .filter((x): x is Municipality => Boolean(x));

  return (
    <div className="flex flex-col gap-5 p-4">
      <header className="grid grid-cols-[minmax(0,1fr)_auto] items-start gap-2">
        <div className="min-w-0">
          <p className="label-caps flex items-center gap-1">
            <MapPin className="size-3" aria-hidden />
            {m.region}
          </p>
          <h2 className="mt-1 truncate text-xl font-semibold tracking-tight">{m.name}</h2>
          <p className="text-[0.8125rem] text-muted-foreground">{m.province}</p>
        </div>
        <button
          type="button"
          onClick={onClear}
          aria-label="Clear selection"
          className="flex size-7 items-center justify-center rounded-md text-subtle transition-colors hover:bg-accent hover:text-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
        >
          <X className="size-4" aria-hidden />
        </button>
      </header>

      <section>
        <div className="mb-2 flex items-center justify-between gap-2">
          <SectionLabel>{`Indicators · ${LATEST_YEAR}`}</SectionLabel>
          <DemoBadge />
        </div>
        <dl className="grid grid-cols-2 gap-2">
          {getIndicators().map((ind) => (
            <div key={ind.id} className="rounded-md border border-border bg-card p-2.5">
              <dt className="truncate text-xs text-muted-foreground">{ind.shortLabel}</dt>
              <dd className="mt-1 font-mono text-[0.9375rem] font-medium tabular-nums">
                {formatValue(ind, getValue(m.id, ind.id))}
                <span className="ml-1 text-[0.625rem] font-normal text-subtle">{ind.unit}</span>
              </dd>
              <div className="mt-1.5 flex items-center justify-between">
                <Sparkline series={getSeries(m.id, ind.id)} />
                <span className="font-mono text-[0.5625rem] text-subtle">{`${FIRST_YEAR}–${String(LATEST_YEAR).slice(2)}`}</span>
              </div>
            </div>
          ))}
        </dl>
        <SourceTag source="statbel" className="mt-2 block" />
      </section>

      <section>
        <SectionLabel className="mb-2">Rail</SectionLabel>
        <div className="rounded-md border border-border bg-card p-3">
          <div className="flex items-center gap-2 text-[0.8125rem]">
            <TrainFront className="size-4 text-primary" aria-hidden />
            {neighbours.length > 0 ? "Station in sample set" : "No station in sample set"}
            <span className="ml-auto font-mono text-xs tabular-nums text-muted-foreground">
              {`access ${getDerivedValue(m.id, "railAccess")}/100`}
            </span>
          </div>
          {neighbours.length > 0 && (
            <div className="mt-2.5 flex flex-wrap gap-1.5">
              {neighbours.map((n) => (
                <button
                  key={n.id}
                  type="button"
                  onClick={() => onSelect(n.id)}
                  className="rounded-full border border-border px-2 py-0.5 text-xs text-muted-foreground transition-colors hover:border-primary/40 hover:text-primary focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
                >
                  {n.name}
                </button>
              ))}
            </div>
          )}
        </div>
        <SourceTag source="infrabel" className="mt-2 block" />
      </section>

      {election && (
        <section>
          <SectionLabel className="mb-2">{ELECTION_LABEL}</SectionLabel>
          <div className="rounded-md border border-border bg-card p-3">
            <div className="flex h-2 overflow-hidden rounded-full" aria-hidden>
              {election.shares.map((s) => (
                <span key={s.listId} style={{ width: `${s.share}%`, background: LIST_COLORS[s.listId] }} />
              ))}
            </div>
            <ul className="mt-2.5 grid grid-cols-2 gap-x-4 gap-y-1 text-xs">
              {election.shares.map((s) => (
                <li key={s.listId} className="flex items-center gap-1.5">
                  <span className="size-2 rounded-full" style={{ background: LIST_COLORS[s.listId] }} aria-hidden />
                  <span className="text-muted-foreground">{lists.find((l) => l.id === s.listId)?.label}</span>
                  <span className="ml-auto font-mono tabular-nums">{`${s.share.toFixed(1)}%`}</span>
                </li>
              ))}
            </ul>
          </div>
          <SourceTag source="elections" className="mt-2 block" />
        </section>
      )}

      <Link
        to="/statistics"
        search={{ cmp: [m.id] }}
        className="inline-flex items-center justify-center gap-1.5 rounded-md border border-primary/40 bg-primary/10 px-3 py-2 text-[0.8125rem] font-medium text-primary transition-colors hover:bg-primary/15 focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
      >
        Compare in Statistics
        <ArrowUpRight className="size-4" aria-hidden />
      </Link>
    </div>
  );
}

export function DetailPanel({
  selectedId,
  onSelect,
  onClear,
}: {
  selectedId: string | undefined;
  onSelect: (id: string) => void;
  onClear: () => void;
}) {
  const m = getMunicipality(selectedId);
  return m ? <Profile m={m} onSelect={onSelect} onClear={onClear} /> : <Overview onSelect={onSelect} />;
}
