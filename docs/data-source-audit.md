# Belgium Insight — data source audit

Last checked: 21 December 2026

This document records the first source and reuse review. A source being public does not automatically mean every dataset on its portal has identical terms. Dataset-level metadata must be retained with every imported file.

## Approved source candidates

### 1. Statbel — population and income

Portal: https://statbel.fgov.be/en/open-data  
Reuse statement: Statbel describes its open data as public, non-personal, standardised and reusable, free of charge and without restriction for commercial and non-commercial use. Check the specific dataset page and any third-party credits before each import.

**Population by municipality**
- Official series: Population per municipality on 1 January, 1992–2026.
- Publisher page: https://statbel.fgov.be/en/themes/population/structure-population
- Direct file: https://statbel.fgov.be/sites/default/files/files/documents/bevolking/5.1%20Structuur%20van%20de%20bevolking/Bevolking_per_gemeente.xlsx
- Granularity: municipality; 565 current municipalities in the 2025/2026 sheets.
- Reference date: 1 January of each year. Statbel states results are available six months after the reference period.
- Intended use: real population time series, population growth and map layer.
- Geography: 1992–2018 source sheets use 589 municipalities; 2019–2024 use 581; 2025–2026 use 565. Historical counts are summed to the current 565 municipalities using Statbel's official 2019 and 2025 REFNIS changes. The importer validates all 565 codes and reconciles each year's municipal total exactly to Statbel's Belgium total.

**Population structure**
- Dataset: *Population by place of residence, nationality, marital status, age and sex* (Statbel dataset family `TF_SOC_POP_STRUCT`).
- Official annual source: https://statbel.fgov.be/en/open-data?category=89
- Imported edition: 2026, reference date 1 January 2026. Direct archive: https://statbel.fgov.be/sites/default/files/files/opendata/bevolking%20naar%20woonplaats%2C%20nationaliteit%20burgelijke%20staat%20%2C%20leeftijd%20en%20geslacht/TF_SOC_POP_STRUCT_2026.zip
- Source schema: pipe-delimited UTF-8 TXT, 467,615 records, with municipality NIS code, sex, nationality, civil status, age code and population count. Age codes run from 0 to 100; sex codes are M and F.
- Coverage and reconciliation: all 565 current municipalities are present. After summing all nationality and civil-status categories by age and sex, every municipality total matches the existing Statbel 2026 population series exactly. National total: 11,867,634 residents.
- Median-age method: calculate from the single-year age-frequency distribution. For an even population, take the mean of the two central completed ages; for an odd population, take the central completed age. This is a calculated indicator based on Statbel counts, not a separately published Statbel median-age field.
- Intended use: median age, age structure and demographic composition. The importer fails if municipality coverage or population reconciliation changes; it does not infer municipal values from regional totals.

**Fiscal income**
- Dataset: Fiscal statistics by municipality.
- Latest file identified in this review: income year 2024, published on 19 November 2026. The 2024 workbook was downloaded successfully in GitHub Actions.
- Dataset page: https://statbel.fgov.be/en/themes/households/taxable-income
- Direct file identified: https://statbel.fgov.be/sites/default/files/files/documents/Huishoudens/10.9%20Fiscale%20inkomens/fisc2024_C_NL.xlsx
- Granularity: municipality.
- Important interpretation: this is income subject to personal income tax. Average net taxable income per declaration is not the same as average income per resident or disposable income. The source warns that averages are influenced by outliers; use the median where appropriate and label the metric precisely.
- Geography validation: the imported 2024 workbook matched all 565 current municipality NIS codes in the app's 2025 municipality list (565/565). Aggregate rows were excluded. The 2024 file therefore joins directly to the current map by five-character NIS code; the import script fails rather than guessing if this coverage changes.
- Release lag: Statbel says results are available about two years after the reference period.

