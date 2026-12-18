import { Link } from "@tanstack/react-router";
import { ArrowUpRight, MapPin, MousePointerClick, TrainFront, X } from "lucide-react";

import { DemoBadge, SourceTag } from "@/components/common/DemoBadge";
import { SectionLabel } from "@/components/common/Panel";
import { Sparkline } from "@/components/common/Sparkline";
import {
  ELECTION_LABEL,
  LATEST_YEAR,
  formatValue,
  getDerivedValue,
  getElectionLists,
  getElectionResult,
  getIndicators,
  isRealIndicator,
  getLayer,
  getLayerRows,
  getLeadingListCounts,
  getMunicipalities,
  getMunicipality,
  getRailNeighbours,
  getSeries,
  getValue,
  type LayerId,
  type LayerRow,
  type Municipality,
} from "@/data";

import { LIST_COLORS } from "./BelgiumMap";

function RankList({ title, rows, onSelect }: { title: string; rows: LayerRow[]; onSelect: (id: string) => void }) {
  return (
    <div>
      <SectionLabel className="mb-1.5">{title}</SectionLabel>
      <ol className="divide-y divide-border border-y border-border">
        {rows.map(({ municipality: m, value }, i) => (
          <li key={m.id}>
            <button
              type="button"
              onClick={() => onSelect(m.id)}
              className="grid w-full grid-cols-[1.25rem_minmax(0,1fr)_auto] items-baseline gap-2 px-2 py-2 text-left text-sm transition-colors hover:bg-accent/60 focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring"
            >
              <span className="tabular-nums text-xs text-subtle">{i + 1}</span>
              <span className="truncate font-medium">{m.name}</span>
              <span className="tabular-nums font-semibold">{value}</span>
            </button>
          </li>
        ))}
      </ol>
    </div>
  );
}

