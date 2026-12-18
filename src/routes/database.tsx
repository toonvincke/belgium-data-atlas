import { createFileRoute } from "@tanstack/react-router";
import { Check, Search } from "lucide-react";
import { z } from "zod";

import { Chip } from "@/components/common/Chip";
import { Panel, SectionLabel } from "@/components/common/Panel";
import { Input } from "@/components/ui/input";
import {
  DATASET_STATUS,
  PIPELINE_DONE,
  PIPELINE_STEPS,
  getDataset,
  getDatasets,
  getSource,
  getSources,
  type Dataset,
} from "@/data";
import { cn } from "@/lib/utils";

const searchSchema = z.object({
  q: z.string().optional(),
  source: z.string().optional(),
  id: z.string().optional(),
});

export const Route = createFileRoute("/database")({
  validateSearch: searchSchema,
  head: () => ({
    meta: [
      { title: "Databank · Belgium Insight" },
      {
        name: "description",
        content: "Catalogus van voorgestelde openbare databronnen voor Belgium Insight: Statbel, Infrabel en officiële verkiezingsuitslagen, nog niet ingeladen of gevalideerd.",
      },
      { property: "og:title", content: "Databank · Belgium Insight" },
      {
        property: "og:description",
        content: "Voorgestelde openbare databronnen, nog niet ingeladen of gevalideerd: Statbel, Infrabel en officiële verkiezingsuitslagen.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: DatabasePage,
});

function StatusBadge({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-sm border border-demo/30 bg-demo/10 px-1.5 py-0.5 tabular-nums text-[0.625rem] uppercase tracking-wider text-demo",
        className,
      )}
    >
      <span className="size-1.5 rounded-full bg-demo" aria-hidden />
      Voorgesteld
    </span>
  );
}

function DatasetDetail({ dataset }: { dataset: Dataset }) {
  const source = getSource(dataset.source);
  const facts = [
    ["Uitgever", source.publisher],
    ["Portaal", source.portal],
    ["Thema", dataset.theme],
    ["Niveau", dataset.granularity],
    ["Verwacht formaat", dataset.expectedFormat],
    ["Verwachte update", dataset.expectedCadence],
  ] as const;
  return (
    <div className="flex flex-col gap-4">
      <div>
        <StatusBadge />
        <h2 className="mt-2 text-base font-bold tracking-tight">{dataset.title}</h2>
        <p className="mt-1 text-[0.8125rem] leading-relaxed text-muted-foreground">{dataset.description}</p>
      </div>

      <dl className="divide-y divide-border rounded-md border border-border text-[0.8125rem]">
        {facts.map(([k, v]) => (
          <div key={k} className="grid grid-cols-[8.5rem_minmax(0,1fr)] gap-2 px-3 py-1.5">
            <dt className="text-subtle">{k}</dt>
            <dd className="min-w-0 break-words">{v}</dd>
          </div>
        ))}
      </dl>

      <div>
        <SectionLabel className="mb-2">Status van het inladen</SectionLabel>
        <ol className="flex flex-col gap-1.5">
          {PIPELINE_STEPS.map((step, i) => {
            const done = i < PIPELINE_DONE;
            return (
              <li key={step} className={cn("flex items-center gap-2 text-[0.8125rem]", done ? "text-foreground" : "text-subtle")}>
                <span
                  className={cn(
                    "flex size-4 items-center justify-center rounded-full border",
                    done ? "border-primary bg-primary text-primary-foreground" : "border-input",
                  )}
                  aria-hidden
                >
                  {done && <Check className="size-3" strokeWidth={3} />}
                </span>
                {step}
                {!done && <span className="ml-auto tabular-nums text-[0.625rem] uppercase tracking-wider">Nog te doen</span>}
              </li>
            );
          })}
        </ol>
      </div>

      <div>
        <SectionLabel className="mb-2">Bedoeld gebruik in de app</SectionLabel>
        <ul className="flex flex-wrap gap-1.5">
          {dataset.feeds.map((f) => (
            <li key={f} className="rounded-full border border-border px-2 py-0.5 text-xs text-muted-foreground">
              {f}
            </li>
          ))}
        </ul>
      </div>

      <p className="rounded-md border border-border bg-background p-3 text-xs leading-relaxed text-subtle">
        Deze fiche beschrijft een bron die we voorstellen te gebruiken. Er is nog niets gedownload of nagekeken, dus de
        gegevens hierboven zijn verwachtingen die we bij de uitgever moeten bevestigen, ook de licentievoorwaarden.
      </p>
    </div>
  );
}

function DatabasePage() {
  const search = Route.useSearch();
  const navigate = Route.useNavigate();

  const sources = getSources();
  const q = (search.q ?? "").trim().toLowerCase();
  const sourceFilter = sources.find((s) => s.id === search.source)?.id;
  const rows = getDatasets().filter(
    (d) =>
      (!sourceFilter || d.source === sourceFilter) &&
      (!q || `${d.title} ${d.theme} ${d.description} ${getSource(d.source).name}`.toLowerCase().includes(q)),
  );
  const selected = getDataset(search.id);

  const update = (patch: Partial<z.infer<typeof searchSchema>>) =>
    navigate({
      to: ".",
      search: (prev) => {
        const next = { ...prev, ...patch };
        return {
          ...(next.q ? { q: next.q } : {}),
          ...(next.source ? { source: next.source } : {}),
          ...(next.id ? { id: next.id } : {}),
        };
      },
      replace: true,
      resetScroll: false,
    });

  return (
    <div className="mx-auto flex max-w-[90rem] flex-col gap-4 p-3 md:p-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="min-w-0">
          <h1 className="text-lg font-bold tracking-tight">Catalogus van datasets</h1>
          <p className="mt-0.5 max-w-2xl text-[0.8125rem] text-muted-foreground">
            Openbare bronnen waarop we willen voortbouwen. Elke fiche is nog niet ingeladen of gevalideerd; geen enkele
            voedt de app al.
          </p>
        </div>
        <span className="rounded-sm border border-demo/30 bg-demo/10 px-2 py-1 tabular-nums text-[0.625rem] uppercase tracking-wider text-demo">
          {DATASET_STATUS}
        </span>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <div className="relative w-full sm:w-72">
          <Search className="pointer-events-none absolute left-2.5 top-1/2 size-3.5 -translate-y-1/2 text-subtle" aria-hidden />
          <Input
            type="search"
            value={search.q ?? ""}
            onChange={(e) => update({ q: e.target.value })}
            placeholder="Zoek op dataset, thema of bron"
            aria-label="Datasets zoeken"
            className="h-8 bg-card pl-8 text-[0.8125rem]"
          />
        </div>
        <div className="flex flex-wrap gap-1.5">
          <Chip active={!sourceFilter} onClick={() => update({ source: "" })}>
            Alle bronnen
          </Chip>
          {sources.map((s) => (
            <Chip key={s.id} active={sourceFilter === s.id} onClick={() => update({ source: sourceFilter === s.id ? "" : s.id })}>
              {s.name}
              <span className="tabular-nums text-[0.625rem] opacity-70">{getDatasets().filter((d) => d.source === s.id).length}</span>
            </Chip>
          ))}
        </div>
        <span className="ml-auto tabular-nums text-xs text-subtle" aria-live="polite">
          {`${rows.length} van ${getDatasets().length} fiches`}
        </span>
      </div>

      <div className="grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_22rem]">
        <Panel bodyClassName="overflow-x-auto p-0">
          <table className="w-full min-w-[38rem] text-[0.8125rem]">
            <thead>
              <tr className="border-b border-border text-left">
                <th className="label-caps px-3.5 py-2 font-normal">Dataset</th>
                <th className="label-caps px-3 py-2 font-normal">Bron</th>
                <th className="label-caps px-3 py-2 font-normal">Thema</th>
                <th className="label-caps px-3 py-2 font-normal">Niveau</th>
                <th className="label-caps px-3 py-2 font-normal">Status</th>
              </tr>
            </thead>
            <tbody>
              {rows.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-3.5 py-10 text-center text-muted-foreground">
                    Geen voorgestelde dataset gevonden. Probeer een andere zoekterm of bron.
                  </td>
                </tr>
              )}
              {rows.map((d) => {
                const isSelected = d.id === selected?.id;
                return (
                  <tr
                    key={d.id}
                    aria-selected={isSelected}
                    onClick={() => update({ id: d.id })}
                    className={cn(
                      "cursor-pointer border-b border-border transition-colors last:border-0",
                      isSelected ? "bg-primary/8" : "hover:bg-accent/30",
                    )}
                  >
                    <td className={cn("border-l-2 px-3.5 py-2.5", isSelected ? "border-primary" : "border-transparent")}>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          update({ id: d.id });
                        }}
                        className={cn(
                          "rounded-sm text-left font-medium focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring",
                          isSelected && "text-primary",
                        )}
                      >
                        {d.title}
                      </button>
                    </td>
                    <td className="px-3 py-2.5 text-muted-foreground">{getSource(d.source).name}</td>
                    <td className="px-3 py-2.5 text-muted-foreground">{d.theme}</td>
                    <td className="px-3 py-2.5 text-muted-foreground">{d.granularity}</td>
                    <td className="px-3 py-2.5">
                      <StatusBadge />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </Panel>

        <Panel className="lg:sticky lg:top-5" title="Fiche" bodyClassName="p-4">
          {selected ? (
            <DatasetDetail dataset={selected} />
          ) : (
            <p className="py-8 text-center text-[0.8125rem] text-muted-foreground">
              Kies een dataset om te zien waar die vandaan zou komen en hoe die gebruikt zou worden.
            </p>
          )}
        </Panel>
      </div>
    </div>
  );
}
