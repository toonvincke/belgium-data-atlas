import { createFileRoute, Link, notFound, type ErrorComponentProps } from "@tanstack/react-router";
import { ArrowLeft, ArrowUpRight, Search } from "lucide-react";
import { z } from "zod";

import { Chip } from "@/components/common/Chip";
import { SourceTag } from "@/components/common/SourceTag";
import { Panel, SectionLabel } from "@/components/common/Panel";
import { PageHeader } from "@/components/layout/PageHeader";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { getDatasets, getLayer, getLayerColumn, getLayerRows, getProvinces, getRegion, getRegions, getSource, isLayerId, matchesFilter } from "@/data";
import { cn } from "@/lib/utils";

const searchSchema = z.object({
  q: z.string().optional(),
  region: z.string().optional(),
  prov: z.string().optional(),
  sort: z.string().optional(),
});

export const Route = createFileRoute("/layers/$layerId")({
  validateSearch: searchSchema,
  loader: ({ params }) => {
    if (!isLayerId(params.layerId)) throw notFound();
    return null;
  },
  head: ({ params }) => {
    const label = getLayer(params.layerId)?.label ?? "Laag";
    const title = `${label} · volledige lijst · Belgium Insight`;
    const description = params.layerId === "population"
      ? "Officiële Statbel-bevolking op 1 januari 2026 voor alle 565 Belgische gemeenten."
      : params.layerId === "income"
        ? "Officiële Statbel-welvaartsindex per gemeente op basis van het gemiddeld fiscaal inkomen per inwoner, inkomstenjaar 2024 (België = 100)."
        : params.layerId === "employmentRate"
          ? "Statbel Census 2021: werkgelegenheidsgraad van 20-64-jarigen, geaggregeerd naar de huidige 565 gemeenten."
          : params.layerId === "censusUnemploymentRate"
            ? "Statbel Census 2021: werkloosheidsgraad van 15-64-jarigen, geaggregeerd naar de huidige 565 gemeenten."
            : params.layerId === "unemployment"
              ? "Officiële RVA-jaargemiddelden van werkzoekende uitkeringsgerechtigde volledig werklozen (UVW-WZ) voor alle 565 gemeenten; 2026 t/m oktober. Dit is geen werkloosheidsgraad."
        : params.layerId === "rail"
          ? "Infrabel-hoofdsporen in exploitatie en 750 operationele stations/stopplaatsen, met een telling per gemeente."
          : params.layerId === "elections"
            ? "Officiële federale Kamerverkiezingen van 2019 en 2024, geaggregeerd naar de huidige 565 gemeenten. De tabel toont de grootste lijst en het aandeel in 2024."
            : `Volledige lijst van alle Belgische steden en gemeenten voor de laag ${label}. De waarden zijn illustratieve voorbeelddata.`;
    return {
      meta: [
        { title },
        { name: "description", content: description },
        { property: "og:title", content: title },
        { property: "og:description", content: description },
        { property: "og:type", content: "website" },
        { name: "twitter:card", content: "summary_large_image" },
      ],
    };
  },
  notFoundComponent: () => (
    <div className="p-6">
      <p className="text-sm text-muted-foreground">Deze laag bestaat niet.</p>
      <Link to="/" className="mt-2 inline-block text-sm font-semibold text-primary">
        Terug naar Verkennen
      </Link>
    </div>
  ),
  errorComponent: ({ error }: ErrorComponentProps) => (
    <div className="p-6 text-sm text-muted-foreground">{error instanceof Error ? error.message : "Er ging iets mis."}</div>
  ),
  component: LayerListPage,
});