function Overview({ fillLayer, onSelect }: { fillLayer: LayerId | undefined; onSelect: (id: string) => void }) {
  // Highest and lowest follow the theme that colours the map; population when no such theme is on.
  const theme = fillLayer === "unemployment" ? "unemployment" : "population";
  const label = getLayer(theme)?.label ?? "";
  const ranked = getLayerRows(theme).sort((x, y) => y.sortValue - x.sortValue);
  const counts = getLeadingListCounts();
  const total = getMunicipalities().length;
  return (
    <div className="flex flex-col gap-6 p-5">
      <div>
        <div className="flex size-10 items-center justify-center rounded-sm bg-primary text-primary-foreground">
          <MousePointerClick className="size-5" aria-hidden />
        </div>
        <h2 className="mt-4 text-2xl font-extrabold leading-tight tracking-[-0.035em]">Kies een plaats om te beginnen</h2>
        <p className="mt-1 text-[0.8125rem] leading-relaxed text-muted-foreground">
          Klik op een stad of gemeente op de kaart of in de lijst om het profiel te zien. De kleur van de kaart volgt het
          thema dat je links aanzet.
        </p>
      </div>
      {fillLayer === "elections" && (
        <div>
          <SectionLabel className="mb-1.5">Grootste lijst · aantal gemeenten</SectionLabel>
          <ul className="flex flex-col gap-1.5 rounded-md border border-border bg-card p-3 text-xs">
            {counts.map((c) => (
              <li key={c.listId} className="grid grid-cols-[3.5rem_minmax(0,1fr)_2rem] items-center gap-2">
                <span className="text-muted-foreground">{c.label}</span>
                <span className="h-2 overflow-hidden rounded-full bg-muted" aria-hidden>
                  <span className="block h-full rounded-full" style={{ width: `${(c.count / total) * 100}%`, background: LIST_COLORS[c.listId] }} />
                </span>
                <span className="text-right font-semibold tabular-nums">{c.count}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      <div className="flex items-center justify-between gap-2">
        <SectionLabel>{`${label} · ${theme === "population" ? 2026 : LATEST_YEAR}`}</SectionLabel>
        {theme === "population" ? <SourceTag source="statbel" status="actual" /> : <DemoBadge />}
      </div>
      <RankList title="Hoogste" rows={ranked.slice(0, 5)} onSelect={onSelect} />
      <RankList title="Laagste" rows={ranked.slice(-5).reverse()} onSelect={onSelect} />
      <p className={theme === "population" ? "border-l-2 border-primary bg-primary/5 p-3 text-xs leading-relaxed text-muted-foreground" : "border-l-2 border-demo bg-demo/5 p-3 text-xs leading-relaxed text-muted-foreground"}>
        {theme === "population" ? (
          <><span className="font-medium text-primary">Officiële Statbel-cijfers.</span> De rangschikking gebruikt de bevolking op 1 januari 2026.</>
        ) : (
          <><span className="font-medium text-demo">Voorbeelddata.</span> De werkloosheidswaarden zijn gegenereerde invulwaarden en geen echte Belgische statistieken.</>
        )}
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
    <div className="flex flex-col gap-6 p-5">
      <header className="grid grid-cols-[minmax(0,1fr)_auto] items-start gap-2">
        <div className="min-w-0">
          <p className="label-caps flex items-center gap-1">
            <MapPin className="size-3" aria-hidden />
            {m.region}
          </p>
          <h2 className="mt-1.5 break-words text-3xl font-extrabold leading-none tracking-[-0.04em]">{m.name}</h2>
          <p className="text-[0.8125rem] text-muted-foreground">{m.province}</p>
        </div>
        <button
          type="button"
          onClick={onClear}
          aria-label="Selectie wissen"
          className="flex size-7 items-center justify-center rounded-md text-subtle transition-colors hover:bg-accent hover:text-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
        >
          <X className="size-4" aria-hidden />
        </button>
      </header>

      <section>
        <div className="mb-2 flex items-center justify-between gap-2">
          <SectionLabel>Indicatoren</SectionLabel>
        </div>
        <dl className="grid grid-cols-2 gap-2">
          {getIndicators().map((ind) => {
            const series = getSeries(m.id, ind.id);
            const periodLabel = series.length === 1
              ? String(series[0]?.year ?? LATEST_YEAR)
              : series.length > 1
                ? `${series[0]?.year}–${series[series.length - 1]?.year ?? LATEST_YEAR}`
                : "Geen data";
            return (
            <div key={ind.id} className="rounded-sm border border-border bg-card p-3">
              <div className="flex items-center justify-between gap-1">
                <dt className="truncate text-xs text-muted-foreground">{ind.shortLabel}</dt>
                {isRealIndicator(ind.id)
                  ? <SourceTag source={ind.proposedSource} status="actual" />
                  : <DemoBadge label="Demo" />}
              </div>
              <dd className="mt-1.5 text-xl font-extrabold tabular-nums">
                {formatValue(ind, getValue(m.id, ind.id))}
                <span className="ml-1 text-[0.625rem] font-normal text-subtle">{ind.unit}</span>
              </dd>
              <div className="mt-1.5 flex items-center justify-between">
                <Sparkline series={series} />
                <span className="tabular-nums text-[0.5625rem] text-subtle">{periodLabel}</span>
              </div>
            </div>
          );
          })}
        </dl>
      </section>

      <section>
        <SectionLabel className="mb-2">Spoor</SectionLabel>
        <div className="rounded-md border border-border bg-card p-3">
          <div className="flex items-center gap-2 text-[0.8125rem]">
            <TrainFront className="size-4 text-primary" aria-hidden />
            {neighbours.length > 0 ? "Station in de selectie" : "Geen station in de selectie"}
            <span className="ml-auto tabular-nums text-xs tabular-nums text-muted-foreground">
              {`score ${getDerivedValue(m.id, "railAccess")}/100`}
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
                  <span className="ml-auto tabular-nums tabular-nums">{`${formatValue({ decimals: 1 }, s.share)} %`}</span>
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
        className="inline-flex items-center justify-center gap-1.5 rounded-sm bg-primary px-3 py-2.5 text-sm font-bold text-primary-foreground transition-colors hover:bg-primary/90 focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
      >
        Vergelijken in Statistieken
        <ArrowUpRight className="size-4" aria-hidden />
      </Link>
    </div>
  );
}

export function DetailPanel({
  selectedId,
  fillLayer,
  onSelect,
  onClear,
}: {
  selectedId: string | undefined;
  fillLayer: LayerId | undefined;
  onSelect: (id: string) => void;
  onClear: () => void;
}) {
  const m = getMunicipality(selectedId);
  return m ? <Profile m={m} onSelect={onSelect} onClear={onClear} /> : <Overview fillLayer={fillLayer} onSelect={onSelect} />;
}
