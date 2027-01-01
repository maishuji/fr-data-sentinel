# ADR 0015: Monthly output index as the recent signal

- **Status:** Accepted (2027-01-01)
- **Date:** 2027-01-01

## Context
The owner wants the latest data. Annual value added by industry stops at
2024 (ADR 0014). The industrial production index by industry is monthly and
published about two months after the month. Insee computes it; Eurostat
republishes it in `sts_inpr_m`. Checked on 2027-01-01 (update of 17 December
2026), France C29, seasonally and calendar adjusted, 2021 = 100: 101.8 in
October 2025, 92.3 in August 2026 (lowest since April 2022), 98.7 in October
2026, the last month published.

## Decision
- Use `sts_inpr_m` with `nace_r2=C29`, `s_adj=SCA`, `unit=I21`, `geo=FR`,
  kept in Bronze from January 2015.
- Chart the last 36 months on their own axis, with the month of the last value
  in the subtitle, and an average line for each full calendar year in the
  window. A part-year gets no average line.
- Never draw the index on the same axis as value added or employment, and
  never convert it into euros.

## Consequences
- The page can answer "what happened this year" months before the annual
  accounts.
- Monthly values are revised; the source note says so, and a value flagged
  provisional is labelled.

## Alternatives considered
- **Registrations (car sales in France):** measure demand, including imports,
  not French output; see ADR 0016.
- **Quarterly accounts by branch:** fewer points and no C29 detail.

## Implementation notes (M2, 2027-01-01)
- Source `eurostat_car_production_index` in `sources.py`, from January 2015;
  rows are built in `sector_pipeline.py` with monthly periods (`YYYY-MM`).
- The frozen response in `tests/fixtures/eurostat_sectors/` gives 2015-01 to
  2026-10 and the values quoted above.
