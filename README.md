# Belgium Insight

A **frontend-only prototype** of a Belgian public-data exploration tool.

> **All data in this prototype is illustrative.** Every number is a generated
> placeholder so the interface can be explored. Nothing here is a real Belgian
> statistic, municipality boundaries and names are real but the values shown on them are not,
> the rail links are schematic, and the election lists are fictional.

## What is in it

| Section | What it does |
| --- | --- |
| **Explore** | Schematic map of Belgium with switchable layers (municipalities, population, unemployment, rail stations, election results), municipality search and a detail panel. |
| **Statistics** | Compare up to four municipalities for one indicator and period. |
| **Intelligence** | Discovery cards for possible relationships between indicators. Correlation does not prove causation. |
| **Database** | Searchable catalogue of proposed sources (Statbel, Infrabel, official election results), all pending ingestion and validation. |

## What is deliberately not in it

No backend, database, sign-in, server functions, AI or paid APIs, secrets or
environment variables. The only data request is for the app's own static boundary file
(`public/data/municipalities.geojson`), and fonts are bundled locally.

## Data layer

All data access goes through `src/data` (imported as `@/data`):

- `types.ts`: the typed contract the UI relies on
- `municipalities.ts`, `indicators.ts`, `rail.ts`, `elections.ts`: real municipality list plus generated demo values
- `boundaries.ts`: loads the municipality outlines from `public/data/municipalities.geojson` and projects them
- `generated/municipalities.json`: names, NIS codes, provinces, regions and centre points of all 565 municipalities (2025)
- `insights.ts`, `datasets.ts`, `layers.ts`: relationship cards, source catalogue, map layers

Components only call the exported getter functions. To move to real data,
replace the contents of these modules with loaders for processed JSON/GeoJSON
files that return the same types; no component needs to change. Remove the
"demo data" labels (`src/components/common/DemoBadge.tsx`) only once the values
behind them are real and validated.

## Running locally

```sh
bun install   # or npm install
bun run dev
bun run test
```

## Static hosting (GitHub Pages)

The pages use only client-side React, Tailwind CSS and local modules, and page
state (selection, filters, layers) lives in the URL. The current project
template renders pages through a small server at build time, so publishing to
GitHub Pages needs one extra step: switch the build to static prerendering of
the four routes (`/`, `/statistics`, `/intelligence`, `/database`) and set the
base path to the repository name. No application code depends on a server.

## Built with

React, TypeScript, TanStack Router, Tailwind CSS, Recharts.

## Municipality boundaries

Boundaries, names and NIS codes are real (2025 list, 565 municipalities). They come from
Opendatasoft's `georef-belgium-municipality` export and are simplified for display by
`scripts/build-boundaries.py`. Confirm the licence and attribution of that source, or swap in
Statbel's own boundary files, before publishing. All statistical values remain illustrative.
