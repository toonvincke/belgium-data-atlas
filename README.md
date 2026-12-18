# Belgium Insight

A **frontend-only Belgian public-data exploration app**.

> **Data status:** Thirteen official datasets are imported and validated:
> - Statbel population on 1 January, 1992–2026, harmonised to 565 current municipalities.
> - Statbel population density on 1 January, 1992–2026, including annual municipal surface area, harmonised to all 565 current municipalities.
> - Statbel population age structure for 2026, with a calculated median age for all 565 municipalities and totals reconciled to the official population series.
> - Statbel fiscal-income statistics, income year 2024 (including the official wealth index).
> - Statbel Census 2021 labour-market position, with employment and unemployment rates by current municipality.
> - RVA job-seeking fully unemployed benefit recipients (UVW-WZ), annual averages 2017–2026; 2026 updated through October.
> - Infrabel main tracks in operation.
> - Infrabel operational stations and stops (750 points).
> - NGI-IGN 2025 municipal boundaries for all 565 municipalities (CC BY 4.0).
> - Official Chamber of Representatives results for 2019 and 2024, harmonised to current municipalities.
> - Official European Parliament results for 2024, harmonised to all 565 current municipalities.
> - Official 2024 regional parliament results for Flanders, Wallonia and Brussels; German Community results are included for its 9 municipalities.
> - GTFS stop locations for De Lijn, MIVB/STIB and TEC, mapped to current municipalities. Only stop/station locations are imported; no timetables or journey-planning data.
>
> The synthetic rail-access score and illustrative correlations have been removed. The transit overlay uses only stop coordinates; no routes, trips, stop times, schedules, journey planning or accessibility calculations are included. Median age is calculated from Statbel's 2026 age distribution; the municipality totals reconcile exactly to the official population series. The map's railway geometry, Infrabel points, De Lijn/MIVB/TEC stop locations and 2019/2024 Chamber, 2024 European and regional election results are real.

The interface is in Dutch.

## What is in it

| Section | What it does |
| --- | --- |
| **Verkennen** (Explore) | Map of all 565 Belgian municipalities with switchable population, population density, median age, wealth-index, Census employment/unemployment rates, RVA counts, Infrabel rail, De Lijn/MIVB/TEC stop locations and Chamber, European and regional election layers; filters by region and province, a full-list screen and a collapsible detail panel. |
| **Statistieken** (Statistics) | Compare up to four municipalities. Population and population-density trends (1992–2026), Census 2021 employment and unemployment rates, RVA-UVW-WZ counts (2017–2026) and the Statbel wealth index (2024) are real. Median age (2026) is calculated from Statbel's official age distribution. |
| **Inzichten** (Intelligence) | Exploratory relationships, including a real comparison between income and 2024 election vote concentration. The analyses use only validated official data: density versus median age, employment versus unemployment, and income versus election vote concentration. Correlation does not prove causation. |
| **Databank** (Database) | Searchable catalogue with source, licence and ingestion status; thirteen datasets from NGI, Statbel, RVA, Infrabel, IBZ and Belgian Mobility are validated and integrated. |

## What is deliberately not in it

No backend, database, sign-in, server functions, AI or paid APIs, secrets or
environment variables. Processed statistical data is bundled as local JSON.
The only data requests are for the app's own static boundary and Infrabel network files
(`public/data/municipalities.geojson`, `public/data/infrabel-network.json` and `public/data/transit-stops.json`); fonts are bundled locally.

## Data layer

All data access goes through `src/data` (imported as `@/data`):

