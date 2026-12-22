# Belgium Insight

A **frontend-only Belgian public-data exploration app**.

> **Data status:** Forty-two official dataset entries are imported and validated:
> - Statbel population on 1 January, 1992–2026, harmonised to 565 current municipalities.
> - Statbel population density on 1 January, 1992–2026, including annual municipal surface area, harmonised to all 565 current municipalities.
> - Statbel population age structure for 2026, with median age and broad age composition for all 565 municipalities. Provincial, regional and national age totals are calculated from complete municipal records; community-level age figures are not derived where the source has no valid Community classification.
> - Statbel household counts and household types on 1 January 2026, covering all 565 municipalities with directly published province, region and national aggregates reconciled against municipal sums.
> - Statbel fiscal-income statistics, income year 2024 (assessment year 2025), including the official wealth index and reconciled province, region, Belgium and German-speaking Community aggregates.
> - Statbel administrative disposable income (ADI), 2020–2024: municipal median equivalent administrative disposable income and administrative poverty risk for 564 municipal records per year, with quality suppression and benchmark-only higher-level values. Herstappe is combined with Tongeren-Borgloon.
> - RVA job-seeking fully unemployed benefit recipients (UVW-WZ), annual averages 2017–2026; 2026 updated through October.
> - Infrabel main tracks in operation.
> - Infrabel operational stations and stops (750 points).
> - NGI-IGN 2025 municipal boundaries for all 565 municipalities (CC BY 4.0).
> - Official Chamber of Representatives results for 2019 and 2024, harmonised to current municipalities.
> - Official European Parliament results for 2024, harmonised to all 565 current municipalities.
> - Official 2024 regional parliament results for Flanders, Wallonia and Brussels; German Community results are included for its 9 municipalities.
> - GTFS stop locations for De Lijn, MIVB/STIB and TEC, mapped to current municipalities. Only stop/station locations are imported; no timetables or journey-planning data.
> - Additional validated entries cover Statbel education, poverty/inequality, business survival and regional wages, plus road-safety and Safety Monitor statistics from official Belgian sources.
> - DVZ/CGRS national asylum statistics: persons filing first/subsequent applications (2016–2025) and persons affected by decision outcomes (2019–2025). Fedasil reception capacity and occupancy are also shown as national-only context (2022–2026); none of these are municipal estimates.
> - Statbel acquisitions of Belgian nationality per municipality, 1992–2025, with validated province, region and Belgium aggregates. This covers several legal routes and is not synonymous with naturalisation; it is not a map layer.
> - Statbel residents without Belgian nationality and their share, 1992–2026, harmonised to the current 565 municipalities using official REFNIS changes. Includes current province, region, German-speaking Community and Belgium context.
> - Statbel housing and real-estate data: building stock (2023–2026), building permits (1996–2025 plus 2026 year-to-date), transactions and median prices (2010–2026 latest quarter), and Census housing tenure/occupancy snapshots (2011 and 2021). Municipal coverage and valid higher-level aggregates are retained; suppressed prices remain unavailable.
>
> The synthetic rail-access score and illustrative correlations have been removed. The transit overlay uses only stop coordinates; no routes, trips, stop times, schedules, journey planning or accessibility calculations are included. Median age is calculated from Statbel's 2026 age distribution; the municipality totals reconcile exactly to the official population series. The map's railway geometry, Infrabel points, De Lijn/MIVB/TEC stop locations and 2019/2024 Chamber, 2024 European and regional election results are real.

The interface is in Dutch.

## Statistics coverage standard

Every statistics category is planned for municipal, provincial, regional and national context, plus community-level aggregates wherever the official definitions and source coverage support valid figures. Regions and Communities are treated as distinct concepts; Brussels is never assigned to one Community by assumption. Aggregation formulas, denominators, reference periods and source links must be documented. See [`docs/STATISTICS_ROADMAP.md`](docs/STATISTICS_ROADMAP.md) for the mandatory coverage and validation rules.

## What is in it

