# ADR 0014: Value added by industry from Eurostat national accounts

- **Status:** Proposed
- **Date:** 2027-01-01

## Context
The size of a sector is measured by its value added (output minus purchased
inputs), from the national accounts. Insee publishes them for France; Eurostat
publishes the same French figures, transmitted by Insee, together with the
other EU countries, in one API the project already uses (ADR 0001).

Checked on 2027-01-01 (Eurostat updates of 17 to 23 December 2026):
- `nama_10_a10` (10 broad sectors, % of total GVA) covers France and EU27
  from 1995 to 2025. The codes are `A`, `B-E`, `C`, `F`, `G-I`, `J`, `K`, `L`,
  `M_N`, `O-Q`, `R-U`; `C` (manufacturing) is part of `B-E` (industry).
- `nama_10_a64` (64 industries) gives C29 for France up to 2024; 2025 is not
  published yet. France C29: 16 457 M€ of 1 373 817 M€ in 2001 (1.20 %),
  14 904 M€ of 2 624 893 M€ in 2024 (0.57 %).
- EU27 C29 is flagged `C` (confidential) from 2015, because some member
  states do not publish it.
- `nama_10_a64_e` gives C29 employment: France 203 000 persons in 2000,
  101 000 in 2024.

## Decision
- Use Eurostat as the single publisher for these series: `nama_10_a10`
  (`na_item=B1G`, `unit=PC_TOT`) for broad sectors, FR and EU27;
  `nama_10_a64` (`B1G`, `CP_MEUR`, `nace_r2=C29,TOTAL`) and
  `nama_10_a64_e` (`EMP_DC`, `THS_PER`, `nace_r2=C29`) for FR, DE, ES, IT.
- Compute the C29 share in Silver from C29 and TOTAL of the same country,
  year and unit. Keep both inputs in Gold so a reader can rebuild the share.
- Do not chart `C` next to the other A*10 sectors as if it were one more
  slice: it is drawn as part of industry, and the sum check (PRD D7) excludes
  it.
- Label every chart "part de la valeur ajoutée", not "part du PIB".
- Confidential values stay in Silver as missing with the flag, and are shown
  as "non publié". EU27 is not shown in the car charts.

## Consequences
- The annual car figures lag by about a year; the monthly index
  (ADR 0015) gives the recent trend.
- Revisions: Eurostat revises recent years; each Gold release keeps the
  `updated` timestamp, and provisional values are labelled.
- Insee's long series since 1949 is not used in the first version (PRD open
  question 4).

## Alternatives considered
- **Insee national accounts files:** same French figures, longer history, but
  one more parser and no neighbour countries.
- **Insee "filière automobile" survey (1.1 % of GDP):** wider scope including
  suppliers from other industries, but published for a few years only; cited
  in a note (PRD P4).
- **Chain-linked volumes:** right for growth rates, wrong for shares (volumes
  of different industries do not add up). Possibly later for a growth chart.