**Employment and unemployment**
- Statbel's high-value employment and unemployment datasets cover recent years but should not be assumed to provide municipal values. The employment-rate dataset found in this review covers ages 20–64 and the 2021–2025 period; municipal Census employment characteristics are a 2021 snapshot.
- Decision: do not label a national/regional survey figure as a municipal unemployment rate. For a current municipality-level administrative measure, the app now uses the RVA's UVW-WZ category described below. Regional sources remain useful complements for broader registered-jobseeker data: VDAB Arvastat for Flanders (https://www.vdab.be/trends-en-cijfers/arvastat), Actiris ViewStat for Brussels (https://viewstat.actiris.brussels/?lang=nl), and Forem Stats Emploi for Wallonia (https://www.leforem.be/chiffres-et-analyses/chiffres.html). Keep the source methodology visible and do not splice unlike definitions into one supposedly homogeneous rate.

### 2. RVA — municipal full-unemployment benefit recipients

Source page: https://www.rva.be/statistieken/maandelijkse-cijfers/cijfers-volgens-statuut-gemeente-arrondissement-en-provincie  
Workbook: https://www.rva.be/sites/default/files/assets/statistiques/113/CCI_Commune_Statut_UP_NL.xls  
Reuse: the RVA permits free reuse for private, association, scientific and commercial purposes, provided the RVA source and update date are cited.

**What the measure means**
- Workbook title: "Volledige werkloosheid per gemeente en statuut"; unit: physical units, annual average.
- Selected field: UVW-WZ — uitkeringsgerechtigde volledig werklozen who are registered as jobseekers.
- This is an administrative count of benefit recipients, not the ILO unemployment rate and not all people seeking work. It excludes jobseekers who do not receive these benefits and should not be described as a percentage of the labour force.
- The workbook also contains UVW-NWZ (non-jobseekers) and their combined total; these are retained in the processed file for context.
- Coverage: annual averages 2017–2026. The 2026 workbook is updated through October 2026, so that year is year-to-date, not a completed full-year average.
- Important break: unemployment-benefit reform in 2026 affects eligibility and the composition of the UVW-WZ population. Interpret comparisons between 2026 and earlier years with care.
- Geography: the RVA workbook has municipality names but no NIS codes. Names are matched to current municipality codes using Statbel's 2025 bilingual REFNIS file (Dutch/German names preferred, unambiguous French aliases as fallback). All 565 municipalities match in every year.
- Suppression: source values shown as "<10" are stored as null and flagged; no values are imputed.

### 3. Infrabel — railway infrastructure

Portal: https://opendata.infrabel.be/

Reuse: Infrabel states that its published datasets use the CC0 Universal open licence. Reuse, modification and redistribution are permitted, including commercial reuse. Source acknowledgement is appreciated. Data are supplied “as is”.

**Operational points**
- Dataset identifier: `operationele-punten-van-het-netwerk`
- Dataset page: https://opendata.infrabel.be/explore/dataset/operationele-punten-van-het-netwerk/information/
- Export formats include GeoJSON, CSV and JSON.
- Imported filter: 425 `Station` and 325 `Stop in open track` points (750 total); yards, junctions and other operational classes are excluded.
- Municipality counts are calculated by point-in-polygon against the current 2025 municipal boundaries. All 750 points were assigned; the assignment is indicative because Infrabel warns that large-station coordinates can be off by up to 3 km.

**Railway line geometry**
- Dataset identifier: `geosporen` (main tracks).
- Dataset page: https://opendata.infrabel.be/explore/dataset/geosporen/information/
- Imported filter: active main tracks only. The source has 995 features (952 in operation, 43 out of service); 951 active line geometries are retained after excluding one point geometry.
- The linework is clipped to the union of Belgian municipal boundaries and simplified for a responsive overview map. It is not intended for engineering or platform-level positioning.
- Source update dates in the current import: main tracks 15 June 2026; operational points 18 October 2026.

### Source review: Federal Public Service Home Affairs — election results

Portal: https://verkiezingsresultaten.belgium.be/nl/information  
API documentation: https://api.electionresults.belgium.be/swagger/index.html

Reuse: the API page states that, to the extent possible under law, the publisher has waived copyright and related rights in the election results. Preserve source, election, date, level and extraction metadata regardless.

Formats: official results can be downloaded as CSV, XML and JSON.

