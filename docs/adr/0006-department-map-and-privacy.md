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
