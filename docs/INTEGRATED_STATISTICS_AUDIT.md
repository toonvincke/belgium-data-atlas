# Integrated statistics quality audit

**Status:** In progress  
**Audit baseline:** `main` at `dd3cd8e7f4d161b0bbc5296048b52b4990f1fbc3` (21 December 2026)  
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

- The latest main-branch CI run on the audit baseline is [GitHub Actions run 50822529836](https://github.com/toonvincke/belgium-data-atlas/actions/runs/50822529836): **success**, including tests and the Cloudflare Worker-compatible production build.
- This is GitHub Actions validation. It must not be presented as a fresh Cloudflare-managed production deployment or as a complete browser smoke test.

## Remaining audit work

- [x] Review current publisher-level reuse terms for Statbel, NGI-IGN, Infrabel and Belgian Mobility; confirm the NGI boundary attribution and clarify the transit feed's daily source cadence versus the app's manual snapshot refresh. Dataset-specific source links remain in the catalogue. [Detailed evidence](./data-source-audit.md).
- [ ] Complete structured per-dataset retrieval and source-update timestamps. The current catalogue schema does not store both fields consistently; do not infer them.
- [ ] Cross-check municipal coverage, current NIS-code uniqueness and missing-value/suppression handling across each of the five domains.
- [ ] Verify province, region, Community and Belgium aggregates with the correct source-specific geographic semantics; explicitly retain documented exceptions and non-comparable levels.
- [ ] Review units, statistical populations, denominators, reference periods, methodology breaks and partial-year/quarter labels in profile and comparison presentation.
- [x] Compact source-attribution labels now link to the relevant official publisher portal; dataset fiche links remain dataset-specific. Domain views expose definitions and key limitations where relevant. Source-link contract is regression-tested.
- [ ] Finish a route-by-route manual review of all indicator-specific definitions and limitations, especially any context-only or non-municipal series.
- [ ] Run the complete test suite and Worker-compatible production build on the final audit PR head.
- [ ] Complete production route/deep-link, responsive, accessibility and source-attribution smoke checks separately from CI. This requires a real browser session against the deployed Worker; GitHub CI alone is not evidence.

**Exit rule:** do not close the integrated audit or unblock issue #31 merely because the catalogue count and CI are green. Close only after every remaining item is evidenced or explicitly recorded as a verified source limitation/deferred item.
