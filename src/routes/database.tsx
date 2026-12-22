import { createFileRoute } from "@tanstack/react-router";
import { Check, ExternalLink, Search } from "lucide-react";
import { z } from "zod";

import { Chip } from "@/components/common/Chip";
import { Panel, SectionLabel } from "@/components/common/Panel";
import { PageHeader } from "@/components/layout/PageHeader";
import { Input } from "@/components/ui/input";
import {
  DATASET_STATUS,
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
        content: "Catalogus van Belgische open databronnen en hun verwerkingsstatus. NGI-gemeentegrenzen, Statbel-bevolkings-, dichtheids- en inkomensdata, Census 2021-arbeidsmarktgegevens, RVA-statistieken, Infrabel-spoorgegevens, De Lijn/MIVB/TEC-haltes en IBZ-verkiezingsuitslagen zijn ingeladen en gevalideerd.",
      },
      { property: "og:title", content: "Databank · Belgium Insight" },
      {
        property: "og:description",
        content: "Belgische open databronnen met bronvermelding, licentie en actuele inleesstatus.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: DatabasePage,
});

function StatusBadge({ className, status = "proposed" }: { className?: string; status?: "proposed" | "validated" | undefined }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-sm border px-1.5 py-0.5 tabular-nums text-[0.625rem] uppercase tracking-wider",
        status === "validated" ? "border-primary/30 bg-primary/10 text-primary" : "border-demo/30 bg-demo/10 text-demo",
        className,
      )}
    >
      <span className={cn("size-1.5 rounded-full", status === "validated" ? "bg-primary" : "bg-demo")} aria-hidden />
      {status === "validated" ? "Ingeladen · gevalideerd" : "Voorgesteld"}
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
    ["Referentieperiode", dataset.referencePeriod ?? "Nog te bepalen"],
    ["Licentie", dataset.license ?? "Nog te bevestigen"],
  ] as const;
  return (
    <div className="flex flex-col gap-4">
      <div>
        <StatusBadge status={dataset.status} />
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
        <SectionLabel className="mb-2">Officiële databron</SectionLabel>
        <a
          href={dataset.sourceUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex max-w-full items-center gap-2 rounded-md border border-border bg-background px-3 py-2 text-[0.8125rem] font-medium text-primary transition-colors hover:bg-accent/40 focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
        >
          <span className="min-w-0 break-all">{source.publisher} · {source.portal}</span>
          <ExternalLink className="size-3.5 shrink-0" aria-hidden />
          <span className="sr-only">(opent in een nieuw tabblad)</span>
        </a>
        <p className="mt-1.5 text-xs leading-relaxed text-subtle">
          {dataset.status === "validated"
            ? "Raadpleeg de oorspronkelijke publicatie en bronvoorwaarden via deze link."
            : "Dit is de officiële referentiebron voor deze voorgestelde dataset; de concrete gegevensselectie moet nog worden bevestigd."}
        </p>
      </div>

      <div>
        <SectionLabel className="mb-2">Status van het inladen</SectionLabel>
        <ol className="flex flex-col gap-1.5">
          {PIPELINE_STEPS.map((step, i) => {
            const done = i < (dataset.status === "validated" ? PIPELINE_STEPS.length : 1);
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
        {dataset.status === "validated"
          ? "Deze dataset is effectief gedownload, gekoppeld aan alle 565 gemeenten en gecontroleerd op volledige NIS-code-dekking. De verwerkte JSON staat in de repository; de ruwe bron blijft bij Statbel."
          : "Deze fiche beschrijft een bron die we voorstellen te gebruiken. De gegevens, licentie en technische structuur moeten nog verder worden bevestigd voordat ze in de app worden ingeladen."}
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
    <div className="flex w-full flex-col">
      <PageHeader
        eyebrow="04 — Databank"
        title="Van bron naar betrouwbare data."
        description="Openbare Belgische databronnen met hun licentie, geografisch niveau en verwerkingsstatus. De kaart en statistieken gebruiken inmiddels gevalideerde NGI-, Statbel-, RVA-, Infrabel-, Belgian Mobility- en IBZ-data."
        aside={
          <span className="inline-flex rounded-sm border border-primary/30 bg-primary/10 px-2 py-1 text-[0.6875rem] font-bold uppercase tracking-wider text-primary">
            {DATASET_STATUS}
          </span>
        }
      />
      <div className="flex flex-col gap-5 p-4 md:p-6 lg:px-8">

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
              <span className="tabular-nums text-[0.625rem] text-foreground/80">{getDatasets().filter((d) => d.source === s.id).length}</span>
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
                    Geen dataset gevonden. Probeer een andere zoekterm of bron.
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
                      <StatusBadge status={d.status} />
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
              Kies een dataset om de bron, licentie, referentieperiode en het gebruik in de app te bekijken.
            </p>
          )}
        </Panel>
      </div>
      </div>
    </div>
  );
}