| Section | What it does |
| --- | --- |
| **Verkennen** (Explore) | Map of all 565 Belgian municipalities with switchable population, population density, median age, wealth-index, RVA benefit-recipient counts, RVA counts, Infrabel rail, De Lijn/MIVB/TEC stop locations and Chamber, European and regional election layers; filters by region and province, a full-list screen and a collapsible detail panel. |
| **Statistieken** (Statistics) | Compare up to four municipalities. Population and population-density trends (1992–2026), RVA-UVW-WZ counts (2017–2026), the Statbel wealth index (2024), median equivalent administrative disposable income and administrative poverty risk (2020–2024) are real. Median age (2026) is calculated from Statbel's official age distribution. National asylum applications and CGRS decision outcomes (2016–2025) are shown as Belgium-wide context only. Municipal acquisitions of Belgian nationality (1992–2025), residents without Belgian nationality (1992–2026), population by origin/country of birth (2000–2026), internal/international migration flows (1992–2025), and the 2025 active VAT-enterprise snapshot are available as selectable statistics indicators and in municipality profiles, with geographic context and no new map layers. |
| **Inzichten** (Intelligence) | Exploratory relationships, including a real comparison between income and 2024 election vote concentration. The analyses use only validated official data: income versus election vote concentration. Correlation does not prove causation. |
| **Databank** (Database) | Searchable catalogue with source, licence and ingestion status; 42 dataset entries from Statbel, RVA, Federal Police, DVZ/CGVS, Fedasil, Eurostat, NGI, Infrabel, elections and Belgian Mobility are validated and integrated. |

## What is deliberately not in it

No backend, database, sign-in, server functions, AI or paid APIs, secrets or
environment variables. Processed statistical data is bundled as local JSON.
The only data requests are for the app's own static boundary and Infrabel network files
(`public/data/municipalities.geojson`, `public/data/infrabel-network.json` and `public/data/transit-stops.json`); fonts are bundled locally.

## Data layer

All data access goes through `src/data` (imported as `@/data`):

- `types.ts`: the typed contract the UI relies on.
- `municipalities.ts`: official list of the 565 current municipalities.
- `indicators.ts`: official Statbel population and density series, median age calculated from the 2026 age structure, fiscal-income and ADI values, RVA-UVW-WZ counts, nationality acquisitions and non-Belgian population counts/shares.
- `income-aggregates.ts`: validated fiscal-income context for province, region, German-speaking Community and Belgium.
- `adi.ts`: validated municipal ADI series and benchmark context; quality-suppressed values are never returned.
- `infrabel.ts`: loads the real, simplified railway network and exposes station/stop counts by municipality.
- `transit.ts`: lazy-loads De Lijn, MIVB/STIB and TEC GTFS stop locations and exposes per-municipality operator counts.
- `elections.ts`: official 2019/2024 Chamber results, 2024 European and regional parliament results, and deterministic party colours.
- `asylum.ts`: national DVZ application and CGVS decision series; never attributed to municipalities.
- `nationality-acquisitions.ts`: municipal annual acquisitions of Belgian nationality, with validated province, region and Belgium context.
- `nationality-population.ts`: current-nationality population counts and shares, harmonised to current 565 municipality boundaries, with province, region and German-speaking Community context.
- `population-origin.ts`: Statbel origin groups and country-of-birth counts/shares, 2000–2026, harmonised to current municipal boundaries with province, region, German-speaking Community and Belgium context.
- `population-movement.ts`: Statbel internal and international migration movements, 1992–2025, harmonised to current municipal boundaries with official region/province/Belgium aggregates and carefully derived German-speaking Community net flows.
- `boundaries.ts`: loads the municipality outlines from `public/data/municipalities.geojson` and projects them.
- `generated/municipalities.json`: names, NIS codes, provinces, regions and centre points of all 565 municipalities (2025).
- `generated/statbel-households-2026.json`: private and collective household counts and household types for all 565 municipalities, plus official province, region and Belgium aggregates (1 January 2026).
- `generated/statbel-population-1992-2026.json`: population by municipality and year, harmonised to current 2025 NIS codes.
- `generated/statbel-population-density-1992-2026.json`: official density per km² and municipal surface area by year for all 565 current municipalities.
- `generated/statbel-adi-2020-2024.json`: Statbel DataLab municipal median equivalent administrative disposable income and administrative poverty risk for 2020–2024, quality flags and higher-level benchmark values.
- `generated/dofi-cgrs-asylum-2016-2025.json`: curated national DVZ application and CGVS decision totals, with separate person-count units and source links.
- `generated/statbel-nationality-acquisitions-1992-2025.json`: Statbel annual municipal acquisitions of Belgian nationality for all 565 current municipality codes, plus reconciled province, region and Belgium totals.
- `generated/statbel-nationality-population-1992-2026.json`: Statbel Belgian/non-Belgian population counts and shares, harmonised to current municipal boundaries for 1992–2026, with province, region, German-speaking Community and Belgium aggregates.
- `generated/statbel-population-origin-2000-2026.json`: Statbel origin groups and country-of-birth splits for 2000–2026, harmonised to current municipal boundaries and reconciled with population and nationality series.
- `generated/statbel-population-movement-1992-2025.json`: annual internal and international movement flows for all 565 current municipalities, with official regional, provincial and national aggregates.
- `scripts/import_statbel_nationality_acquisitions.py`: reproducible Statbel workbook importer and full geographic reconciliation checks (install `requirements-data-import.txt` first).
- `scripts/ingest_statbel_nationality_population.py`: reuses the official 2019/2025 REFNIS crosswalk and cross-checks all 19,775 municipality/year population totals against the existing population series.
- `scripts/import_statbel_population_origin.py`: downloads the official Statbel origin workbook, harmonises 27 years to current municipalities, and validates all 21 source columns, total population and non-Belgian counts.
- `scripts/import_statbel_population_movement.py`: imports 34 annual Statbel movement sheets, harmonises historical municipality codes and validates population continuity, migration-flow identities and geographic aggregates.
- `generated/statbel-fiscal-income-aggregates-2024.json`: directly published Statbel province, region, Belgium and German-speaking Community fiscal-income aggregates, reconciled against municipal totals (income year 2024).
- `generated/statbel-fiscal-income-2024.json`: municipal fiscal-income values for income year 2024.
- `generated/rva-unemployment-2017-2026.json`: annual average counts of job-seeking fully unemployed benefit recipients by municipality.
- `generated/infrabel-station-counts.json`: Infrabel station/stop counts assigned to municipalities.
- `public/data/infrabel-network.json`: simplified active main tracks and operational station/stop coordinates.
- `generated/elections-chamber-2019-2024.json`: official Chamber list votes and shares by current municipality for 2019 and 2024.
- `generated/elections-2024-european-regional.json`: official European and regional parliament list votes and shares for all 565 current municipalities, plus German Community results for 9 municipalities.
- `generated/transit-stop-counts.json`: municipal counts by De Lijn, MIVB/STIB and TEC.
- `public/data/transit-stops.json`: deduplicated GTFS stop locations used by the map overlay.
- `insights.ts`, `datasets.ts`, `layers.ts`: relationship cards, source catalogue and map layers.

