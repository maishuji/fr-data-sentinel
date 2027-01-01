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

## Implementation notes (M3, 2027-01-01)
- Layouts, figures and tables: `src/france_dashboard/economy_sectors_page.py`.
  The routes, callbacks and CSV downloads are wired in `app.py`; the two
  sections are declared in `src/france_dashboard/routing.py`.
- `secteurs`: grouped bars for 1995 (hatched) and the latest year (solid),
  with short axis labels and the official name in the hover, then the chosen
  sector over time (`sector-code`, default `B-E`). A "Voir aussi" link leads
  to the World Bank shares of GDP on `/international/economie`, and that page
  links back.
- `automobile`: the C29 share of value added and of employment for France,
  Germany, Spain and Italy, or France alone (`car-comparison`, default
  `voisins`); a table with the C29 amount and the total it is divided by;
  then the monthly index over the 36 calendar months up to the last published
  month, with the averages of complete years in the note. The source note
  gives one Eurostat update date per dataset.
- A value the source flags as not published leaves a gap in the charts (the
  line is never drawn across it) and reads "non publié" in the tables.
- Without Gold data, each section shows an empty chart instead of failing
  (tests in `tests/test_economy_sectors_ui.py`).
- Layout check on 2027-01-01 with headless Chromium at 1366 px: the top
  navigation still fits on one line and the section bar shows the three
  sections. The headless capture collapses charts filled by callbacks, and
  at 390 px it cuts every page, including existing ones, so the narrow layout
  still needs a check in a real browser.
