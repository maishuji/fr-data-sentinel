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