Coverage and limitations:
- The portal covers European, federal and regional elections.
- Results for elections from 2004 onward include preference votes.
- Before 2014, results were only published at canton level; municipal-level historical data are therefore not available for all elections.
- Municipal elections after 2001 are handled by the regions/communities, so use the relevant regional official portals for those elections.
- Validated imports: 2019/2024 Chamber results and 2024 European, Flemish, Walloon and Brussels Parliament results. The 2024 German-speaking Community Parliament results are retained as an additional profile result for 9 municipalities. Source XML structure, municipal coverage and list-vote totals have been validated.

### 5. Belgian Mobility Open Data Portal — GTFS stop locations

Portal: https://data.belgianmobility.io/

Terms: https://data.belgianmobility.io/en/terms.html

API documentation: https://docs.mobilitydata.be/

Feeds: De Lijn (`delijn`), MIVB/STIB (`stibmivb`) and TEC (`tec`) through the GTFS Static API:
`https://opendata-discovery-gtfs-static.api.production.belgianmobility.io/api/gtfs/feed/{operator}/static`.

Licence: Creative Commons Attribution 4.0 International (CC BY 4.0); each public transport operator remains the licensor and the portal is the technical distributor. Attribution follows the required format `Source: [PTO Name] – Open Data – [Date of dataset update]`. The importer uses the feed version or HTTP Last-Modified date where available, and otherwise records the retrieval date.

- Importer: `scripts/ingest_transit_stops.py`.
- The public GTFS static feeds are described by the portal as updated daily; this app does **not** ingest them daily. Its repository workflow is a manual `workflow_dispatch`, so the published snapshot can become stale until the workflow is run. No timetable or real-time feed is imported.
- Map data: `public/data/transit-stops.json`; municipal counts: `src/data/generated/transit-stop-counts.json`.
- Only `stops.txt` is read. Stop/platform locations (GTFS `location_type=0`) and parent stations without child platforms (`location_type=1`) are retained. Parent stations with child platforms, entrances, generic nodes, boarding areas and out-of-Belgium locations are excluded.
- Coordinates are assigned to the 565 current municipality polygons using point-in-polygon. Unassigned or ambiguous boundary points are counted separately. Identical coordinates within an operator are combined for map rendering; municipality counts retain the original selected stop rows.
- Scope is deliberately limited to stop locations. No routes, trips, `stop_times.txt`, calendars, timetables, journey planning or accessibility calculations are imported.
- Latest validation: 66,999 selected source stop rows, combined into 66,888 unique map locations. 66,408 source stop rows were assigned to municipality polygons and 591 were unassigned/ambiguous; all 565 municipalities have at least one assigned stop.
- Selected stop rows by operator: De Lijn 33,679; MIVB/STIB 2,442; TEC 30,878.
- Stop points are indicative GTFS locations, not platform-level precision or a measure of service frequency.

## Existing municipality boundaries — licence review completed

The current app uses the 2025 NGI-IGN AdminVector municipal-boundary product, distributed through Opendatasoft's `georef-belgium-municipality` export and simplified by `scripts/build-boundaries.py`. NGI's official open-data policy confirms that its Open Data products are reusable under CC BY 4.0, including commercial reuse, provided NGI is credited, the licence is linked and modifications are indicated.

Official licence evidence: https://ngi.be/faq-open-data-nl/ and https://ngi.be/beleid-rond-openheid-en-hergebruik-van-geografische-gegevens-van-het-ngi/.

The repository's attribution `©NGI-IGN, 2025, licence CC BY 4.0` is consistent with the NGI's required attribution format. The earlier unresolved-licence warning is superseded. The boundary source remains NGI-IGN; Opendatasoft is the distributor, not the data licensor.

## Implementation rules

1. No fabricated or estimated values may be presented as official statistics.
2. Keep raw source files separate from processed files. Processed data should be reproducible from scripts committed to this repository.
3. Every processed dataset must carry: publisher, dataset title/identifier, source URL, licence, reference period, geographic level, retrieval date, source update date (if available), and transformation notes.
4. Use NIS codes as municipality keys. Keep them as strings to preserve leading zeroes.
5. Handle municipality mergers and code changes explicitly. A municipality's current boundary must not be used to imply that historical figures refer to the same geography.
6. Store static processed JSON/GeoJSON in the repository or release artefacts. The public website must not depend on paid APIs, API keys, a database or live third-party requests.
7. Display metric definitions, reference years and source attribution in the UI.
8. Keep indicators unavailable where the source does not support the required geographic level or period.

