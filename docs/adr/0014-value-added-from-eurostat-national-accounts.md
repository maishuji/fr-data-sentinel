# ADR 0014: Value added by industry from Eurostat national accounts

- **Status:** Accepted (2027-01-01)
- **Date:** 2027-01-01

## Context
The size of a sector is measured by its value added (output minus purchased
inputs), from the national accounts. Insee publishes them for France; Eurostat
publishes the same French figures, transmitted by Insee, together with the
other EU countries (same regulation, ESA 2010), in an API the project already
uses (ADR 0001).

Checked on 2027-01-01 (Eurostat updates of 2 to 23 December 2026; `p` means
provisional):
- `nama_10_a10` (10 broad sectors) covers France and EU27 from 1995 to 2025
  (France from 1975). The codes are `TOTAL`, `A`, `B-E`, `C`, `F`, `G-I`, `J`,
  `K`, `L`, `M_N`, `O-Q`, `R-U`; `C` (manufacturing) is part of `B-E`
  (industry). In million euros, the ten sectors without `C` add up to `TOTAL`
  in every country and year (largest gap 0.00001 %).
- `nama_10_a64` (64 industries) gives C29 for France from 1993 to 2024; 2025
  is not published yet. France C29: 12 716 M€ of 1 090 855 M€ in 1995
  (1.17 %), 14 904 M€ (p) of 2 624 893 M€ (p) in 2024 (0.57 %).
- EU27 C29 is flagged `C` (confidential) from 2015, because some member
  states do not publish it.
- `nama_10_a64_e` gives C29 employment: France 198 600 persons in 1995,
  100 900 (p) in 2024.
- World Bank indicators on the International page give industry, services
  and agriculture as a share of GDP, in ISIC and from another compiler; they
  differ from these shares of value added.

## Decision
- Use Eurostat as the single publisher for these series, all in current
  prices (`unit=CP_MEUR`, `na_item=B1G`) or persons (`EMP_DC`, `THS_PER`):
  `nama_10_a10`, every code, FR and EU27; `nama_10_a64` and `nama_10_a64_e`,
  `nace_r2=C29,TOTAL`, FR, DE, ES, IT; from 1995.
- Compute every share in Silver from the industry and `TOTAL` of the same
  country, year and unit. Keep both inputs in Gold so a reader can rebuild the
  share.
- Draw `C` as part of industry, not as one more slice; the sum check (PRD D7)
  leaves it out.
- Label every chart "part de la valeur ajoutée", not "part du PIB", and link
  the International indicators with a note on the difference.
- Parse the responses with a new multi-dimension JSON-stat parser (the
  existing one accepts one value per dimension); it keeps missing periods and
  their flags. Confidential values are shown as "non publié". EU27 is not
  shown in the car charts.
- The indicator contracts live in `catalog.py` (area "Économie"). Every row
  of these series, France included, carries `comparability` and
  `source_entity`, as the International rows do, so the CSV columns are the
  same for every row.

## Consequences
- The annual car figures lag by about a year; the monthly index (ADR 0015)
  gives the recent trend.
- Shares in current prices include a price effect: manufacturing prices rise
  more slowly than service prices. The notes say so.
- Eurostat revises recent years; each Gold release keeps the `updated`
  timestamp, and provisional values are labelled.
- Insee's long series since 1949 is not used in the first version (PRD section 9,
  item 4).

## Alternatives considered
- **Insee national accounts files:** same French figures, longer history, but
  one more parser and no neighbour countries.
- **Published percentages (`unit=PC_TOT`):** simpler, but rounded to one
  decimal (C29 for France reads 0.6 % in 2023 and 2024, which hides its
  change); computing every share in Silver from million euros keeps one method
  and an exact sum check.
- **Insee "filière automobile" survey:** wider scope including suppliers
  from other industries, but a survey for a few years only; cited in a note
  (PRD P4).
- **Chain-linked volumes:** right for growth rates, wrong for shares (volumes
  of different industries do not add up).

## Implementation notes (M2, 2027-01-01)
- Queries: `SECTOR_EUROSTAT_SERIES` in `src/france_dashboard/sources.py`;
  each one sets its own start period (`since`), and several codes of one
  dimension go in one request.
- Parser: `parse_jsonstat_cube` in `src/france_dashboard/eurostat.py` keeps
  every cell, with a value or a flag. The flag helpers moved there from
  `pipeline.py`; flags are now matched without case, and the `|C` form of the
  API reads "confidentiel".
- Rows: `src/france_dashboard/sector_pipeline.py`. A share row keeps the
  industry value in `count`, the total in `denominator_value` and the sector
  code in `category`; `denominator_status` keeps the flags of the total, so a
  reader can tell which input is provisional. A response with other codes or
  extra dimensions than the query is refused, at fetch time too: the last
  good archive then stays current.
- `source_entity` keeps the entity as Eurostat names it (English labels, like
  the ILO and UIS rows); `geography_name` is the French name.
- Only a flag that explains an absent value (`c`, `m`, `n`, `u`, `z`) excuses
  it; `p` or `b` qualify a value that exists. Each absent input needs its own
  such flag.
- Checks: `validate_sector_observations` in `quality.py` (PRD D7).
- The frozen responses in `tests/fixtures/eurostat_sectors/` reproduce the
  figures above (France C29: 1.17 % in 1995, 0.57 % in 2024; employment
  198 600 and 100 900). Italy C29 carries a break flag in 2010, which opens a
  new segment.
- Gold built on 2027-01-01 on the development machine: 1 064 new rows, four
  indicators; the 18 288 other rows are identical to the Gold in production.
