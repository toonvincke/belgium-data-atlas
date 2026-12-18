import { createFileRoute } from "@tanstack/react-router";
import { z } from "zod";

import { BelgiumMap } from "@/components/explore/BelgiumMap";
import { DetailPanel } from "@/components/explore/DetailPanel";
import { LayerPanel } from "@/components/explore/LayerPanel";
import { DEFAULT_LAYERS, getMunicipality, isLayerId, type LayerId } from "@/data";

const searchSchema = z.object({
  m: z.string().optional(),
  layers: z.array(z.string()).optional(),
});

export const Route = createFileRoute("/")({
  validateSearch: searchSchema,
  head: () => ({
    meta: [
      { title: "Explore · Belgium Insight" },
      {
        name: "description",
        content: "Explore a schematic map of Belgium with layers for municipalities, population, unemployment, rail and elections. Illustrative demo data.",
      },
      { property: "og:title", content: "Explore · Belgium Insight" },
      {
        property: "og:description",
        content: "Explore a schematic map of Belgium with switchable layers. Prototype with illustrative demo data.",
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

  const select = (id: string | undefined) =>
    navigate({ to: ".", search: (prev) => ({ ...prev, m: id }), replace: true, resetScroll: false });

  const toggleLayer = (id: LayerId) => {
    const next = layerSet.has(id) ? activeLayers.filter((l) => l !== id) : [...activeLayers, id];
    navigate({ to: ".", search: (prev) => ({ ...prev, layers: next }), replace: true, resetScroll: false });
  };

  return (
    <div className="flex flex-col lg:grid lg:h-full lg:grid-cols-[16.5rem_minmax(0,1fr)_20.5rem]">
      <h1 className="sr-only">Explore Belgium</h1>
      <div className="order-2 border-border bg-panel lg:order-1 lg:overflow-y-auto lg:border-r">
        <LayerPanel layers={layerSet} onToggleLayer={toggleLayer} selectedId={selectedId} onSelect={select} />
      </div>
      <div className="order-1 h-[58vh] min-h-80 border-b border-border lg:order-2 lg:h-auto lg:min-h-0 lg:border-b-0">
        <BelgiumMap layers={layerSet} selectedId={selectedId} onSelect={select} />
      </div>
      <aside
        aria-label="Details"
        className="order-3 border-t border-border bg-panel lg:overflow-y-auto lg:border-l lg:border-t-0"
      >
        <DetailPanel selectedId={selectedId} onSelect={select} onClear={() => select(undefined)} />
      </aside>
    </div>
  );
}