Reproducible import scripts:
- `scripts/ingest_statbel_population.py`
- `scripts/ingest_statbel_density.py`
- `scripts/ingest_statbel_income.py`
- `scripts/ingest_statbel_income_aggregates.py`
- `scripts/ingest_statbel_adi.py`
- `scripts/ingest_statbel_households.py`
- `scripts/ingest_rva_unemployment.py`
- `scripts/ingest_infrabel.py`
- `scripts/ingest_elections.py`
- `scripts/ingest_elections_2024.py`
- `scripts/ingest_transit_stops.py`

GitHub Actions downloads official Statbel, RVA, Infrabel and IBZ data, validates municipality coverage and totals where available, then commits processed JSON/GeoJSON. Raw workbooks are not committed. Election results from 581 source municipalities are mapped to the current 565 NIS codes using the official Statbel REFNIS nomenclature and municipal-merger crosswalk. The European 2024 XML contains 12 E5 special voting centres; these are excluded. The regional layer uses Flemish Parliament results for Flanders (300 source municipalities → 285 current), Walloon Parliament results for Wallonia (262 → 261) and Brussels Parliament results for Brussels (19 → 19); German Community Parliament results are additionally shown for its 9 municipalities. No turnout rate is calculated because the municipality XML does not publish a registered-voter denominator. For Chamber results, blank-vote totals are omitted for six facility municipalities where the source does not provide a complete combined total. The RVA figure is an administrative count of benefit recipients registered as jobseekers, not the ILO unemployment rate or all jobseekers. Infrabel operational-point coordinates are indicative and may be off by up to 3 km for large stations. All published numeric indicators and intelligence analyses use validated official datasets. The legacy schematic rail-link module is not used by the interface or by any published score.

## Running locally

```sh
bun install
bun run dev
bun run test
bun run build
```

## Hosting (Cloudflare Workers)

The production application is deployed as the `belgium-data-atlas` Cloudflare Worker at `https://belgium-data-atlas.toonv12.workers.dev`. The default Vite build (`bun run build`) is the Worker-compatible build validated by GitHub Actions. Cloudflare is connected to the private GitHub repository and production deploys from `main`. The separate static Pages build is not used for this deployment.

## Built with

React, TypeScript, TanStack Router, Tailwind CSS and Recharts.

## Municipality boundaries

Boundaries, names and NIS codes are real (2025 list, 565 municipalities). The source is NGI-IGN AdminVector, distributed through Opendatasoft as `georef-belgium-municipality`. The NGI identifies its `ngi-standard-open` licence as CC BY 4.0. Geometry is simplified for display by `scripts/build-boundaries.py`. Attribution: `©NGI-IGN, 2025, licence CC BY 4.0`.
