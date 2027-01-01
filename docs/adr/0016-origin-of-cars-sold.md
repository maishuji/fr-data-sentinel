# ADR 0016: Origin of cars sold in France deferred

- **Status:** Accepted (2027-01-01)
- **Date:** 2027-01-01

## Context
The owner wants to see the part of French groups (Renault, Stellantis) and the
rise of Chinese brands. Three different measures are often mixed:
1. **Brand of the cars sold in France.** Figures are published by the
   manufacturers' association PFA with AAA Data and quoted by the press (for
   2025, Renault group 26.4 % and Stellantis 25.8 % of new passenger cars,
   reported on 1 January 2026). Shares of "Chinese brands" in the press use
   different lists of brands and periods, so they are not quoted here. PFA
   puts most Chinese brands under "Autres". The SDES open data on
   registrations gives totals and energy types, not brands, as far as checked
   on 2027-01-01.
2. **Cars built in France**, whatever the brand (PFA: about 1.46 million
   vehicles in 2025). A French brand is not a car built in France: many
   Peugeots are built in Spain, Slovakia or Morocco, and Stellantis is
   registered in the Netherlands.
3. **Imports by partner country** (Eurostat Comext, HS 8703, open; update of
   16 December 2026). Imports declared in France with China as country of
   origin were worth 15 M€ in 2019 and 349 M€ in 2025, against 10.4 G€ of
   imports from Germany in 2025. Cars cleared in another member state arrive
   as intra-EU trade from that state, so this understates Chinese origin.

## Decision
- Leave brand shares out of the first version. Do not scrape press releases
  or use data whose licence does not allow reuse.
- Keep the three measures separate in any future view, with their names
  ("marque", "fabriqué en France", "importations depuis"), never merged into
  one "French share".
- Milestone M5 adds one measure once a reusable source is confirmed. Customs
  imports by partner is the open candidate, with its transit caveat
  (PRD section 9, item 3).

## Consequences
- The first version does not answer "what share of cars sold are Chinese".
  The `automobile` note says why and where the figures are published.

## Alternatives considered
- **Use PFA monthly press figures:** the most cited numbers, but no open
  licence found and no brand detail for Chinese makers.
- **Registrations file (RSVERO) by brand:** not published as open data, as
  far as checked.
