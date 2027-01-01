# PRD: Economy by sector, with a car industry view

- **Status:** Proposed
- **Date:** 2027-01-01
- **Decisions:** [ADR 0013](../adr/0013-sector-sections-in-economy-page.md) to
  [ADR 0016](../adr/0016-origin-of-cars-sold.md).

## 1. Problem

Public debate says "French industry is collapsing" or "the car industry is
dying", often with one striking figure (a plant closure, one bad month) and no
scale. The dashboard shows GDP, inflation, unemployment and debt, but not how
the economy splits between sectors, nor how one industry moved over time.

The page should show, with official national accounts, how much each sector
weighs in the French economy, how this changed since 1995, and, for the car
industry, the long trend, the latest months and a comparison with neighbours.

## 2. Questions the page answers

1. What share of the value created in France comes from each broad sector
   (industry, construction, trade, public services, and so on), and how has it
   changed since 1995?
2. What share does car manufacturing represent, how many people does it
   employ, and how does France compare with Germany, Spain and Italy?
3. What do the latest months say: is car output in France rising or falling?

## 3. Out of scope

- Company accounts and market shares of individual groups (Renault,
  Stellantis): brand-level registrations are not open data (see
  [ADR 0016](../adr/0016-origin-of-cars-sold.md)).
- Forecasts, and claims of cause and effect (energy prices, regulation,
  imports).
- The wider automotive "filière" of Insee (1.1 % of GDP in 2023), which counts
  suppliers classified in other industries. It is cited in a note, not charted:
  it is a survey published every few years, not a national accounts series.
- Regional or department breakdowns.

## 4. Users and use

- A visitor checking a claim ("the car industry is collapsing") who needs the
  scale (share of the economy, jobs) and the latest trend, with dates.
- A reader comparing France with Germany, where the same industry grew.
- A reviewer reading the code, who should find the definitions (value added,
  NACE codes), the update lags and the confidentiality rules documented.

## 5. Definitions

- **Value added (VA):** output minus purchased goods and services. The sum of
  all industries' VA is the gross value added (GVA) of the economy. GDP equals
  GVA plus taxes on products minus subsidies, so the page speaks of
  "part de la valeur ajoutée", never "part du PIB".
- **Shares** are computed from current prices, because a share compares values
  of the same year.
- **Car manufacturing** is NACE Rev. 2 division C29, "Manufacture of motor
  vehicles, trailers and semi-trailers". It includes parts and equipment
  makers classified in C29.

## 6. Requirements

### Data

| ID | Requirement |
|---|---|
| D1 | Broad sectors come from Eurostat `nama_10_a10` (A*10 breakdown, GVA, current prices, % of total), France and EU27, from 1995 ([ADR 0014](../adr/0014-value-added-from-eurostat-national-accounts.md)). |
| D2 | Car manufacturing VA comes from `nama_10_a64` (C29 and TOTAL, current prices, million euros); the share is computed in Silver and checked against the published total. Countries: FR, DE, ES, IT. |
| D3 | Car manufacturing employment comes from `nama_10_a64_e` (C29, persons employed, thousands), same countries. |
| D4 | Monthly output comes from `sts_inpr_m` (C29, seasonally and calendar adjusted, index 2021 = 100), France ([ADR 0015](../adr/0015-monthly-output-index-as-fresh-signal.md)). |
| D5 | Eurostat flags are kept: `p` is shown as provisional, `b` opens a new chart segment, `c`/`C` (confidential) is shown as "non publié", never as zero or as a gap filled by interpolation. |
| D6 | Every series keeps its Eurostat `updated` timestamp, shown next to the chart, because the annual detail by industry lags by about a year and the monthly index by about two months. |
| D7 | Quality checks block publication when: the A*10 shares of a year do not sum to 100 ± 0.5; a C29 share is computed from a total of another unit or year; a country is missing for a year where the others are present without a confidentiality flag. |

### Page

| ID | Requirement |
|---|---|
| P1 | Two new sections in the existing `economie` page, after `indicateurs`: `secteurs` and `automobile`. No new tab ([ADR 0013](../adr/0013-sector-sections-in-economy-page.md)). |
| P2 | `secteurs`: a bar chart of the latest year's shares, sorted, with the 1995 share marked on each bar; a sector selector that shows its share over time, France and EU27. Table and CSV export. |
| P3 | `automobile`: three charts, each with its own unit and axis: C29 share of VA (FR, DE, ES, IT); C29 employment (FR, with DE, ES, IT as a selectable comparison); monthly output index (FR, last 36 months, with its annual average line). |
| P4 | A short note on `automobile` states the scope: division C29 only; the Insee filière figure and where it comes from; why brand market shares are not shown. |
| P5 | Titles are neutral and descriptive ("Part de la fabrication automobile dans la valeur ajoutée"), with the period in the subtitle. No "collapse" or "record" wording. |
| P6 | Home page: no new card in the first version (owner decision, see section 9). |

### Non-functional

- Gold only at runtime; the Pi serves the pages without calling Eurostat.
- Tests run without network access, with small JSON-stat fixtures.
- The demo holds every row of these series (they are small: a few thousand
  rows at most).

## 7. Milestones (one PR each)

| Milestone | Content | Done when |
|---|---|---|
| M1 | PRD and ADRs | Merged after review. |
| M2 | Fetch, Bronze, Silver and Gold for D1–D4, quality checks D7, catalogue entries | Gold reproduces the figures in the ADR 0014 and 0015 notes (FR C29 share 2024: 0.57 %; Oct 2026 index: 98.7); checks fail on bad fixtures. |
| M3 | Sections `secteurs` and `automobile` | Smoke test; layout checked at 1366 px and 390 px; navigation still on one line. |
| M4 | Docs and demo | Indicator catalogue, data coverage, README coverage row, sources page, demo fixture. |
| M5 (later) | Origin of cars sold | Only once a reusable source is confirmed ([ADR 0016](../adr/0016-origin-of-cars-sold.md)). |

## 8. Success measures

- Each value shown has its year, unit, source and Eurostat update date on
  hover or in the source note.
- The France C29 share can be rebuilt by hand from the two Eurostat figures.
- A confidential EU figure is never displayed as a number.

## 9. Open questions for the owner

1. **Home card:** add "Part de l'industrie manufacturière" or the car share to
   the home page? Proposed: not in v1, to keep the home page short.
2. **Comparison countries:** Germany, Spain and Italy (the other large EU car
   producers). Add Czechia or Slovakia, where the industry weighs more?
3. **Origin of cars (M5):** use customs import values by partner country as an
   interim measure, with its caveat, or wait for a brand-level source?
4. **Long series:** Insee publishes value added by branch since 1949. Add it
   later for the broad sectors, in a separate labelled series?
