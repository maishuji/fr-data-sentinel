# PRD: Economy by sector, with a car industry view

- **Status:** Accepted (2027-01-01), after review; section 9 records the defaults applied.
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

1. What share of the value added in France comes from each broad sector
   (industry, construction, trade, administration, education and health, and
   so on), and how has it changed since 1995?
2. What share of value added and of employment does car manufacturing
   represent, and how does France compare with Germany, Spain and Italy?
3. What do the latest months say: is car output in France rising or falling?

## 3. Out of scope

- Company accounts and market shares of individual groups (Renault,
  Stellantis): brand-level registrations are not open data (see
  [ADR 0016](../adr/0016-origin-of-cars-sold.md)).
- Forecasts, and claims of cause and effect (energy prices, regulation,
  imports).
- The wider automotive "filière" measured by Insee (Insee Première n° 2083,
  data for 2023: 31.2 billion euros of value added, which Insee compares with
  GDP as "1,1 % du PIB"). It counts suppliers classified in other industries.
  It is cited in a note with Insee's own wording, not charted: it is a survey,
  not a national accounts series.
- Regional or department breakdowns.

## 4. Users and use

- A visitor checking a claim ("the car industry is collapsing") who needs the
  scale (share of value added and of jobs) and the latest trend, with dates.
- A reader comparing France with Germany, where car manufacturing value added
  grew in current prices between 1995 and 2024.
- A reviewer reading the code, who should find the definitions (value added,
  NACE codes), the update lags and the flag rules documented.

## 5. Definitions

- **Value added (VA):** output minus purchased goods and services. The sum of
  all industries' VA is the gross value added (GVA) of the economy. GDP equals
  GVA plus taxes on products minus subsidies, so the page speaks of
  "part de la valeur ajoutée", never "part du PIB".
- **Shares** are computed in Silver from values in current prices (million
  euros), the industry divided by `TOTAL` for the same country and year.
- **Price effect:** prices of manufactured goods rise more slowly than those
  of services. A manufacturing share in current prices can therefore fall
  while output in volume is stable. The notes say so and point to the output
  index ([ADR 0015](../adr/0015-monthly-output-index-as-fresh-signal.md)) for
  volume.
- **Car manufacturing** is NACE Rev. 2 division C29, "Manufacture of motor
  vehicles, trailers and semi-trailers", including parts makers classified in
  C29. Its employment excludes agency workers, who are counted in services
  (N78).
- **Sector names** are the official A*10 labels. `O-Q` is "administration
  publique, enseignement, santé humaine et action sociale" (public and
  private). `L`, real estate, includes the rent that owners living in their
  home would pay (imputed rent), which explains most of its size; the chart
  note says so.

## 6. Requirements

### Data

| ID | Requirement |
|---|---|
| D1 | Broad sectors come from Eurostat `nama_10_a10` (GVA, current prices, million euros, every A*10 code and `TOTAL`), France and EU27, from 1995 ([ADR 0014](../adr/0014-value-added-from-eurostat-national-accounts.md)). |
| D2 | Car manufacturing VA comes from `nama_10_a64` (C29 and `TOTAL`, current prices, million euros), FR, DE, ES, IT, from 1995. |
| D3 | Employment comes from `nama_10_a64_e` (C29 and `TOTAL`, persons employed, thousands), same countries and years. The chart shows the C29 share of total employment; headcounts are in the table. |
| D4 | Monthly output comes from `sts_inpr_m` (C29, seasonally and calendar adjusted, index 2021 = 100), France, from January 2015 ([ADR 0015](../adr/0015-monthly-output-index-as-fresh-signal.md)). |
| D5 | These series go through a new multi-dimension JSON-stat parser that keeps periods without a value and their flags, and through the break logic used for context series (`_eurostat_segments`). Flags are matched without regard to case, so `C` is labelled "confidentiel" like `c` (with a test). Provisional values are labelled; a break opens a new chart segment; a value missing with a flag of its own that explains the absence (confidential, not significant, unreliable, missing, not applicable) is kept without a number and shown as "non publié" with its flag, never as zero or interpolated. |
| D6 | Every row keeps the Eurostat `updated` timestamp of its dataset, shown in the source note: the annual detail by industry lags by about a year, the monthly index by about two months. |
| D7 | Quality checks block publication when: the A*10 sectors of a country and year (without `C`, which is part of `B-E`, and without `TOTAL`) differ from `TOTAL` by more than 0.1 % (largest gap measured on 2027-01-01: 0.00001 %; the margin allows for rounding and small revisions); a share is computed from an industry and a total of different country, year or unit; a value is missing without a flag of its own inside a country's own published range (a flag on the other input does not excuse it); a year has some A*10 sectors but not all ten. A bad response is refused at fetch time, so the last good archive stays current. A country whose latest year is not yet published is not an error: each country is shown up to its own last year. |
| D8 | The indicator contracts live in `catalog.py`. Every row, France included, carries `comparability` and `source_entity` like the International page rows, so the CSV columns are the same for every row; all four countries follow the same regulation (ESA 2010), so they are `comparable`. |

