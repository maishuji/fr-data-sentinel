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
