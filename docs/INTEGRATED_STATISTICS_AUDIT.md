# Integrated statistics quality audit

**Status:** In progress  
**Audit baseline:** `main` at `a67d6e5d2b8fbc819d2b13100e13922b4459d4a0` (21 December 2026; PR #57 merged, 42 catalogue records)  
**Scope:** the five completed implementation domains: economy and prosperity, education, crime and public safety, migration and asylum, and housing and real estate.

This audit follows the geographic, denominator, source-attribution and methodology rules in [the statistics roadmap](./STATISTICS_ROADMAP.md). It does not redesign the interface, add map layers, or replace source-specific validation with a single superficial check.

## Pass 1 — catalogue integrity

**Completed**

- The runtime catalogue contains **42 dataset records** with 42 unique identifiers.
- All 42 records are marked `validated`; the existing catalogue test asserts this count and identifier uniqueness.
- All 42 records have a title, source, theme, description, geographic granularity, expected format/cadence, at least one product feed, reference period, licence statement and HTTPS source URL.
- Every dataset references one of the nine registered source records.
- Added a regression test that checks the completeness of each catalogue record and resolves its source metadata.
- Corrected the README, which still said 37 datasets after the housing implementation brought the catalogue to 41; PR #57 later brought it to 42.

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
- Operator-specific transit attribution PR #50 was merged in commit `768c2256f07c5f49398e6349b743d1f5bd083c92`.
- GitHub Actions run [50826476296](https://github.com/toonvincke/belgium-data-atlas/actions/runs/50826476296) passed tests and the Worker-compatible production build for PR #48. Run [50826476385](https://github.com/toonvincke/belgium-data-atlas/actions/runs/50826476385) also passed. PR #50's final-head GitHub Actions validation passed tests and the Worker-compatible production build.
- Main-branch GitHub Actions run [50826902868](https://github.com/toonvincke/belgium-data-atlas/actions/runs/50826902868) passed tests and the Worker-compatible production build after PR #48. The post-PR #50 import workflow [50828127131](https://github.com/toonvincke/belgium-data-atlas/actions/runs/50828127131) completed successfully and refreshed the transit snapshot on main. Cloudflare's managed Workers Build check for refreshed main commit `0606e5e` completed successfully with build ID `02d8ba9c-9b12-411d-a732-a329e4b00d53` and version ID `0036182f-094f-4cc5-b6c4-0bf8f9768176`. Earlier Cloudflare PR-preview checks on PRs #48 and #50 failed, but the successful main-branch build and the deployment record in issue #12 confirm that the failed preview check is not, by itself, a production blocker. Production is deployed separately through Wrangler; this audit does not claim that the new build version has been activated on 100% of production traffic.

## Remaining audit work

- [x] Review official publisher-level reuse terms for all nine registered sources. The review distinguishes Statbel/NGI CC BY 4.0, Infrabel CC0, Belgian Mobility CC BY 4.0, Eurostat reuse with source/third-party exceptions, RVA reuse with source/date conditions, IBZ election open-data terms, and Federal Police/DVZ-CGRS reports for which no separate blanket open licence was identified. NGI boundary attribution and the transit feed's daily source cadence versus the app's manual snapshot refresh are clarified. [Detailed evidence](./data-source-audit.md).

- [x] Review operator-specific public-transport reuse terms and implement operator/date attribution in the map legend and municipality detail panel. De Lijn's free-reuse licence, STIB/MIVB's specific terms and LETEC's Belgian Mobility default CC BY 4.0 terms are recorded separately. The importer now preserves per-operator feed update dates in the generated metadata. The older STIB terms remain a documented legal caveat pending confirmation that the 2026 portal terms supersede them. [Detailed evidence](./data-source-audit.md).
- [x] Validate all 41 distinct dataset-specific source URLs against their exact current source pages/downloads. Automated audit run 50855440289 verified 30 HTML source pages and 10 direct files using the corresponding importer user agents and file signatures. One Police Safety Monitor 2024 page remains temporarily unavailable (HTTP 403 with a publisher maintenance notice); this is recorded as a source limitation, not treated as a broken URL.
- [x] Add optional structured per-dataset `retrievedAt`, `sourceUpdatedAt` and `sourceUpdateDetails` fields. PR #54 merged to `main` as `8f9f570`; it records the 21 December 2026 transit snapshot retrieval and the individual De Lijn/MIVB-STIB/LETEC feed update dates, plus the published Infrabel update dates (18 October and 15 June 2026). Unknown dates remain unset; never infer them from reference periods or Git commits.
- [x] Cross-check current 565-municipality/NIS-code uniqueness and domain coverage/suppression rules. Evidence includes domain tests for 565 coverage in education, road safety, nationality/origin/movement and household series; the housing importer fails on missing/extra municipal codes for building stock, permits, real estate and Census, with an additional runtime regression test for stock/Census coverage. Source-suppressed values remain null.
- [x] Verify geographic aggregation semantics and documented exceptions: income and demographic aggregates are reconciled; migration and nationality tests distinguish province, region, Belgium and valid German-speaking Community coverage; housing importers preserve directly published aggregates and explicitly report source differences; real-estate medians are never derived from municipal medians; Brussels is not assigned to a Community. Evidence is in the domain test suites and import scripts.
- [ ] Finish a route-by-route presentation review of units, statistical populations, denominators, reference periods, methodology breaks and partial-year/quarter labels, including the comparison view. Static route-head review found and corrected a stale root Open Graph description that called all values illustrative prototype data; the remaining indicator-level visual review still requires a real browser.
- [x] Compact source-attribution labels now link to the relevant official publisher portal; dataset fiche links remain dataset-specific. Domain views expose definitions and key limitations where relevant. Source-link contract is regression-tested.
- [x] Manually review all 32 indicator-specific definitions and limitations, including context-only or non-municipal series. All 32 have explicit labels, units, definitions, source tags and reference years; percentage denominators are stated; the unemployment 2026 partial period is labelled through October.
- [x] Run the complete test suite and Worker-compatible production build on the final audit PR head; both GitHub Actions validation runs passed.
- [ ] Complete production route/deep-link, responsive, accessibility and source-attribution smoke checks separately from CI. This requires a real browser session against the deployed Worker; GitHub CI alone is not evidence.
- [ ] Confirm the Cloudflare PR-preview failure reason or verify the merged `main` deployment independently; the Cloudflare dashboard build detail was inaccessible during this audit.

**Exit rule:** do not close the integrated audit or unblock issue #31 merely because the catalogue count and CI are green. Close only after every remaining item is evidenced or explicitly recorded as a verified source limitation/deferred item.


## Final status update — 21 December 2026

- PR #50 completed the transit operator attribution gap. The map legend and municipality detail panel now show each operator's source and feed update date, with direct links to the relevant licence/terms. The importer preserves the feed metadata for future snapshots. The successful main-branch refresh commit `0606e5e` retrieved the new snapshot on 21 December 2026; De Lijn's feed date is now 20 December, MIVB/STIB 7 December, and LETEC/TEC 15 December.
- A catalogue review enumerated **42 dataset records and 41 distinct dataset-specific source URLs**. Audit run 50855440289 verified 30 HTML pages and 10 direct XLSX/PDF files using the corresponding importer user agents and file signatures. The sole exception is the Police Safety Monitor 2024 page (HTTP 403 with a publisher maintenance notice); this is recorded as a temporary source limitation and must be rechecked after maintenance.
- The catalogue does not consistently expose structured per-dataset retrieval and source-update timestamps, even though several generated datasets preserve importer-level retrieval metadata. Do not infer update dates from the reference period or Git commit date.
- **Not complete:** production browser smoke checks (routes, direct refresh/deep links, mobile layout, municipality selection, layer toggles, keyboard access, accessibility and visible source attribution) remain outstanding, as does confirmation of the active production version. New GitHub Actions runs on PR #61 are currently failing immediately before any job steps start and provide no logs; latest changes are therefore not revalidated.


## Live URL and presentation review — 21 December 2026

The owner supplied the production address: [https://belgium-data-atlas.toonv12.workers.dev/](https://belgium-data-atlas.toonv12.workers.dev/). The automated page reader could not access this `workers.dev` hostname, so no HTTP status, rendered page, route, mobile, keyboard or accessibility result is claimed from that attempt. Cloudflare documents that Browser Integrity Check applies to `workers.dev` hostnames and can block automated clients; this is a possible explanation, not a confirmed diagnosis of this specific request. See [Cloudflare workers.dev access and Browser Integrity Check guidance](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/).

A static review of every file-based route's page metadata found that the root Open Graph description still described the site as a prototype with illustrative example values, contradicting the current validated-data catalogue and the page's own official-data description. The root social-sharing description is corrected to a neutral, accurate statement about Belgian public data, municipal statistics, source attribution and definitions. The layer-detail route retains its explicit illustrative-data wording only for layer IDs that do not have a dedicated real-data description.

**Still requires an actual browser session:** open the production homepage and the `/statistics`, `/database`, `/intelligence` and representative `/layers/{layerId}` routes; refresh each deep link; test municipality selection and layer toggles; inspect narrow mobile layout; keyboard-tab through navigation and controls; and verify visible source/licence attribution. No such checks are marked complete based on static source inspection.


## Structured catalogue provenance — 21 December 2026

PR [#54](https://github.com/toonvincke/belgium-data-atlas/pull/54) was merged to `main` as commit `8f9f570799b0cf89086446250fbe213926159eef`. The `Dataset` contract now supports optional exact retrieval timestamps, publisher-supplied update timestamps and per-publisher update records for multi-feed datasets. Current evidence-backed values are populated for the Belgian Mobility transit snapshot, the two Infrabel datasets, and Statbel's 2025 active VAT-enterprise snapshot (source updated 2026-10-19; exact retrieval recorded 2026-12-21). Missing metadata stays absent; no date is inferred from a reference period, import commit or source cadence. The 41-URL source audit is complete with one documented publisher-maintenance exception (Police Safety Monitor 2024).


## Additional validated dataset — Statbel active VAT-enterprise snapshot (21 December 2026)

PR [#57](https://github.com/toonvincke/belgium-data-atlas/pull/57) adds the 31 December 2025 active VAT-registered enterprise snapshot for all 565 municipalities. Its source publication timestamp is `2026-10-19T08:55:55.895Z`; exact importer retrieval timestamp is `2026-12-21T16:38:45.825499+00:00`. The source definition is by registered head-office location, under NACE-BEL 2025; it is not a branch/workplace count or an annual time series. The Belgium total includes 16,837 foreign/unknown head-office units outside municipal/regional coverage. The historical annual VAT series remains deferred. See the dataset fiche in #24 and PR #57.

## Source inventory count after PR #57

The catalogue now contains **42 dataset records and 41 distinct `sourceUrl` values** (one election XML endpoint is shared by two records). The route-by-route source audit must cover each distinct URL once and keep dataset-level definitions/licences separate where a portal is shared.


## Audit automation staged — PR #61

PR [#61](https://github.com/toonvincke/belgium-data-atlas/pull/61) adds a reproducible source audit, indicator metadata report and production Playwright smoke/accessibility workflow. Source audit run [50855440289](https://github.com/toonvincke/belgium-data-atlas/actions/runs/50855440289) verified 30 source pages and 10 direct files; the sole exception is the Police Safety Monitor page, which currently displays a publisher maintenance notice. The 32-indicator metadata report found no missing fields; the partial-year unemployment label is explicit. Production browser checks still await merge and an available Actions runner. Subsequent GitHub Actions runs on this branch have failed immediately without starting any job steps or producing logs; do not treat those as passing validation.
