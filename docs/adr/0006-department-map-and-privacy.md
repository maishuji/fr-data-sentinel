# ADR 0006: Department map and privacy limits

- **Status:** Accepted (2026-12-22)
- **Date:** 2026-12-19
- **Evidence:** [source audit § 4](../housing-source-audit.md#4-contours-carte)

## Context
DVF rows describe individual sales. The DGFiP terms forbid re-identifying
people and indexing the rows by external search engines. The map must also run
on a Raspberry Pi.

## Decision
- **Lowest level shown: the department.** No commune, street, parcel or address
  view, and no search by any of them.
- Raw DVF is read only during data preparation. Gold, the demo and the app hold
  aggregates with their n; cells under n = 30 are not published.
- Map: "Contours administratifs" 2026, departments at 1000 m generalization
  (338 KB, ODbL, from IGN ADMIN EXPRESS), with attribution. Departments without
  DVF are hatched "non couvert", never filled as zero. Overseas departments get
  insets or rely on the table beside the map.
- Every map has the table beside it, the year visible, and n and the exact
  value on selection. Area is not weight: the ranking bar chart sits next to
  the map.

## Consequences
- The ODbL file is committed with its own licence notice and attribution
  (PRD decision 1).
- Questions about a single town cannot be answered on this page.

## Alternatives considered
- **Commune map:** many communes have fewer than 30 sales a year, and it
  raises the re-identification risk.
- **100 m boundaries:** 2.75 MB for no visible gain at department scale.

## Implementation notes (M4, 2026-12-25)
- The boundary file is committed in `src/france_dashboard/geo/` with its
  ODbL notice. The app keeps the 96 metropolitan departments and rounds the
  coordinates to 0.01° (about 1 km): 258 KB in the figure.
- The map is sent once; changing the type, measure or year patches its
  values only (about 15 KB instead of 260 KB).
- Alsace-Moselle is drawn in grey, not hatched: Plotly choropleths have no
  fill pattern. The grey (`#8c959d`) has a 2.7:1 contrast with the
  lightest blue, so it never reads as the cheapest department; it has the
  lightness of the mid blue, so hue, hover and subtitle tell them apart. Every
  metropolitan department without a value is grey too: not covered, under
  30 sales, or no row. Its hover names the department and the reason. The
  subtitle and a table row (department or region level) say « non couvert
  par DVF ».
- The map always has two traces, even with no housing data (the demo), so
  that every selection can be patched in; with no value it shows the
  empty-data message.
- The boundary attribution is drawn on the map, so it stays on a
  downloaded image.
- Overseas departments are not drawn; they are in the ranking and the table,
  as this ADR allows.
- The colour range runs from the 5th to the 95th percentile, so Paris and a
  few other departments do not flatten the others; the subtitle gives the
  value of the darkest shade.
- The table sits under the map and the ranking; on wide screens the map and
  the ranking are side by side.