- `types.ts`: the typed contract the UI relies on.
- `municipalities.ts`: official list of the 565 current municipalities.
- `indicators.ts`: official Statbel population and density series, median age calculated from the 2026 age structure, fiscal-income values, Census labour-market rates and RVA-UVW-WZ counts.
- `rail.ts`: legacy schematic links; not used in the map or any published indicator.
- `infrabel.ts`: loads the real, simplified railway network and exposes station/stop counts by municipality.
- `transit.ts`: lazy-loads De Lijn, MIVB/STIB and TEC GTFS stop locations and exposes per-municipality operator counts.
- `elections.ts`: official 2019/2024 Chamber results, 2024 European and regional parliament results, and deterministic party colours.
- `boundaries.ts`: loads the municipality outlines from `public/data/municipalities.geojson` and projects them.
- `generated/municipalities.json`: names, NIS codes, provinces, regions and centre points of all 565 municipalities (2025).
- `generated/statbel-population-1992-2026.json`: population by municipality and year, harmonised to current 2025 NIS codes.
- `generated/statbel-population-density-1992-2026.json`: official density per km² and municipal surface area by year for all 565 current municipalities.
- `generated/statbel-fiscal-income-2024.json`: municipal fiscal-income values for income year 2024.
- `generated/rva-unemployment-2017-2026.json`: annual average counts of job-seeking fully unemployed benefit recipients by municipality.
- `generated/infrabel-station-counts.json`: Infrabel station/stop counts assigned to municipalities.
- `public/data/infrabel-network.json`: simplified active main tracks and operational station/stop coordinates.
- `generated/elections-chamber-2019-2024.json`: official Chamber list votes and shares by current municipality for 2019 and 2024.
- `generated/elections-2024-european-regional.json`: official European and regional parliament list votes and shares for all 565 current municipalities, plus German Community results for 9 municipalities.
- `generated/transit-stop-counts.json`: municipal counts by De Lijn, MIVB/STIB and TEC.
- `public/data/transit-stops.json`: deduplicated GTFS stop locations used by the map overlay.
- `generated/census-labour-market-2021.json`: Census employment, unemployment and activity counts/rates by age group.
- `insights.ts`, `datasets.ts`, `layers.ts`: relationship cards, source catalogue and map layers.

Reproducible import scripts:
- `scripts/ingest_statbel_population.py`
- `scripts/ingest_statbel_density.py`
- `scripts/ingest_statbel_income.py`
- `scripts/ingest_rva_unemployment.py`
- `scripts/ingest_infrabel.py`
- `scripts/ingest_elections.py`
- `scripts/ingest_elections_2024.py`
- `scripts/ingest_transit_stops.py`
- `scripts/ingest_census_employment.py`

GitHub Actions downloads official Statbel, RVA, Infrabel and IBZ data, validates municipality coverage and totals where available, then commits processed JSON/GeoJSON. Census 2021 employment rates use employed residents divided by the total population aged 20–64; the unemployment rate uses unemployed residents divided by the active population aged 15–64. Census figures are an administrative-register snapshot, not an annual EAK series. Raw workbooks are not committed. Election results from 581 source municipalities are mapped to the current 565 NIS codes using the official Statbel REFNIS nomenclature and municipal-merger crosswalk. The European 2024 XML contains 12 E5 special voting centres; these are excluded. The regional layer uses Flemish Parliament results for Flanders (300 source municipalities → 285 current), Walloon Parliament results for Wallonia (262 → 261) and Brussels Parliament results for Brussels (19 → 19); German Community Parliament results are additionally shown for its 9 municipalities. No turnout rate is calculated because the municipality XML does not publish a registered-voter denominator. For Chamber results, blank-vote totals are omitted for six facility municipalities where the source does not provide a complete combined total. The RVA figure is an administrative count of benefit recipients registered as jobseekers, not the ILO unemployment rate or all jobseekers. Infrabel operational-point coordinates are indicative and may be off by up to 3 km for large stations. All published numeric indicators and intelligence analyses use validated official datasets. The legacy schematic rail-link module is not used by the interface or by any published score.

## Running locally

```sh
bun install
bun run dev
bun run test
bun run build
```

## Static hosting (GitHub Pages)

The pages use only client-side React, Tailwind CSS and local modules, and page
state (selection, filters, layers) lives in the URL. A dedicated `vite.config.pages.ts` and `build:pages` command build a static
client-rendered app shell without Nitro. The default `vite.config.ts` remains
unchanged for Lovable's SSR preview. The static build sets the
`/belgium-data-atlas/` base path; local JSON assets and the browser router use
the same base path. The deployment workflow creates a `404.html` copy of the
shell so direct links to client-side routes continue to work on GitHub Pages.

The manual deployment workflow is `.github/workflows/deploy-pages.yml`. To publish,
enable **Settings → Pages → Build and deployment → GitHub Actions** in the repository
and run that workflow. Deployment is manual; normal commits and Lovable previews
do not publish to GitHub Pages. No server, database or API is required.

## Built with

React, TypeScript, TanStack Router, Tailwind CSS and Recharts.

## Municipality boundaries

Boundaries, names and NIS codes are real (2025 list, 565 municipalities). The source is NGI-IGN AdminVector, distributed through Opendatasoft as `georef-belgium-municipality`. The NGI identifies its `ngi-standard-open` licence as CC BY 4.0. Geometry is simplified for display by `scripts/build-boundaries.py`. Attribution: `©NGI-IGN, 2025, licence CC BY 4.0`.
