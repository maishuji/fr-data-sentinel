# ADR 0003: Sale scope, mutation key and aggregation

- **Status:** Accepted (2026-12-22)
- **Date:** 2026-12-19
- **Evidence:** [source audit, mutation key](../housing-source-audit.md#clé-de-mutation-et-règle--un-seul-bien-)

## Context
Raw DVF has no mutation id. A sale spans several lines (per property, per
parcel and per land-use type), and each line repeats the price of the whole
sale. Counting lines, or mixing several properties in one price, gives wrong
medians.

## Decision
- **Key:** date, nature, value, commune and disposition number, built in the
  pipeline. The two disagreement cases with geo-DVF found in the audit (one
  deed with several dispositions; two sales with the same price, day and
  commune) become test fixtures; the final rule is fixed in milestone M2.
- **Property count:** a property is a distinct (built surface, rooms, first
  lot) inside the sale, not a line.
- **Scope:** nature `Vente` only (no VEFA, exchange, auction, expropriation or
  building land); exactly one `Maison` or one `Appartement`; no other built
  premises; outbuildings (`Dépendance`) allowed; value above 1,000 €.
- **Measures:** median price and median €/m², with n, quartiles and mean
  (table and CSV only). Houses and apartments are never pooled.
- **Aggregation:** region and France medians come from the pooled sales, not
  from an average of department medians.
- **Thresholds:** publish when n ≥ 30, flag n < 100.

## Consequences
- The label is "prix médian des ventes de maisons" (land included), not "prix
  d'une maison". Medians are not quality-adjusted: a change in the mix of sales
  moves them.
- The 2024 audit figures become regression values for the pipeline.

## Alternatives considered
- **Mean:** asked for first, but a few very expensive sales pull it up; kept
  in the table.
- **Multi-property sales split by surface:** no price per property exists in
  DVF; any split would be invented.
