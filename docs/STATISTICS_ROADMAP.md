# Statistics implementation roadmap

## Mandatory geographic coverage standard

Every statistical category added to Belgium Insight must be assessed at all relevant Belgian geographic levels:

1. **Gemeente** — the current 565 municipalities, where the source supports this level.
2. **Provincie** — where the source supports it or a defensible aggregation can be made.
3. **Gewest** — Vlaams Gewest, Waals Gewest and Brussels Hoofdstedelijk Gewest.
4. **Gemeenschap** — Vlaamse Gemeenschap, Franse Gemeenschap and Duitstalige Gemeenschap, only where the source's statistical definition and geographic coverage support a meaningful figure.
5. **België** — national context and reconciliation totals.

Regional and community-level context is a required part of every category, not an optional later enhancement. The municipality profile and comparison interface should make the appropriate aggregate figures available alongside municipal values, without creating new map layers unless separately requested.

### Aggregation and quality rules

- Prefer official aggregate figures published directly by Statbel or the responsible public authority.
- Where official aggregates are not published, calculate them only from compatible underlying records and an authoritative geographic crosswalk.
- Never assume that Gewest and Gemeenschap are interchangeable. They are different institutional/geographic concepts.
- In particular, do not assign all Brussels residents to one community. Brussels has a bilingual institutional context; community statistics must follow the source's own definition (for example, institution/education system, language regime or service provider) and must be labelled accordingly.
- Do not derive a regional or community percentage by averaging municipal percentages. Recalculate rates from the correctly aggregated numerator and denominator.
- Do not sum overlapping or nested categories (for example, 80+ is included in 65+).
- Preserve the source's reference date/year, population universe, exclusions, units, denominator and methodology at every aggregation level.
- Where a meaningful community-level figure cannot be produced, state why and show the closest valid official aggregate instead. Never manufacture a proxy and label it as a community statistic.
- Reconcile regional totals to the national total where categories are mutually exclusive and exhaustive. Document any residuals, exclusions or coverage differences.
- Every displayed aggregate needs a plain-language explanation, source link, reference period and a clear label identifying whether it is directly published or calculated.

## Implementation order — five new statistics domains

The five domains below are implemented strictly one at a time. A domain is not complete until official sources, reproducible import, geographic coverage, aggregation logic, UI integration, documentation, tests and Worker-compatible production build are validated and its pull request is merged. Do not begin the next domain while the previous one remains incomplete.

1. **Economie en welvaart** — GitHub issue #16 (complete; domain 1/5)
   - Fiscal income, income distribution and official prosperity indicators.
   - Employment, ILO unemployment and activity rates only where the source supports robust geographic publication.
   - Keep administrative counts such as RVA UVW-WZ distinct from survey-based unemployment rates.
   - Wages, poverty/inequality and business dynamics only where official definitions, coverage and statistical reliability support publication.
2. **Onderwijs** — GitHub issue #18 (complete; domain 2/5)
   - Educational attainment, enrolment, participation, early school leaving and institution/capacity indicators.
   - Distinguish learner residence from institution location and respect the different Community education systems.
3. **Criminaliteit en veiligheid** — GitHub issue #19 (complete; domain 3/5)
   - Registered crime by broad category and time, road safety, and carefully selected justice/safety indicators.
   - Distinguish recorded offences, victimisation, suspects, prosecutions and convictions; document police-zone geography and reporting effects.
4. **Migratie en asiel** — GitHub issue #20 (active; domain 4/5)
   - Immigration/emigration, foreign population, nationality acquisitions, asylum applications/decisions/statuses and reception indicators.
   - Distinguish stocks from flows and nationality, country of birth, migration background and residence status.
5. **Wonen en vastgoed** — GitHub issue #21 (queued; domain 5/5)
   - Housing stock/types/tenure, robust transaction prices, rental indicators, building permits, new construction, social housing and housing quality.
   - Distinguish medians, means, asking prices and price indices; aggregate transaction data with correct weighting.

After these five domains, perform an integrated quality audit across definitions, source licences, reference periods, geographic crosswalks, aggregation formulas, profile explanations, catalogue metadata and production build. Do not add map layers as a side effect of profile or comparison statistics.

## Release and validation policy

- Implement each category in a focused GitHub pull request and keep the roadmap updated.
- Run automated tests and production builds before treating a category as complete.
- Add tests for municipality coverage, regional/community aggregation, national reconciliation, denominator correctness and missing/duplicate geographic assignments.
- Do not mark a dataset validated or publish a release while its source schema, coverage or totals remain unverified.
- Do not add map layers as a side effect of adding profile or comparison statistics.
- Prefer the existing GitHub, CI and Cloudflare infrastructure. Use Lovable only if a required operation cannot be completed through the existing workflow.

## Current status (20 December 2026)

- Demographic age structure: implemented for all 565 municipalities, with province, region and Belgium context. The source does not support a valid Community breakdown; Brussels is not assigned to a Community.
- Household data: Statbel 1 January 2026 workbook imported for all 565 current municipalities. Private/collective totals and all seven private household types are validated against official provincial, regional and national aggregates. Community figures are not published because the source has no Community classification.
- ADI income and poverty: Statbel 2020–2024 municipal median equivalent disposable income and administrative poverty risk imported for 564 municipality records per year. Four records per year are suppressed under Statbel's >15% quality rule; 4–5 records per year carry a 10–15% warning. Herstappe is combined with Tongeren-Borgloon. Province, region, Belgium and German-speaking Community values are labelled as benchmarks only; official higher-level poverty figures remain SILC. No new map layers were added.
- Geographic coverage: age structure and households now have validated municipal, provincial, regional and national figures. Their Statbel sources do not publish valid Community-level household/age classifications, so no Community values are inferred. The same coverage assessment remains mandatory for each subsequent category.


### Domain hand-off and active work — 20 December 2026

- Economy and prosperity (#16), Education (#18), and Crime and public safety (#19) are complete and merged. The crime/safety delivery includes road safety and the 2024 Safety Monitor; recorded-offence data remain outside scope until a reliable official municipal export is available.
- Migration and asylum (#20) is active. The national DVZ/CGRS series is merged: applications by persons (2016–2025) and CGRS decision outcomes by persons (2019–2025), shown as Belgium-only context. Fedasil reception capacity and occupancy (2022–2026) are also included as national-only context. Municipal acquisitions of Belgian nationality (1992–2025) are merged in PR #37. PR #39 implements residents without Belgian nationality and their population share (1992–2026), harmonised to all 565 current municipalities with province, region, German-speaking Community and Belgium context. PR #41 adds Statbel origin groups and country-of-birth splits (2000–2026), with the same current-boundary harmonisation and additional cross-checks against the population and nationality datasets. PR #44 adds internal/international migration inflow, outflow and net balances (1992–2025), with explicit aggregate-boundary semantics. None of these implementations adds a map layer.
- The Statbel population-by-nationality stock workbook is parsed and reconciled for 1992–2026 (PR #39). The municipal origin/country-of-birth workbook is parsed and reconciled for 2000–2026 (PR #41). The official municipal population-movement workbook is validated for 1992–2025 and is being implemented in PR #44, with separate internal and international movement indicators. Nationality, origin and country of birth remain distinct concepts.
- Cloudflare Workers Builds issue #34 remains open. GitHub Actions build/tests passed for the latest merge, but Cloudflare's own preview still reports Failed / Not deployed. Do not equate the two pipelines or close the blocker until a Cloudflare-managed build/deployment is verified.
- The new data architecture/reorganization issue #31 remains deferred until the five-domain implementation round and integrated quality audit are complete.