## First implementation order

1. Statbel population per municipality (1992–2026): first real time series and choropleth.
2. Statbel fiscal statistics by municipality (income year 2024): imported as the official wealth index.
3. RVA municipal UVW-WZ annual averages (2017–2026): imported as a precisely labelled administrative count, not an unemployment rate.
4. Infrabel main tracks and operational points: imported as the real map overlay and municipal point counts.
5. Official 2024 European and regional election results: validated and integrated from the IBZ XML exports; all 565 current municipalities are covered.
6. Belgian Mobility GTFS stop locations: De Lijn, MIVB/STIB and TEC, imported as a static stops-only map layer.
7. Broader employment and registered-jobseeker indicators: evaluate VDAB, Actiris and Forem as separate sources; do not force a false single national series.

## Ingestion status

**Statbel population 1992–2026 is imported and validated.** GitHub Actions downloaded the official 1,197,540-byte workbook and generated `src/data/generated/statbel-population-1992-2026.json` (369,858 bytes). The reproducible importer is `scripts/ingest_statbel_population.py`; the raw workbook is not committed. It maps all historical municipal codes to the current 565 municipalities using Statbel's official 2019 and 2025 REFNIS changes. Every year has 565/565 municipalities and the sum of municipal populations reconciles exactly to the official Belgium total. No values were estimated or interpolated.

**Statbel fiscal income 2024 is imported and validated.** GitHub Actions downloaded the official 398,829-byte workbook, inspected its sheets and metadata, matched 565 of 565 current municipality NIS codes, and generated `src/data/generated/statbel-fiscal-income-2024.json` (196,191 bytes). The reproducible importer is `scripts/ingest_statbel_income.py`; the raw workbook is not committed. The UI uses Statbel's official wealth index (Belgium = 100) and labels the reference year and source. No values were estimated or interpolated.

**RVA municipal UVW-WZ 2017–2026 is imported and validated.** GitHub Actions downloaded the official 1,437,696-byte RVA workbook and the 146,190-byte Statbel REFNIS workbook, matched 565/565 municipalities in each of 10 years, and generated `src/data/generated/rva-unemployment-2017-2026.json` (276,312 bytes). The importer is `scripts/ingest_rva_unemployment.py`. The RVA workbook contains annual averages, not a monthly time series; 2026 is updated through October. Source-suppressed values are stored as null and flagged. The UI labels the indicator as RVA-UVW-WZ and explicitly states that it is not an unemployment rate.

**Infrabel main tracks and operational points are imported and validated.** GitHub Actions downloaded the CC0 GeoJSON exports, retained 951 active main-track geometries and 750 operational station/stop points, clipped and simplified the track geometry, and generated `public/data/infrabel-network.json` (400,076 bytes) plus `src/data/generated/infrabel-station-counts.json` (22,697 bytes). The importer is `scripts/ingest_infrabel.py`. All 750 points were assigned to one of the current 565 municipalities using point-in-polygon; the source's positional caveat is shown in the UI.

**Belgian Mobility GTFS stop locations are imported and validated.** The importer downloads the static feeds for De Lijn, MIVB/STIB and TEC, reads only `stops.txt`, assigns stop points to current municipality polygons and generates `public/data/transit-stops.json` plus `src/data/generated/transit-stop-counts.json`. It intentionally excludes timetables, trips, routes and journey-planning data. Attribution is CC BY 4.0 and includes each operator and retrieval date.

**NGI-IGN municipal boundaries 2025 are imported and validated.** The current map uses all 565 municipality geometries from NGI-IGN AdminVector, distributed through Opendatasoft's `georef-belgium-municipality` export and simplified by `scripts/build-boundaries.py`. The source's `ngi-standard-open` licence is covered by NGI's CC BY 4.0 open-data policy. The map displays the required attribution: `©NGI-IGN, 2025, licence CC BY 4.0`.

### 4. Federal, European and regional election results

