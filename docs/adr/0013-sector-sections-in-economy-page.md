# ADR 0013: Sector sections in the "Économie" page

- **Status:** Accepted (2027-01-01)
- **Date:** 2027-01-01

## Context
The owner asked for a view of the economy by sector, starting with the car
industry. The "Économie" page exists, with the section `indicateurs` (GDP per
capita, unemployment, inflation, public debt). The top navigation fits on one
line at 1366 px with no spare width (measured on 2026-12-25, ADR 0005
implementation note).

## Decision
- Add two sections to `Page("economie", …)`, after `indicateurs`, each with a
  control that keeps its selection in the URL, like the other sections:
  `Section("secteurs", "Secteurs d’activité", "sector-code")` and
  `Section("automobile", "Industrie automobile", "car-comparison")`.
- The car industry is the first detail view. Another industry would be a new
  section of the same page, built on the same Gold rows (ADR 0014).
- No new tab and no home card in the first version. Because no tab is added,
  the ADR 0005 fallback (a shorter "International" label) is not needed.

## Consequences
- The existing URL `/economie/indicateurs` does not change.
- The Économie page gets a section bar like the other pages; it must be
  checked at 1366 px and 390 px.
- A reader looking for "Automobile" in the top bar will not find it; the home
  page "Économie" theme and the section bar are the entry points.

## Alternatives considered
- **A new "Secteurs" or "Automobile" tab:** clearer entry, but one more tab
  would make the bar scroll at 1366 px, and a car-only page lacks the context
  (other sectors, other countries) that makes its figures fair.
- **A section in "International":** the main reader question is French; the
  comparison with neighbours is one chart, not the subject.
