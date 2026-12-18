import { createFileRoute, Link, notFound, type ErrorComponentProps } from "@tanstack/react-router";
import { ArrowLeft, ArrowUpRight, Search } from "lucide-react";
import { z } from "zod";

import { Chip } from "@/components/common/Chip";
import { DemoBadge } from "@/components/common/DemoBadge";
import { Panel, SectionLabel } from "@/components/common/Panel";
import { Input } from "@/components/ui/input";
import { DATASET_STATUS, getDatasets, getLayer, getLayerColumn, getLayerRows, getSource, isLayerId, type Region } from "@/data";

const REGIONS: Region[] = ["Flanders", "Wallonia", "Brussels"];

const searchSchema = z.object({
  q: z.string().optional(),
  region: z.string().optional(),
  sort: z.string().optional(),
});

export const Route = createFileRoute("/layers/$layerId")({
  validateSearch: searchSchema,
  loader: ({ params }) => {
    if (!isLayerId(params.layerId)) throw notFound();
    return null;
  },
  head: ({ params }) => {
    const label = getLayer(params.layerId)?.label ?? "Layer";
    const title = `${label} · full list · Belgium Insight`;
    const description = `Full list of all Belgian municipalities for the ${label} layer, with the proposed source. Values are illustrative demo data.`;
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
      <p className="text-sm text-muted-foreground">This layer does not exist.</p>
      <Link to="/" className="mt-2 inline-block text-sm font-semibold text-primary">
        Back to Explore
      </Link>
    </div>
  ),
  errorComponent: ({ error }: ErrorComponentProps) => (
    <div className="p-6 text-sm text-muted-foreground">{error instanceof Error ? error.message : "Something went wrong."}</div>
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
  const datasets = getDatasets().filter((d) => d.source === layer.proposedSource);
  const column = getLayerColumn(layerId);
  const q = (search.q ?? "").trim().toLowerCase();
  const region = REGIONS.find((r) => r === search.region);
  const byValue = Boolean(column) && search.sort === "value";

  const rows = getLayerRows(layerId)
    .filter(({ municipality: m }) => (!region || m.region === region) && (!q || `${m.name} ${m.province} ${m.id}`.toLowerCase().includes(q)))
    .sort((a, b) => (byValue ? b.sortValue - a.sortValue : 0) || a.municipality.name.localeCompare(b.municipality.name));

  const setSearch = (patch: { q?: string | undefined; region?: string | undefined; sort?: string | undefined }) =>
    navigate({ to: ".", search: (prev) => ({ ...prev, ...patch }), replace: true, resetScroll: false });

  return (
    <div className="mx-auto flex max-w-[78rem] flex-col gap-4 p-3 md:p-5">
      <div>
        <Link to="/" className="inline-flex items-center gap-1.5 text-[0.8125rem] font-semibold text-muted-foreground transition-colors hover:text-foreground">
          <ArrowLeft className="size-4" aria-hidden />
          Back to the map
        </Link>
        <div className="mt-2 flex flex-wrap items-end justify-between gap-3">
          <div className="min-w-0">
            <p className="label-caps">Map layer</p>
            <h1 className="mt-0.5 text-2xl font-extrabold tracking-tight">{layer.label}</h1>
            <p className="mt-1 text-sm text-muted-foreground">{layer.description}</p>
          </div>
          {column && <DemoBadge label="Values are illustrative demo data" />}
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_19rem] lg:items-start">
        <Panel
          title={`${rows.length} municipalities`}
          aside={column ? <DemoBadge /> : undefined}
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
                placeholder="Search name, province or NIS code"
                aria-label="Search this list"
                className="h-8 bg-background pl-8 text-[0.8125rem]"
              />
            </div>
            <div className="flex flex-wrap gap-1.5">
              <Chip active={!region} onClick={() => setSearch({ region: undefined })}>
                All
              </Chip>
              {REGIONS.map((r) => (
                <Chip key={r} active={region === r} onClick={() => setSearch({ region: region === r ? undefined : r })}>
                  {r}
                </Chip>
              ))}
            </div>
            {column && (
              <div className="flex gap-1.5">
                <Chip active={!byValue} onClick={() => setSearch({ sort: undefined })}>
                  A–Z
                </Chip>
                <Chip active={byValue} onClick={() => setSearch({ sort: "value" })}>
                  Highest first
                </Chip>
              </div>
            )}
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[34rem] text-left text-[0.8125rem]">
              <thead>
                <tr className="border-b border-border">
                  <th className="label-caps px-3.5 py-2">Municipality</th>
                  <th className="label-caps px-3 py-2">NIS code</th>
                  <th className="label-caps px-3 py-2">Province</th>
                  <th className="label-caps px-3 py-2">Region</th>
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
            {rows.length === 0 && <p className="p-6 text-center text-[0.8125rem] text-muted-foreground">No municipality matches.</p>}
          </div>
        </Panel>

        <Panel title="Reference" className="order-1 lg:order-2">
          <SectionLabel>Proposed source</SectionLabel>
          <p className="mt-1 text-sm font-bold">{source.name}</p>
          <p className="text-[0.8125rem] text-muted-foreground">{source.publisher}</p>
          <p className="mt-0.5 text-[0.8125rem] text-subtle">{source.portal}</p>
          <p className="mt-2 text-xs font-semibold text-demo">{DATASET_STATUS}</p>

          <SectionLabel className="mt-4">Related datasets</SectionLabel>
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
  );
}
