# Belgium Insight — statistics expansion plan

## Non-negotiable product rules

1. Do not add new map layers as part of this expansion. Keep the existing map-layer catalogue, map controls, and fill-layer behaviour unchanged.
2. New indicators are presented in the existing municipality profile, grouped into a small number of clear profile sections. They do not automatically become selectable map layers.
3. Complete one coherent theme at a time. Do not interleave isolated indicators from unrelated themes.
4. Every displayed datapoint must carry its own plain-language explanation, source, reference period, unit, calculation/denominator where relevant, and limitations. Missing or suppressed values must remain missing; never infer or impute them silently.
5. Distinguish municipal, provincial, regional and national data. Never present a regional value as if it were a municipal value.
6. Distinguish administrative counts from survey/ILO definitions and snapshots from annual time series.

## Profile information contract

Every profile statistic must expose:
- label and short label;
- value and unit;
- reference period (including the precise date where applicable);
- publisher and direct source URL;
- a plain-language definition;
- calculation and denominator for rates/indices;
- data geography;
- update frequency or snapshot status;
- caveats, comparability notes and suppression rules.

The municipality profile should group related statistics into collapsible, clearly named sections. A compact value card may show the value and period; its explanation must be directly accessible from that card (not hidden in a generic page-level footnote).

## Implementation sequence

### 0. Foundation and quality controls
- Preserve the existing map-layer catalogue; no new `LayerId` values or map-layer UI.
- Separate profile-only statistics from map-fill indicators in the data model.
- Add a reusable, typed metadata contract for definitions, sources, periods, units, formulas, geography and caveats.
- Add tests that reject profile indicators with missing explanatory metadata and verify that the map-layer catalogue is unchanged.

### 1. Demografie en huishoudens
Complete this theme before moving on:
- Keep existing population, population density and median age.
- Add age composition from Statbel's municipal population-by-age data (e.g. under 18, 18–64, 65+, 80+ and the grey-pressure ratio), with exact denominators.
- Add household totals, average household size and household types (single-person households, couples with/without children, single-parent households and other household types) from Statbel.
- Prefer current annual municipal population/household registers. Census 2021 household characteristics may be added only as a clearly labelled 2021 snapshot, not mixed into current annual values.
- Validate totals against Statbel's published municipal aggregates and document private versus collective household coverage.

### 2. Welvaart en inkomen
Complete as one theme:
- Median administrative equivalised disposable income.
- Administrative risk of poverty.
- Income inequality where a robust municipal series is published.
- Retain taxable-income indicators only with clear labels; do not conflate taxable income, gross salary and disposable household income.
- Document Statbel's methodological limitations, including unavailable income components and municipal suppression/reliability warnings.

### 3. Werk en arbeidsmarkt
Complete as one theme:
- Employment rate, ILO unemployment rate and activity rate where the geography supports them.
- Census 2021 municipal employment/unemployment/activity rates as a labelled snapshot.
- RVA/VDAB/Actiris/Forem administrative counts and vacancies only with explicit agency definitions and geography.
- Never combine administrative jobseeker counts with ILO unemployment rates in one unlabeled series.

### 4. Huisvesting en vastgoed
- Median property prices by dwelling type and transaction count, with reference quarter/year.
- Separate sale prices from rental prices and distinguish property types.
- Use only geographic levels actually published by the source.

### 5. Onderwijs
- Highest completed education level and selected broad categories.
- Census 2021 municipal snapshot; label reference year and population denominator.

### 6. Mobiliteit en verkeersveiligheid
- Road accidents and casualties, with counts and population/road-length rates clearly distinguished.
- Keep existing rail and public-transport stop information; no new map layers.

### 7. Final review
- Review every profile card and its explanation.
- Validate source URLs, dates, units, denominators, municipality coverage and missing-value handling.
- Run automated tests and production build.
- Confirm the map-layer IDs, controls and interaction behaviour have not changed.

## Source starting points

- Statbel population structure: https://statbel.fgov.be/nl/themas/bevolking/structuur-van-de-bevolking
- Statbel households: https://statbel.fgov.be/nl/themas/bevolking/structuur-van-de-bevolking/huishoudens
- Statbel administrative disposable income: https://statbel.fgov.be/nl/themas/datalab/administrative-disposable-income
- Statbel Census 2021: https://statbel.fgov.be/nl/themas/census/wat_is_dat
- VDAB Arvastat: https://www.vdab.be/trends-en-cijfers/arvastat
- Actiris ViewStat: https://viewstat.actiris.brussels/?lang=nl
- Le Forem statistics: https://www.leforem.be/chiffres-et-analyses/chiffres.html
- Statbel property prices: https://statbel.fgov.be/nl/themas/bouwen-wonen/vastgoedprijzen
- Statbel road accidents: https://statbel.fgov.be/nl/themas/mobiliteit/verkeer/verkeersongevallen
