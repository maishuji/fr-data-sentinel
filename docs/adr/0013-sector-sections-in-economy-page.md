# ADR 0013: Sector sections in the "Économie" page

- **Status:** Proposed
- **Date:** 2027-01-01

## Context
The owner asked for a view of the economy by sector, starting with the car
industry. The "Économie" page has one section (`indicateurs`: GDP per capita,
unemployment, inflation, public debt). The navigation has ten tabs and fits on
one line at 1366 px with about no margin left (ADR 0005 implementation note).

## Decision
- Add two sections to `Page("economie", …)`, after `indicateurs`:
  `Section("secteurs", "Secteurs d’activité")` and
  `Section("automobile", "Industrie automobile")`.
- The car industry is the first detail view. Another industry would be a new
  section of the same page, built on the same Gold rows (ADR 0014).
- No new tab and no home card in the first version.

## Consequences
- The existing URL `/economie/indicateurs` does not change.
- The Économie page becomes a section page like the others; its section bar
  must be checked at 1366 px and 390 px.
- A reader looking for "Automobile" in the top bar will not find it; the home
  page "Économie" theme and the section bar are the entry points.

## Alternatives considered
- **A new "Secteurs" or "Automobile" tab:** clearer entry, but an eleventh tab
  would make the bar scroll at 1366 px, and a car-only page lacks the context
  (other sectors, other countries) that makes its figures fair.
- **A section in "International":** the main reader question is French; the
  comparison with neighbours is one chart, not the subject.