### Page

| ID | Requirement |
|---|---|
| P1 | Two new sections in the existing `economie` page, after `indicateurs`: `secteurs` and `automobile`, each with a control that keeps its selection in the URL ([ADR 0013](../adr/0013-sector-sections-in-economy-page.md)). |
| P2 | `secteurs`: a bar chart of the latest year's shares, sorted, with the 1995 share marked on each bar; a sector selector that shows its share over time, France and EU27. Table and CSV export. |
| P3 | `automobile`: three charts, each with its own unit and axis: C29 share of value added (FR, DE, ES, IT on one axis, all in %); C29 share of employment (same countries); monthly output index (FR, last 36 months; an average line for each full calendar year in the window, none for part-years). Table and CSV export for each chart. |
| P4 | A short note on `automobile` states the scope: division C29 only, the price effect, agency workers excluded, the Insee filière figure in Insee's own words, and why brand market shares are not shown. |
| P5 | Titles are neutral and descriptive ("Part de la fabrication automobile dans la valeur ajoutée"), with the period in the subtitle. No "collapse" or "record" wording. |
| P6 | "Voir aussi" links both ways with International › Pays : économie, travail, éducation (`/international/economie`), whose World Bank indicators give industry, services and agriculture as a share of GDP (ISIC, another source): the note explains why the figures differ. |
| P7 | Home page: no new card in the first version (owner decision, see section 9). |
| P8 | The CSV exports keep `status`, `break_id` and `source_release`. |

### Non-functional

- Gold only at runtime; the Pi serves the pages without calling Eurostat.
- Tests run without network access, with small JSON-stat fixtures frozen from
  the 2027-01-01 responses.
- Series are not told apart by colour alone (markers or direct labels); the
  tables are the text alternative of the charts.
- The demo keeps 1995 and the years from 2015 for the annual series, and the months from January 2023 for
  the index, to stay under its 3 MB limit; `selection_rules` in `demo/gold/manifest.json` is the reference.
  The charts never join the years it skips.

## 7. Milestones (one PR each)

| Milestone | Content | Done when |
|---|---|---|
| M1 | PRD and ADRs | Merged after review. |
| M2 | Multi-dimension parser, fetch, Bronze, Silver and Gold for D1–D4, quality checks D7, catalogue entries | Done: results in the ADR 0014 and 0015 implementation notes. |
| M3 | Sections `secteurs` and `automobile`, "voir aussi" links | Done: results in the ADR 0013 implementation note; the 390 px layout still needs a check in a real browser. |
| M4 | Docs and demo | Done: indicator catalogue, data coverage, README coverage row and demo fixture (1995 and 2015 onwards, index from 2023, to stay under 3 MB); the sources page lists the new rows from Gold without a code change. |
| M5 (later) | Origin of cars sold | Only once a reusable source is confirmed ([ADR 0016](../adr/0016-origin-of-cars-sold.md)). |

## 8. Success measures

- Each value shown has its year, unit, status, source and Eurostat update date
  on hover or in the source note.
- The France C29 share can be rebuilt by hand from the two Eurostat figures in
  the table.
- A value flagged confidential is never displayed as a number.

## 9. Defaults applied (2027-01-01)

The owner asked to implement after the plan review. These questions were open;
the plan goes ahead with the proposed default, which the owner may change
later.

1. **Home card:** none in v1, to keep the home page short.
2. **Comparison countries:** Germany, Spain and Italy, the other large EU car
   producers. Czechia or Slovakia, where the industry weighs more, can be added
   later in `sources.py`.
3. **Origin of cars (M5):** deferred; customs imports by partner country stay
   the open candidate, with their transit caveat.
4. **Long series:** Insee value added by branch since 1949 is not used in v1;
   it could be added later as a separate labelled series.