- Official open-data portal: https://verkiezingsresultaten.belgium.be/nl/open-data
- Imported source files: `2019_Chamber.xml`, `2024_Chamber.xml`, `2024_ParlementEurope.xml`, `2024_ParlementFlanders.xml`, `2024_ParlementWallonia.xml`, `2024_ParlementBrussels.xml` and `2024_ParlementGermanRegion.xml`.
- The election portal's API documentation states that IBZ has waived copyright and related rights to the official election results to the extent possible under law (public-domain dedication): https://api.electionresults.belgium.be/
- The 2019 XML contains 581 municipality result levels. The 2024 XML contains 592 municipality-labelled levels; 11 `E5` special voting centres are excluded, leaving 581 municipalities.
- The election XML does not include NIS codes. Municipality names are matched to Statbel's REFNIS nomenclature valid on each election date. The 581 source municipality codes are then mapped to the current 565 NIS codes using Statbel's official merger table: https://statbel.fgov.be/nl/over-statbel/methodologie/classificaties/geografie
- The importer validates complete coverage of all 565 current municipalities for both years. Votes from municipalities merged in 2024/2025 are summed before party/list shares are calculated.
- Six facility municipalities contain list votes for both language electoral colleges. The XML's declared valid/blank totals do not reconcile with the combined list votes in those municipalities. The importer uses the sum of all list votes as the share denominator and leaves blank-vote totals null for those six municipalities.
- The municipality XML does not publish a registered-voter denominator, so turnout is not calculated.
- Chamber importer: `scripts/ingest_elections.py`; processed file: `src/data/generated/elections-chamber-2019-2024.json`.
- 2024 European/regional importer: `scripts/ingest_elections_2024.py`; processed file: `src/data/generated/elections-2024-european-regional.json`.
- European 2024 XML: 593 municipality nodes, of which 12 E5 special voting centres are excluded; 581 source municipalities map to all 565 current municipalities. All declared valid-vote totals reconcile with the sum of list votes.
- Regional XML coverage: 300 Flemish source municipalities map to 285 current municipalities; 262 Walloon source municipalities map to 261 current municipalities; 19 Brussels municipalities map to 19 current municipalities. The regional layer covers all 565 current municipalities without overlap.
- The Flemish Parliament XML also contains 19 Brussels municipalities; these are excluded from the Flemish layer and represented by Brussels Parliament results. The German-speaking Community Parliament export covers 9 municipalities and is retained as an additional profile result; the regional layer uses Walloon Parliament results for Walloon municipalities.
- 2024 European XML: 593 municipality nodes, of which 12 E5 special voting centres are excluded; 581 source municipalities map to all 565 current municipalities. All declared valid-vote totals reconcile with the sum of list votes.
- 2024 regional XML coverage: 300 Flemish source municipalities → 285 current municipalities; 262 Walloon source municipalities → 261 current municipalities; 19 Brussels municipalities → 19 current municipalities. The regional layers cover all 565 current municipalities without overlap. The Flemish XML also contains Brussels results, which are excluded from the Flemish layer and represented by Brussels Parliament results instead.
- German-speaking Community Parliament results cover 9 municipalities and are shown as an additional profile result; the regional map layer uses Walloon Parliament results for Walloon municipalities.

### 6. Census 2021 labour-market position

- Official Statbel source: https://statbel.fgov.be/nl/themas/census/arbeidsmarkt/situatie-op-de-arbeidsmarkt-werkgelegenheid-en-werkloosheid
- Imported workbook: `T01_CAS_AGE_BE_NL.XLSX`, sheets for the population aged 15–64 and 20–64 in 2021.
- The workbook provides municipality-level counts by labour-market position and sex. The importer uses the `Totaal` rows and aggregates counts before calculating rates.
- Employment rate (20–64) = employed population aged 20–64 / total population aged 20–64.
- Unemployment rate (15–64) = unemployed population aged 15–64 / active population aged 15–64.
- Activity rate (15–64 and 20–64) is also retained in the processed data for later use.
- The 581 municipality codes valid on 1 January 2021 are mapped to the current 565 municipality codes using the official Statbel REFNIS workbook and municipal-merger crosswalk.
- Licence: Statbel Open Data, free reuse for commercial and non-commercial purposes; source attribution is recommended.
- Reference: population snapshot 1 January 2021; labour-market position for the last week of 2020.
- Caveat: Census 2021 is based on linked administrative registers and is not the Labour Force Survey (EAK). Its methodology differs from EAK and from the 2011 Census. Treat it as a 2021 municipal snapshot, not as an annual time series.
- Importer: `scripts/ingest_census_employment.py`; processed file: `src/data/generated/census-labour-market-2021.json`.

