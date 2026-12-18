# Belgium Insight

A **frontend-only Belgian public-data exploration app**.

> **Data status:** Statbel's official fiscal-income data for income year 2024 is
> imported and validated for all 565 municipalities. Population, unemployment,
> median age, rail-access scores and election results are still clearly labelled
> illustrative demo values. Municipality names, NIS codes and map boundaries are
> real; rail links are schematic and election lists are fictional.

The interface is in Dutch.

## What is in it

| Section | What it does |
| --- | --- |
| **Verkennen** (Explore) | Map of all 565 Belgian municipalities with switchable layers, colour by theme, filters by region and province, a full-list screen and a collapsible detail panel. |
| **Statistieken** (Statistics) | Compare up to four municipalities. The Statbel wealth index is real for 2024; other indicators are demo values. |
| **Inzichten** (Intelligence) | Discovery cards for possible relationships between indicators. Correlation does not prove causation. |
| **Databank** (Database) | Searchable catalogue with source, licence and ingestion status; Statbel fiscal income 2024 is the first validated dataset. |

## What is deliberately not in it

No backend, database, sign-in, server functions, AI or paid APIs, secrets or
environment variables. The only data request is for the app's own static boundary file
(`public/data/municipalities.geojson`), and fonts are bundled locally.

## Data layer

All data access goes through `src/data` (imported as `@/data`):

- `types.ts`: the typed contract the UI relies on
- `municipalities.ts`: real municipality list plus a demo size class used by sample indicators\n- `indicators.ts`: real Statbel wealth-index values for 2024 plus generated demo values for population, unemployment and median age\n- `rail.ts`, `elections.ts`: schematic rail links and fictional election results
- `boundaries.ts`: loads the municipality outlines from `public/data/municipalities.geojson` and projects them
- `generated/municipalities.json`: names, NIS codes, provinces, regions and centre points of all 565 municipalities (2025)\n- `generated/statbel-fiscal-income-2024.json`: Statbel municipal fiscal-income values, 2024 income year, matched to all 565 current municipality NIS codes
- `insights.ts`, `datasets.ts`, `layers.ts`: relationship cards, source catalogue, map layers

Components only call exported getter functions. New sources should be added as
reproducible ingestion scripts and processed JSON/GeoJSON, then connected through
the data layer. Real and illustrative values must remain visibly distinguished.
Do not remove demo labels until the corresponding dataset is actually imported
and validated.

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
Statbel's own boundary files, before publishing. The Statbel fiscal-income dataset is real; other statistical values remain illustrative until their sources are imported and validated.
