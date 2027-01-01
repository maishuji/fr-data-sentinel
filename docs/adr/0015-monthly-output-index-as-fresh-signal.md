# ADR 0015: Monthly output index as the recent signal

- **Status:** Proposed
- **Date:** 2027-01-01

## Context
The owner wants the latest data. Annual value added by industry stops at
2024 (ADR 0014). The industrial production index by industry is monthly and
published about two months after the month: on 2027-01-01, Eurostat
`sts_inpr_m` for France C29 (seasonally and calendar adjusted, 2021 = 100)
runs to October 2026 (98.7; 101.8 in October 2025; low of 92.3 in August
2026). Insee computes this index; Eurostat republishes it.

## Decision
- Use `sts_inpr_m` with `nace_r2=C29`, `s_adj=SCA`, `unit=I21`, `geo=FR`.
- Chart the last 36 months on their own axis, with each year's average as a
  reference line, and the month of the last value in the subtitle.
- Never draw the index on the same axis as value added or employment, and
  never convert it into euros.

## Consequences
- The page can answer "what happened this year" months before the annual
  accounts.
- Monthly values are revised; the source note says so, and the value of the
  last month is labelled provisional when Eurostat flags it.

## Alternatives considered
- **Registrations (car sales in France):** measure demand, including imports,
  not French output; see ADR 0016.
- **Quarterly accounts by branch:** fewer points and no C29 detail.