The remaining source candidate is a harmonised, machine-readable monthly series for broader registered jobseekers; VDAB, Actiris and Le Forem have been reviewed separately, but their different definitions and interactive export paths are not yet safe to combine. The 2024 European and regional election datasets, Belgian public-transport stop locations and Statbel municipal density series are now validated and integrated. The synthetic rail-access score and demo correlations are no longer presented.


## Source-licence verification update — 21 December 2026

The following current official terms were checked during the integrated audit:

- **Statbel:** its published general terms specify CC BY 4.0 for Statbel-owned data, including commercial reuse, with source credit, a link to the licence and an indication of changes. Dataset-level third-party rights remain an exception and must still be checked. https://statbel.fgov.be/en/cc-40
- **NGI-IGN:** NGI confirms CC BY 4.0 for products in its Open Data collection, requiring credit, a licence link and an indication of modifications. https://ngi.be/faq-open-data-nl/
- **Infrabel:** its open-data portal confirms CC0 for datasets published there; source acknowledgement is appreciated. https://opendata.infrabel.be/pages/license/
- **Belgian Mobility:** the terms effective 1 January 2026 specify CC BY 4.0 unless a dataset states otherwise; the operator remains the licensor and attribution must identify the operator and dataset update date. https://data.belgianmobility.io/en/terms.html

The catalogue's compact source labels now link to the relevant official publisher portal. Individual dataset records continue to link directly to their dataset-specific source page or download. The manual refresh schedule for this repository's transit snapshot is intentionally distinguished from the portal's daily GTFS feed update frequency.

**Remaining provenance limitation:** the catalogue does not yet expose a per-dataset retrieval timestamp and source-update timestamp as structured fields. These must not be inferred from the reference period or from the date this document was reviewed. For datasets where the importer or source record does not preserve those timestamps, this remains a documented provenance gap rather than a claim that the timestamp was verified.


### Additional publisher reuse checks — 21 December 2026

- **RVA:** the official reuse conditions allow reuse of website information for private, association, scientific and commercial purposes, subject to RVA intellectual-property rights; users must cite the source and date. The page explicitly says special restrictions apply where indicated and downloadable multimedia may require prior approval. The imported municipal workbook is statistical information; retain the workbook's own source and update date. https://www.rva.be/voorwaarden-voor-het-hergebruik
- **Eurostat:** statistical data and metadata may be reused commercially or non-commercially with source acknowledgement. Individual notices and third-party material can impose exceptions; cite the dataset DOI/datacode and access date. https://ec.europa.eu/eurostat/help/copyright-notice
- **Federal Police:** the official statistics portal requests attribution to the Federal Police's Directorate of Police Information and ICT and provides methodology and geographic coverage. A separate blanket open-data licence for the Safety Monitor report was not identified in this review; retain the official report link and attribution, and do not claim a CC licence. https://www.politie.be/statistieken/nl
- **IBZ election results:** the official portal provides the results as open data in CSV, XML and JSON. The existing source review records the API's public-domain dedication/waiver to the extent legally possible. Preserve election, date, level, publisher and extraction metadata. https://verkiezingsresultaten.belgium.be/nl/information
- **DVZ / CGRS:** the official figures portal and reports are publicly accessible, but this review did not identify a separate open-data licence for the PDF asylum tables. Continue to retain the official publication links and source attribution; only curated aggregate counts are redistributed. https://www.cgrs.be/en/figures and https://dofi.ibz.be/nl/figures/access-and-stay/rapporten

These findings distinguish permission to consult a public report from a blanket licence to redistribute it. For Federal Police and asylum reports, no open licence is asserted. For every publisher, dataset-specific notices and third-party rights override general portal terms.


