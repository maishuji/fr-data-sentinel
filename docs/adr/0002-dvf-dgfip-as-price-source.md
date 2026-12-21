# ADR 0002: DGFiP DVF files as the price source, archived at every release

- **Status:** Accepted (2026-12-22)
- **Date:** 2026-12-19
- **Evidence:** [source audit § 1](../housing-source-audit.md#1-dvf-demandes-de-valeurs-foncières-dgfip)

## Context
"Cadastre" files hold no prices. Sale prices are published by the DGFiP as DVF
(Demandes de valeurs foncières): a rolling window of about five years, replaced
in full at each semi-annual release. Derived versions exist: Etalab geo-DVF
(adds a mutation id and coordinates, lags the release, keeps no retired years),
Statistiques DVF (DINUM, ready-made monthly medians with its own filters), and
private series (Terralyse).

## Decision
- Use the DGFiP files as the only primary source for price levels.
- Archive every release in Bronze (one file per year and release, SHA-256),
  so the history grows beyond the five-year window.
- Use geo-DVF and Statistiques DVF as cross-checks in tests and in the audit,
  never as published values. Private series are not used.

## Consequences
- History before 2021 S2 is not available from DVF; the long-term trend comes
  later from the Notaires-Insee index (PRD milestone M6).
- The fetch step must be run at each release (April and October) or the
  retired year is lost.
- Licence Ouverte 2.0 plus the DGFiP terms of use apply: no re-identification,
  no indexing of raw rows (see ADR 0006).

## Alternatives considered
- **geo-DVF as primary:** easier key, but it lags the release, keeps no
  retired years and adds a processing layer we cannot audit.
- **Statistiques DVF only:** no work, but only 10 semesters, its own filters,
  and monthly medians that cannot be combined into an annual median.
