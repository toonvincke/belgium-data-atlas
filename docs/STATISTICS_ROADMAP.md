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

## Implementation order

1. **Demografie en huishoudens**
   - Population and age structure.
   - Private households by type, household size and household composition.
   - Municipal, provincial, regional, community (where methodologically valid) and national context.
2. **Inkomen en welvaart**
   - Broad, commonly used income and prosperity indicators; avoid niche snapshot indicators.
   - Publish aggregate values with the correct population/household denominator and income year.
3. **Werk en arbeidsmarkt**
   - Clearly distinguish survey-based ILO employment/unemployment rates from administrative counts such as RVA benefit recipients.
   - Include regional/community context where the source permits; do not relabel administrative counts as unemployment rates.
4. **Huisvesting en vastgoed**
   - Housing stock, housing types, tenure and robust property-price indicators.
   - Aggregate transaction-based indicators using counts/weighted statistics, not averages of municipal averages.
5. **Onderwijs**
   - Educational attainment, enrolment and other broadly used indicators.
   - Community-level coverage is especially important, but must follow the competent authority and source population definitions.
6. **Mobiliteit en verkeersveiligheid**
   - Road safety and mobility indicators with consistent geographic attribution and exposure denominators where available.
7. **Integrale eindcontrole**
   - Verify data provenance, licences, reference periods, geographic crosswalks, definitions, aggregation formulas, municipal filters, profile explanations and production builds.

## Release and validation policy

- Implement each category in a focused GitHub pull request and keep the roadmap updated.
- Run automated tests and production builds before treating a category as complete.
- Add tests for municipality coverage, regional/community aggregation, national reconciliation, denominator correctness and missing/duplicate geographic assignments.
- Do not mark a dataset validated or publish a release while its source schema, coverage or totals remain unverified.
- Do not add map layers as a side effect of adding profile or comparison statistics.
- Prefer the existing GitHub, CI and Cloudflare infrastructure. Use Lovable only if a required operation cannot be completed through the existing workflow.

## Current status (19 December 2026)

- Demographic age structure: the open demographic PR adds municipal age bands and recalculated provincial, regional and national aggregates. Community-level age figures are not derivable from the current municipal-only Statbel table; Brussels is not assigned to a Community.
- Household data: Statbel 1 January 2026 workbook imported for all 565 current municipalities. Private/collective totals and all seven private household types are validated against official provincial, regional and national aggregates. Community figures are not published because the source has no Community classification.
- Geographic coverage: age structure and households now have validated municipal, provincial, regional and national figures. Their Statbel sources do not publish valid Community-level household/age classifications, so no Community values are inferred. The same coverage assessment remains mandatory for each subsequent category.
