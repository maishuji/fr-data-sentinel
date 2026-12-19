# PRD: Housing page ("Logement")

- **Status:** Draft, for review before any code.
- **Date:** 2026-12-19
- **Evidence:** [housing source audit](../housing-source-audit.md) (wave 0, merged).
- **Decisions:** [ADR 0001](../adr/0001-layered-pipeline-with-provenance.md) to
  [ADR 0007](../adr/0007-revaluation-coefficient-from-hicp.md).

## 1. Problem

The dashboard has no view of housing prices or of the property tax paid by
owners. Public debate often compares "house prices" with "the rise of the taxe
foncière". It usually does this with means distorted by luxury sales, with
national averages that hide regional gaps, or with per-bill averages that mix
in new buildings. The page should answer these questions with official sources
and visible limits.

## 2. Questions the page answers

1. What is the median sale price of a house, and of an apartment, in France, in
   each region and in each department, for each full year?
2. How has the taxe foncière on built property (TFPB) changed for an owner whose
   property did not change?
3. Since 2022, have sale prices and the property tax moved at the same pace,
   compared with inflation?

## 3. Out of scope

Rents; forecasts; commune-level, street-level or address-level views; any
search by owner, parcel or address; the effective tax rate on market value
(cadastral rental values date from 1970 and do not follow the market); claims
of cause and effect between price and tax.

## 4. Users and use

- A visitor who wants one reliable figure for their department, with its count
  of sales and its spread.
- A reader who checks a public claim ("the taxe foncière exploded"), who needs
  to see what changed (national revaluation, local rates) and what did not.
- A recruiter or reviewer reading the code, who should find documented method
  decisions, data checks and privacy rules.

## 5. Requirements

### Data

| ID | Requirement |
|---|---|
| D1 | Prices come from DGFiP DVF files, archived in Bronze at every release with SHA-256 ([ADR 0002](../adr/0002-dvf-dgfip-as-price-source.md)). |
| D2 | Sales are counted with one documented mutation key and the single-property rule. Medians are computed from pooled sales at each level ([ADR 0003](../adr/0003-sale-scope-and-aggregation.md)). |
| D3 | Full years only: 2022 to 2025. A partial semester is labelled "partiel" and never used as a year or as an index base. |
| D4 | A value is published only when n ≥ 30. n and the interquartile range are shown, and n < 100 is flagged. |
| D5 | Alsace, Moselle (57, 67, 68) and Mayotte (976) are shown as "non couvert par DVF", never as zero. Grand Est gets no regional price. The France figure says "hors Alsace, Moselle et Mayotte". |
| D6 | Tax comes from the DGFiP REI, read by column name for each year. The owner-burden series is the constant-base index of [ADR 0004](../adr/0004-owner-tax-burden-index.md). |
| D7 | The revaluation coefficient is computed from HICP and checked against published values ([ADR 0007](../adr/0007-revaluation-coefficient-from-hicp.md)). |
| D8 | Raw DVF never reaches git, the demo or Gold. Only aggregates with their counts leave the preparation step ([ADR 0006](../adr/0006-department-map-and-privacy.md)). |
| D9 | Quality checks block publication when: the excluded departments appear in price rows, a published row has n < 30, the 2021 tax continuity test fails, or a coefficient differs from a published value. |

### Page

| ID | Requirement |
|---|---|
| P1 | New top-level page `logement` after `niveau-de-vie`, with three sections ([ADR 0005](../adr/0005-distinct-housing-page.md)). |
| P2 | `prix`: houses / apartments toggle (never pooled), year selector, department map as the main view, region and department ranking, table beside it, CSV export. |
| P3 | `taxe-fonciere`: owner-burden index, total rate by department, decomposition note (revaluation vs voted rates). |
| P4 | `prix-et-taxe`: both series at base 100 in 2022, HICP as a reference line, no dual axes, neutral title and colours. |
| P5 | Home page: a "Logement" theme with two cards (median house price, median apartment price). |
| P6 | "Coût du logement" stays in Niveau de vie, with "voir aussi" links both ways. |
| P7 | Navigation stays on one line at 1366 px: rename the "International et comparaisons" tab to "International" if needed (measured, not assumed). |

### Non-functional

- The app reads only Gold aggregates. Preparing DVF runs offline, not in a request.
- A Raspberry Pi 4 serves the page: boundary file under 400 KB, no raw file loaded at runtime.
- Tests run without network access and without the real data (fixtures).

## 6. Milestones (one PR each)

| Milestone | Content | Done when |
|---|---|---|
| M0 | Source audit | Merged (PR #19). |
| M1 | PRD and ADRs | This PR, reviewed and merged. |
| M2 | Fetch and Bronze: DVF releases, REI 2020–2025, boundaries, HICP | Strict validators; manifest provenance checked like the RSA and population sources; tests on fixtures. |
| M3 | Silver and Gold: price and tax indicators, quality checks D9 | Gold rows reproduce the 2024 audit figures; checks fail on the bad fixtures. |
| M4 | Page `logement` with its three sections and the home cards | Smoke test, layout checked at 1366 px and 390 px. |
| M5 | Docs, demo and catalogue | Indicator catalogue, data coverage, sources page; demo holds department aggregates only. |
| M6 (later) | Notaires-Insee price index for the long-term trend | Labelled as an index, never mixed with DVF price levels. |

## 7. Success measures

- 2024 department house medians stay within 2% of the audit figures, and sale
  counts within 2% of Statistiques DVF.
- Every published value shows its n, its year and its source on selection.
- The method page lets a reader rebuild the owner-burden index from the REI.

## 8. Open questions for the owner

1. **Boundary file licence (ODbL).** The demo needs the map. Committing the
   1000 m GeoJSON puts an ODbL file in the repository, with attribution and its
   own licence notice. The alternative is to download it with the data and show
   the demo without the map. Recommended: commit it with a `LICENSE-ODbL` note
   next to it.
2. **Local disk.** Archiving every DVF release takes about 350 MB per release
   (compressed). Keep all releases on the Raspberry Pi, or only on the
   development machine? Recommended: archive on the development machine, deploy
   Gold only.
3. **TEOM** (waste-collection tax on the same bill): include it in M3 as a
   separate optional series, or leave it out of the first version?
