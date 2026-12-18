import { createFileRoute } from "@tanstack/react-router";
import { PanelRightClose, PanelRightOpen } from "lucide-react";
import { useMemo } from "react";
import { z } from "zod";

import { BelgiumMap } from "@/components/explore/BelgiumMap";
import { DetailPanel } from "@/components/explore/DetailPanel";
import { LayerPanel } from "@/components/explore/LayerPanel";
import { PageHeader } from "@/components/layout/PageHeader";
import {
  DEFAULT_LAYERS,
  filterMunicipalities,
  getFillLayer,
  getMunicipalities,
  getMunicipality,
  getProvinces,
  getRegion,
  getRegions,
  isLayerId,
  toggleLayer as nextLayers,
  type LayerId,
  type Region,
} from "@/data";
import { cn } from "@/lib/utils";

const searchSchema = z.object({
  m: z.string().optional(),
  layers: z.array(z.string()).optional(),
  region: z.string().optional(),
  prov: z.string().optional(),
  panel: z.string().optional(),
});

export const Route = createFileRoute("/")({
  validateSearch: searchSchema,
  head: () => ({
    meta: [
      { title: "Verkennen · Belgium Insight" },
      {
        name: "description",
        content:
          "Verken een kaart van alle Belgische steden en gemeenten met lagen voor bevolking, werkloosheid, spoor en verkiezingen. Illustratieve voorbeeldwaarden.",
      },
      { property: "og:title", content: "Verkennen · Belgium Insight" },
      {
        property: "og:description",
        content: "Verken een kaart van alle Belgische steden en gemeenten met schakelbare lagen. Prototype met illustratieve voorbeeldwaarden.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: ExplorePage,
});

function ExplorePage() {
  const search = Route.useSearch();
  const navigate = Route.useNavigate();

  const selectedId = getMunicipality(search.m)?.id;
  const activeLayers: LayerId[] = search.layers ? search.layers.filter(isLayerId) : DEFAULT_LAYERS;
  const layerSet = new Set(activeLayers);
  const region = getRegion(search.region);
  const province = getProvinces(region).find((p) => p === search.prov);
  const panelOpen = search.panel !== "closed";

  const visibleIds = useMemo(
    () => (region || province ? new Set(filterMunicipalities({ region, province }).map((m) => m.id)) : undefined),
    [region, province],
  );

  // Selecting a place always shows its details, so the panel opens again.
  const select = (id: string | undefined) =>
    navigate({
      to: ".",
      search: (prev) => ({ ...prev, m: id, panel: id ? undefined : prev.panel }),
      replace: true,
      resetScroll: false,
    });

  const toggleLayer = (id: LayerId) => {
    const next = nextLayers(activeLayers, id);
    return navigate({ to: ".", search: (prev) => ({ ...prev, layers: next }), replace: true, resetScroll: false });
  };

  const setFilter = (next: { region: Region | undefined; province: string | undefined }) =>
    navigate({
      to: ".",
      search: (prev) => ({ ...prev, region: next.region, prov: next.province }),
      replace: true,
      resetScroll: false,
    });

  const setPanel = (open: boolean) =>
    navigate({ to: ".", search: (prev) => ({ ...prev, panel: open ? undefined : "closed" }), replace: true, resetScroll: false });

  return (
    <div className="flex flex-col lg:h-full">
      <PageHeader
        eyebrow="01 — Verkennen"
        title="België in kaart."
        description="Verken alle steden en gemeenten, schakel een thema in en klik door naar het profiel van een plaats. De kleur volgt steeds de actieve kaartlaag."
        aside={
          <div className="flex flex-wrap gap-x-6 gap-y-2 text-xs font-semibold text-muted-foreground">
            <span><strong className="mr-1.5 text-lg font-extrabold text-foreground">{getMunicipalities().length}</strong> steden en gemeenten</span>
            <span><strong className="mr-1.5 text-lg font-extrabold text-foreground">{getRegions().length}</strong> gewesten</span>
            <span><strong className="mr-1.5 text-lg font-extrabold text-foreground">{getProvinces().length}</strong> provincies</span>
          </div>
        }
      />
      <div
        className={cn(
          "flex flex-col lg:grid lg:min-h-0 lg:flex-1",
          panelOpen ? "lg:grid-cols-[17rem_minmax(0,1fr)_21rem]" : "lg:grid-cols-[17rem_minmax(0,1fr)_3rem]",
        )}
      >
        <div className="order-2 border-border bg-panel lg:order-1 lg:min-h-0 lg:border-r">
          <LayerPanel
            layers={layerSet}
            onToggleLayer={toggleLayer}
            selectedId={selectedId}
            onSelect={select}
            region={region}
            province={province}
            onFilter={setFilter}
          />
        </div>
        <div className="order-1 h-[60vh] min-h-96 bg-background p-3 sm:p-4 lg:order-2 lg:h-auto lg:min-h-0">
          <BelgiumMap layers={layerSet} selectedId={selectedId} onSelect={select} visibleIds={visibleIds} />
        </div>
        <aside aria-label="Details" className="order-3 flex flex-col border-t border-border bg-panel lg:min-h-0 lg:border-l lg:border-t-0">
          {panelOpen ? (
            <>
              <div className="flex h-11 shrink-0 items-center justify-between border-b border-border pl-4 pr-1.5">
                <span className="label-caps">Gemeenteprofiel</span>
                <button
                  type="button"
                  onClick={() => setPanel(false)}
                  aria-label="Paneel inklappen"
                  title="Paneel inklappen"
                  aria-expanded
                  className="flex size-8 items-center justify-center rounded-sm text-subtle transition-colors hover:bg-accent hover:text-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
                >
                  <PanelRightClose className="size-4" aria-hidden />
                </button>
              </div>
              <div className="min-h-0 flex-1 lg:overflow-y-auto">
                <DetailPanel
                  selectedId={selectedId}
                  fillLayer={getFillLayer(activeLayers)}
                  onSelect={select}
                  onClear={() => select(undefined)}
                />
              </div>
            </>
          ) : (
            <button
              type="button"
              onClick={() => setPanel(true)}
              aria-label="Paneel uitklappen"
              title="Paneel uitklappen"
              aria-expanded={false}
              className="flex w-full items-center gap-2 px-4 py-2.5 text-subtle transition-colors hover:bg-accent hover:text-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring lg:h-full lg:flex-col lg:px-0 lg:py-3"
            >
              <PanelRightOpen className="size-4 shrink-0" aria-hidden />
              <span className="label-caps lg:[writing-mode:vertical-rl]">Details</span>
            </button>
          )}
        </aside>
      </div>
    </div>
  );
}