## Transit operator-specific licence and attribution review — 21 December 2026

The Belgian Mobility portal's terms effective 1 January 2026 provide CC BY 4.0 as the default for public datasets unless an operator or dataset states otherwise. Each public transport operator remains the licensor; the portal is the technical distributor. The app imports only stop locations from the static GTFS feeds, not routes, trips, calendars, stop times or real-time data.

- **De Lijn:** its Open Data portal publishes a separate *Licentie Gratis Hergebruik*. It permits reuse, publication, adaptation and commercial exploitation, with attribution specified by the licensor (normally `bron: De Lijn`). The app now displays De Lijn's name and the feed's own update date. [Licence PDF](https://portal.delijn.be/content/Licentie%20voor%20gratis%20hergebruik%20_opendata%20portaal_2024.pdf).
- **MIVB/STIB:** the operator's separately published open-data terms (last updated 29 December 2017) permit reuse and redistribution through public products/services/apps, including commercial use, but prohibit selling the data itself and prohibit sublicensing. They require source and last-update-date attribution and say public passenger-information products should use the most recent information. The current app displays the source and feed update date, uses only stop locations (not timetable information), and does not sell the data or offer a raw-feed download. The 2026 Belgian Mobility default CC BY 4.0 terms and the older STIB-specific terms coexist publicly; this review does not assume the newer general terms silently supersede the operator's specific terms. [STIB terms PDF](https://data.stib-mivb.be/terms/terms-and-conditions.pdf).
- **LETEC (TEC):** the 2026 Belgian Mobility terms identify LETEC as the licensor and apply CC BY 4.0 unless a dataset states otherwise. No separate current GTFS licence was identified in this review. The app displays LETEC/TEC attribution and the feed update date. [Portal terms](https://data.belgianmobility.io/en/terms.html).

The current imported feed versions record update dates De Lijn **20 December 2026**, MIVB/STIB **7 December 2026**, and LETEC/TEC **15 December 2026**; the common snapshot retrieval time is **21 December 2026**. These dates are source metadata, not inferred from the repository commit date. The map legend and municipal detail panel now show operator-specific attribution and link to the relevant licence/terms. The importer also writes these operator records into the lightweight generated count metadata so future snapshots keep the attribution current.

**Caveat:** the STIB-specific terms are older than the Belgian Mobility portal's 2026 terms. The implementation follows the more specific operator conditions where they are stricter and avoids selling or sublicensing the feed. A formal confirmation from STIB that the 2026 portal terms supersede or supplement its 2017 terms would remove the remaining legal ambiguity.


## Structured source timestamps in the dataset catalogue — 21 December 2026

The catalogue type now supports optional `retrievedAt`, `sourceUpdatedAt` and `sourceUpdateDetails` fields (PR [#54](https://github.com/toonvincke/belgium-data-atlas/pull/54), merged to `main` as `8f9f570`). The Belgian Mobility stop snapshot records its exact retrieval time on 21 December 2026 and the three operator-specific feed update dates (De Lijn 20 December, MIVB/STIB 7 December, LETEC/TEC 15 December). Infrabel operational points and main tracks retain their published source update dates (18 October and 15 June 2026). These fields are optional by design: unknown source dates are left empty, not inferred from a reference period or Git commit. The remaining dataset-specific URL audit is tracked in `INTEGRATED_STATISTICS_AUDIT.md`.


## Statbel — active VAT-registered enterprises (2025 snapshot)

- Source page: https://statbel.fgov.be/en/themes/enterprises/vat-registered-businesses/vat-registered-enterprises
- be.STAT view: https://bestat.statbel.fgov.be/bestat/crosstable.xhtml?view=6eb9510f-4607-49a9-a5bf-5b9be683ed52
- Reference date: 31 December 2025; source publication timestamp 19 October 2026.
- Statistical unit: active VAT-registered units by registered head-office location, not branch or workplace locations. The source uses NACE-BEL 2025.
- Reuse: Statbel Open Data terms permit free commercial and non-commercial reuse, subject to attribution and any dataset-specific notices. Licence information is retained in the dataset catalogue and generated metadata.
- The 2025 observation is a one-off snapshot; the separate historical annual municipal VAT series remains deferred.


## Automated source URL audit — 21 December 2026

The integrated audit workflow (run [50855440289](https://github.com/toonvincke/belgium-data-atlas/actions/runs/50855440289)) checked all 41 distinct `sourceUrl` values across 42 catalogue records:

- **30 HTML source pages** returned successfully.
- **10 direct source files** were verified using the matching importer user agents and expected file signatures (Office Open XML, PDF, etc.). This avoids false negatives from generic browser user agents that receive an anti-bot interstitial.
- **1 source limitation:** the Police Safety Monitor 2024 page returned HTTP 403 and a publisher maintenance notice. Keep the official URL; recheck after the announced maintenance window. This is not evidence that the underlying dataset has been withdrawn.

The indicator metadata audit covered 32 unique indicators. All have labels, units, definitions, source tags and reference years. The unemployment series explicitly labels 2026 as partial through October. Percentage descriptions were clarified to state their denominators. The separate visual production route/accessibility audit remains outstanding.


## Statbel — cadastral land occupancy and area by municipality

- Official theme: https://statbel.fgov.be/nl/themas/bouwen-wonen/bodembezetting-volgens-het-kadasterregister
- Municipal workbook: https://statbel.fgov.be/sites/default/files/files/documents/Bouwen%20%26%20wonen/2.6%20Bodembezetting%20volgens%20het%20Kadasterregister/Bodembezetting%20volgens%20het%20Kadaster%20opp%20per%20gemeente.xlsx
- Province comparator: be.STAT view `a9d38c56-1d35-4d18-b1cc-00a43b17dfe7`; region comparator: `98d704f1-0a0a-40ee-8945-dd5453eddd7c`. The first be.STAT view is province-level, not municipal; the workbook supplies the municipal rows.
- Source update date: 18 November 2026 (be.STAT publication metadata); imported 22 December 2026.
- Coverage: 565 current REFNIS municipalities × 31 categories = 17,515 rows. Source years 1983–2026; 1992 and 2006 are absent. The generated product file intentionally includes the comparable 2018–2026 series only.
- Measures: parcel count, taxable area (ha), non-taxable area (ha), total area (ha), and total-area share (‰). Blank source values remain null.
- Validation: 565/565 municipality codes; exactly 31 categories per municipality; 19,645 complete arithmetic checks passed, with 695 subtotal checks skipped only where source components are blank; zero arithmetic failures. All 65 numeric 2026 province/region comparisons reconcile within 0.001 ha (maximum absolute difference 0.0005 ha).
- Methodology: total administrative area through 2017 uses the historical cadastral register; from 2018 it uses CADGIS. From 2018, the coastal strip between the sea wall and low-water line is included in non-cadastral area for ten coastal municipalities.
- Interpretation: this is an administrative cadastral classification, not satellite-derived land cover or a direct building-footprint measure. Do not mix it with the separate cadastral-income workbook.
- Reuse: Statbel Open Data terms permit free commercial and non-commercial reuse with attribution and notice of modifications.
- Presentation: municipality profile context and province/region/Belgium comparisons; no new map layer. German-speaking Community totals are derived transparently from its nine municipalities.


## Source URL audit exceptions — 23 December 2026

The refreshed automated audit checked 42 distinct source URLs across 43 catalogue records. It verified 30 source pages and 10 direct files, and identified two items requiring manual interpretation:

- **Statbel cadastral land-area workbook** (`statbel-cadastral-land-area`): the generic audit user agent received HTTP 200 with a human-verification HTML page instead of the XLSX. The production importer uses `Belgium-Data-Atlas-Statbel-Importer/1.0`; the audit now uses that same importer user agent for this dataset so it can validate the actual XLSX signature rather than misclassifying the CAPTCHA response.
- **Federal Police Safety Monitor 2024** (`federal-police-safety-monitor-2024`): the official page returned HTTP 403 and an explicit scheduled-maintenance notice in Dutch, French, English and German. The URL remains the official source and the dataset is already imported; this is a temporary publisher availability limitation, not evidence that the source has been withdrawn. Recheck after the maintenance window.
