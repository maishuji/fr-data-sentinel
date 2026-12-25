# ADR 0004: Owner tax burden as a constant-base index

- **Status:** Accepted (2026-12-22)
- **Date:** 2026-12-19
- **Evidence:** [source audit § 2 and § 3](../housing-source-audit.md#2-rei-fichier-de-recensement-des-éléments-dimposition-dgfip)

## Context
The REI gives, per commune and year, the TFPB base, rates and amounts for each
beneficiary. The tax paid on a property = cadastral base × sum of voted rates.
Its change has three parts: the national revaluation of bases, the rates voted
locally, and changes to the property itself (new buildings, reassessments,
exemptions). The average amount per tax article mixes these together, and an
article is not a dwelling. In 2021 the department rate moved to the communes:
the commune rate jumped while the total did not.

## Decision
- **Main series:** index for an unchanged property = cumulative revaluation
  coefficient × change in the total TFPB rate (commune + syndicats + EPCI +
  TSE + GEMAPI, plus the department before 2021). Communes are weighted by
  their net base in a fixed reference year (2022).
- **Secondary series:** Σ amount / Σ net base, by department and France.
- Drop "amount per article".
- **2021 test:** the 2021 total rate must match the 2020 total rate
  reconstructed with `E12VOTE_2020`, within a tolerance set in M3; otherwise
  the build fails.
- TEOM is left out of the first version (PRD decision 3). If added later, it
  is a separate series, never added to the TFPB.

## Consequences
- The index answers "how much more does the same owner pay", not "how much do
  owners pay in total".
- Departments 57, 67 and 68 have tax data but no prices: the comparison section
  uses only departments that have both.

## Alternatives considered
- **Amount per article:** simple, but driven by new construction and by
  business premises.
- **Department rate only:** ignores syndicats, EPCI and special taxes on the
  same bill.

## Implementation notes (M3, 2026-12-25)
- **Rates summed:** `E12`, `E22`, `E32`, `E52`, `E52A`, `E52gGEMAPI`
  (amounts: the matching `E…3` codes). Saint-Barthélemy and Saint-Martin
  (977, 978) are left out.
- **Stable communes:** the index uses the communes present in every year
  2022–2025 (34 895, 99.92 % of the 2022 base), so mergers do not move it.
  The build fails under 99.5 %.
- **2021 test tolerance:** 0.05 point, for at least 99 % of communes.
  Measured: 97.8 % of communes match to 0.0001 point and 99.73 % to 0.05
  point. The others are mostly merged communes (Manche, Calvados) and
  communes with no 2020 rate.
- **Results, France:** owner-burden index 110.5 (2023), 115.8 (2024), 118.1
  (2025), base 100 in 2022; the voted-rate index alone is 104.3 in 2025.
  Average rate 40.3 % in 2024 (audit 40.3 %); department median 45.3 % (audit
  45.3 %); Paris 21.0 % (audit 20.8 %).
- Two France scopes: `FR` (all departments with REI data) and
  `FRANCE-DVF`, without Alsace, Moselle and Mayotte, for the comparison with
  prices. The `count` of index rows is the number of stable communes; that
  of average-rate rows, every commune of the year.