function LayerListPage() {
  const { layerId } = Route.useParams();
  const search = Route.useSearch();
  const navigate = Route.useNavigate();

  if (!isLayerId(layerId)) return null;
  const layer = getLayer(layerId);
  if (!layer) return null;

  const source = getSource(layer.proposedSource);
  const isRealLayer = layerId === "population" || layerId === "income" || layerId === "employmentRate" || layerId === "censusUnemploymentRate" || layerId === "unemployment" || layerId === "rail" || layerId === "elections";
  const datasets = getDatasets().filter((d) => d.source === layer.proposedSource);
  const column = getLayerColumn(layerId);
  const region = getRegion(search.region);
  const provinces = getProvinces(region);
  const province = provinces.find((p) => p === search.prov);
  const byValue = Boolean(column) && search.sort === "value";

  const rows = getLayerRows(layerId)
    .filter(({ municipality: m }) => matchesFilter(m, { region, province, query: search.q }))
    .sort((a, b) => (byValue ? b.sortValue - a.sortValue : 0) || a.municipality.name.localeCompare(b.municipality.name, "nl"));

  const setSearch = (patch: { q?: string | undefined; region?: string | undefined; prov?: string | undefined; sort?: string | undefined }) =>
    navigate({ to: ".", search: (prev) => ({ ...prev, ...patch }), replace: true, resetScroll: false });

  return (
    <div className="flex w-full flex-col">
      <PageHeader
        eyebrow="Kaartlaag — Volledige lijst"
        title={layer.label}
        description={layer.description}
        aside={
          <div className="flex flex-wrap items-center gap-3">
            <Link to="/" className="inline-flex items-center gap-1.5 text-sm font-semibold text-muted-foreground transition-colors hover:text-primary">
              <ArrowLeft className="size-4" aria-hidden />
              Terug naar de kaart
            </Link>
            {column && (isRealLayer ? <SourceTag source={layer.proposedSource} status="actual" /> : <SourceTag source={layer.proposedSource} status="proposed" />)}
          </div>
        }
      />
      <div className="flex flex-col gap-5 p-4 md:p-6 lg:px-8">

      <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_19rem] lg:items-start">
        <Panel
          title={`${rows.length} steden en gemeenten`}
          aside={column ? (isRealLayer ? <SourceTag source={layer.proposedSource} status="actual" /> : <SourceTag source={layer.proposedSource} status="proposed" />) : undefined}
          bodyClassName="p-0"
          className="order-2 min-w-0 lg:order-1"
        >
          <div className="flex flex-wrap items-center gap-2 border-b border-border p-3">
            <div className="relative min-w-48 flex-1">
              <Search className="pointer-events-none absolute left-2.5 top-1/2 size-3.5 -translate-y-1/2 text-subtle" aria-hidden />
              <Input
                type="search"
                value={search.q ?? ""}
                onChange={(e) => setSearch({ q: e.target.value || undefined })}
                placeholder="Zoek op naam, provincie of NIS-code"
                aria-label="Zoeken in deze lijst"
                className="h-8 bg-background pl-8 text-[0.8125rem]"
              />
            </div>
            <div className="flex flex-wrap gap-1.5">
              <Chip active={!region} onClick={() => setSearch({ region: undefined, prov: undefined })}>
                Heel België
              </Chip>
              {getRegions().map((r) => (
                <Chip key={r} active={region === r} onClick={() => setSearch({ region: region === r ? undefined : r, prov: undefined })}>
                  {r}
                </Chip>
              ))}
            </div>
            <Select value={province ?? "all"} onValueChange={(v) => setSearch({ prov: v === "all" ? undefined : v })}>
              <SelectTrigger aria-label="Provincie" className="h-8 w-52 bg-background text-[0.8125rem]">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Alle provincies</SelectItem>
                {provinces.map((p) => (
                  <SelectItem key={p} value={p}>
                    {p}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {column && (
              <div className="flex gap-1.5">
                <Chip active={!byValue} onClick={() => setSearch({ sort: undefined })}>
                  A–Z
                </Chip>
                <Chip active={byValue} onClick={() => setSearch({ sort: "value" })}>
                  Hoogste eerst
                </Chip>
              </div>
            )}
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[34rem] text-left text-[0.8125rem]">
              <thead>
                <tr className="border-b border-border">
                  <th className="label-caps px-3.5 py-2">Gemeente</th>
                  <th className="label-caps px-3 py-2">NIS-code</th>
                  <th className="label-caps px-3 py-2">Provincie</th>
                  <th className="label-caps px-3 py-2">Gewest</th>
                  {column && <th className="label-caps px-3.5 py-2 text-right">{column}</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {rows.map(({ municipality: m, value }) => (
                  <tr key={m.id} className="transition-colors hover:bg-accent/40">
                    <td className="px-3.5 py-1.5">
                      <Link to="/" search={{ m: m.id }} className="font-semibold text-foreground hover:text-primary hover:underline">
                        {m.name}
                      </Link>
                    </td>
                    <td className="px-3 py-1.5 tabular-nums text-muted-foreground">{m.id}</td>
                    <td className="px-3 py-1.5 text-muted-foreground">{m.province}</td>
                    <td className="px-3 py-1.5 text-muted-foreground">{m.region}</td>
                    {column && <td className="px-3.5 py-1.5 text-right font-medium tabular-nums">{value}</td>}
                  </tr>
                ))}
              </tbody>
            </table>
            {rows.length === 0 && <p className="p-6 text-center text-[0.8125rem] text-muted-foreground">Geen gemeente gevonden.</p>}
          </div>
        </Panel>

        <Panel title="Referentie" className="order-1 lg:order-2">
          <SectionLabel>{isRealLayer ? "Bron" : "Voorgestelde bron"}</SectionLabel>
          <p className="mt-1 text-sm font-bold">{source.name}</p>
          <p className="text-[0.8125rem] text-muted-foreground">{source.publisher}</p>
          <p className="mt-0.5 text-[0.8125rem] text-subtle">{source.portal}</p>
          <p className={cn("mt-2 text-xs font-semibold", isRealLayer ? "text-primary" : "text-demo")}>{isRealLayer ? "Ingeladen · gevalideerd" : "Nog niet ingeladen"}</p>

          <SectionLabel className="mt-4">Verwante datasets</SectionLabel>
          <ul className="mt-1.5 flex flex-col gap-1">
            {datasets.map((d) => (
              <li key={d.id}>
                <Link
                  to="/database"
                  search={{ id: d.id }}
                  className="group grid grid-cols-[minmax(0,1fr)_auto] items-center gap-2 rounded-md border border-border px-2.5 py-1.5 text-[0.8125rem] transition-colors hover:border-primary/50"
                >
                  <span className="truncate">{d.title}</span>
                  <ArrowUpRight className="size-3.5 text-subtle group-hover:text-primary" aria-hidden />
                </Link>
              </li>
            ))}
          </ul>
        </Panel>
      </div>
      </div>
    </div>
  );
}
