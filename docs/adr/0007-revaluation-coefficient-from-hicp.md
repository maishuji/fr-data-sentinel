# ADR 0007: Revaluation coefficient computed from HICP

- **Status:** Accepted (2026-12-22)
- **Date:** 2026-12-19
- **Evidence:** [source audit § 3](../housing-source-audit.md#3-coefficient-de-revalorisation-des-valeurs-locatives)

## Context
Since 2018, article 1518 bis of the CGI sets the yearly revaluation of
cadastral bases from the November HICP (N-1 over N-2, rounded to three
decimals, floored at 1). The BOFiP gives the formula, not a table of values.
Published values were found for 2022 to 2026 only.

## Decision
- Fetch the Eurostat HICP for France (`prc_hicp_minr`, `coicop18=TOTAL`, index
  2015 = 100) and compute the coefficient with the BOFiP formula. The audit used
  `prc_hicp_midx`, which stopped in December 2025 when Eurostat moved to
  ECOICOP 2; both give the same values, and the 2025 = 100 index gives the same
  coefficients too (checked 2018–2027).
- Store the published values (2022: 1.034, 2023: 1.071, 2024: 1.039,
  2025: 1.017, 2026: 1.008) with their source, and fail the build if a computed
  value differs.
- The page starts in 2022, so earlier years are not published until an official
  text confirms them (2020 in particular, where the taxe d'habitation used a
  different rate).

## Consequences
- A future change of the HICP base year must be tested: the formula is a ratio,
  but rounding could move a value by 0.001.
- The coefficient also gives the inflation reference context on the comparison
  chart.

## Alternatives considered
- **Hard-code the coefficients:** simpler, but unverifiable and silent when a
  value is wrong.
