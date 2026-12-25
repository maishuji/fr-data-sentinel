# ADR 0005: A distinct "Logement" page

- **Status:** Accepted (2026-12-22)
- **Date:** 2026-12-19

## Context
The owner asked for a separate page. Three independent reviews (navigation,
recruiter view, data and method) recommended the same. "Niveau de vie" already
has "Coût du logement", the Eurostat housing cost overburden rate.

## Decision
- Add `Page("logement", "Logement")` after `niveau-de-vie`, with sections
  `prix`, `taxe-fonciere` and `prix-et-taxe`.
- Keep "Coût du logement" in Niveau de vie: it is an EU-SILC burden ratio for
  renters and owners, which belongs with income and poverty. Add "voir aussi"
  links both ways.
- Add a home theme "Logement" with two cards.
- If the tenth tab makes the navigation scroll at 1366 px, rename the tab
  "International et comparaisons" to "International" (same URL).

## Consequences
- No URL changes for existing pages.
- One more tab; the layout must be checked at 1366 px and 390 px.

## Alternatives considered
- **A section in Niveau de vie:** fewer tabs, but the page would mix market
  prices and tax with household income measures.
- **Move "Coût du logement" to Logement:** breaks an existing URL and mixes a
  household ratio with sale prices.

## Implementation notes (M4, 2026-12-25)
- Page `logement` after `niveau-de-vie`, sections `prix`, `taxe-fonciere`
  and `prix-et-taxe`; home theme « Logement » with the house and apartment
  median prices (France hors Alsace, Moselle et Mayotte).
- « Voir aussi » links both ways with Niveau de vie › Coût du logement.
- Navigation at 1366 px, measured in Chromium: the bar is 1 172 px wide and
  its content 1 172 px, so it stays on one line with the « International et
  comparaisons » label unchanged (PRD P7). At 390 px the bar scrolls, as
  before.
- `prix-et-taxe` uses one axis: every series is an index, base 100 in 2022.
  The inflation reference is the annual average HICP (Eurostat), chained
  from 2022.
