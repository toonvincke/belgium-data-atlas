# Integrated statistics quality audit

**Status:** In progress  
**Audit baseline:** `main` at `13e6f4c4c6440b4c8473d0f93dfde2753f7fa4de` (21 December 2026)  
**Scope:** the five completed implementation domains: economy and prosperity, education, crime and public safety, migration and asylum, and housing and real estate.

This audit follows the geographic, denominator, source-attribution and methodology rules in [the statistics roadmap](./STATISTICS_ROADMAP.md). It does not redesign the interface, add map layers, or replace source-specific validation with a single superficial check.

## Pass 1 — catalogue integrity

**Completed**

- The runtime catalogue contains **41 dataset records** with 41 unique identifiers.
- All 41 records are marked `validated`; the existing catalogue test asserts this count and identifier uniqueness.
- All 41 records have a title, source, theme, description, geographic granularity, expected format/cadence, at least one product feed, reference period, licence statement and HTTPS source URL.
- Every dataset references one of the nine registered source records.
- Added a regression test that checks the completeness of each catalogue record and resolves its source metadata.
- Corrected the README, which still said 37 datasets after the housing implementation brought the catalogue to 41.

## Pass 2 — domain regression coverage

**Existing focused test suites are present**

| Domain | Focused coverage |
| --- | --- |
| Economy and prosperity | Income aggregates, administrative disposable income, labour market, poverty/inequality, business survival and regional wages |
| Education | Eurostat education indicators and Statbel educational attainment |
| Crime and public safety | Municipal road safety and the 2024 Safety Monitor |
| Migration and asylum | National asylum, Fedasil reception, nationality acquisitions/population, origin and birthplace, and population movement |
| Housing and real estate | Building stock, Census tenure/occupancy, permits, real-estate transactions and suppressed medians |

The existing tests cover domain-specific definitions and arithmetic, municipality coverage where published, selected province/region/national reconciliations, suppression, methodology breaks and the distinction between municipal indicators and national/regional context. The new catalogue-contract test complements rather than replaces those tests.

## Build evidence

- The audit foundation PR #47 was merged in commit `9dc47b72501f1b0c9c6e6a410fb0d928b9e75a07`.
- Provenance/source-link PR #48 was merged in commit `13e6f4c4c6440b4c8473d0f93dfde2753f7fa4de`.
- GitHub Actions run [50826476296](https://github.com/toonvincke/belgium-data-atlas/actions/runs/50826476296) completed successfully on the final PR head, including the complete tests and Worker-compatible production build. The second verification run [50826476385](https://github.com/toonvincke/belgium-data-atlas/actions/runs/50826476385) also completed tests/build successfully.
- Cloudflare's PR preview check for PR #48 reported **Failed / Not deployed**. The Cloudflare dashboard build detail was not accessible from this workflow, so this is tracked as a preview-integration result, not misreported as a failed application test or as a production deployment. A successful GitHub Worker-compatible build is not proof of a new live deployment.

## Remaining audit work

- [x] Review official publisher-level reuse terms for all nine registered sources. The review distinguishes Statbel/NGI CC BY 4.0, Infrabel CC0, Belgian Mobility CC BY 4.0, Eurostat reuse with source/third-party exceptions, RVA reuse with source/date conditions, IBZ election open-data terms, and Federal Police/DVZ-CGRS reports for which no separate blanket open licence was identified. NGI boundary attribution and the transit feed's daily source cadence versus the app's manual snapshot refresh are clarified. [Detailed evidence](./data-source-audit.md).

- [x] Review operator-specific public-transport reuse terms and implement operator/date attribution in the map legend and municipality detail panel. De Lijn's free-reuse licence, STIB/MIVB's specific terms and LETEC's Belgian Mobility default CC BY 4.0 terms are recorded separately. The importer now preserves per-operator feed update dates in the generated metadata. The older STIB terms remain a documented legal caveat pending confirmation that the 2026 portal terms supersede them. [Detailed evidence](./data-source-audit.md).
- [ ] Validate all 41 dataset-specific source URLs against their exact current source pages/downloads, and add structured per-dataset retrieval/source-update timestamps where available. The current catalogue schema does not store both fields consistently; do not infer them.
- [x] Cross-check current 565-municipality/NIS-code uniqueness and domain coverage/suppression rules. Evidence includes domain tests for 565 coverage in education, road safety, nationality/origin/movement and household series; the housing importer fails on missing/extra municipal codes for building stock, permits, real estate and Census, with an additional runtime regression test for stock/Census coverage. Source-suppressed values remain null.
- [x] Verify geographic aggregation semantics and documented exceptions: income and demographic aggregates are reconciled; migration and nationality tests distinguish province, region, Belgium and valid German-speaking Community coverage; housing importers preserve directly published aggregates and explicitly report source differences; real-estate medians are never derived from municipal medians; Brussels is not assigned to a Community. Evidence is in the domain test suites and import scripts.
- [ ] Finish a route-by-route presentation review of units, statistical populations, denominators, reference periods, methodology breaks and partial-year/quarter labels, including the comparison view.
- [x] Compact source-attribution labels now link to the relevant official publisher portal; dataset fiche links remain dataset-specific. Domain views expose definitions and key limitations where relevant. Source-link contract is regression-tested.
- [ ] Finish a route-by-route manual review of all indicator-specific definitions and limitations, especially any context-only or non-municipal series.
- [x] Run the complete test suite and Worker-compatible production build on the final audit PR head; both GitHub Actions validation runs passed.
- [ ] Complete production route/deep-link, responsive, accessibility and source-attribution smoke checks separately from CI. This requires a real browser session against the deployed Worker; GitHub CI alone is not evidence.
- [ ] Confirm the Cloudflare PR-preview failure reason or verify the merged `main` deployment independently; the Cloudflare dashboard build detail was inaccessible during this audit.

**Exit rule:** do not close the integrated audit or unblock issue #31 merely because the catalogue count and CI are green. Close only after every remaining item is evidenced or explicitly recorded as a verified source limitation/deferred item.
