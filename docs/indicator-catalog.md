# MVP indicator catalogue

**Status:** Phase 0 locked
**Scope decision:** 24 September 2026

This is the first public baseline. It keeps unlike measures separate:
aggregate activity is not household welfare, permits are not all immigration,
and recorded offenses are not all crime.

## Included baseline

| Page | Headline measures | Supporting views |
| --- | --- | --- |
| Economy and public finances | Real GDP per capita; employment; unemployment; public debt/GDP | None |
| Population and migration | Immigrant share; foreign-national share; first residence titles; valid-title stock | Immigrant and foreign-national counts |
| Safety | SSMSI recorded-offense categories with counts and compatible rates | Victims and persons “mis en cause” by French/foreign nationality |

The count series remain available because they answer a different question from
shares. They are supporting views, not additional headline judgements.

## Explicitly deferred

- Household median disposable income and poverty rate.
- Victimization survey measures.
- Total population and age structure as standardized products.
- Net migration and annual immigration entries; residence permits are not used
  as substitutes for these concepts.

These items remain deferred until an official source, calculation, comparable
time series, and presentation are selected.

## Machine-readable contract

The contract is maintained in src/france_dashboard/catalog.py and copied to
data/gold/indicator_catalog.json by make prepare-data. Every indicator contains
scope, measure_type, calculation, denominator, geography, time_coverage, and
limitations in addition to its label, unit, source, and notes.

## Legacy debt input

The local legacy file data/debt.csv has no verified source, extraction date,
unit method, or revision metadata. It is retired from the MVP and is not read
by the application or any pipeline. It must not be copied into bronze, silver,
gold, or a release. The authoritative debt measure for the baseline is the
Eurostat public-debt-to-GDP series.

## Definitions and safeguards

- Immigrant: person born abroad with foreign nationality at birth, whether or
  not French nationality was later acquired.
- Foreign national: resident without French nationality; this can include
  people born in France.
- First residence titles: an administrative annual flow, not immigrants,
  entries, or net migration. The June 2024 series excludes British nationals;
  the provisional 2025 publication includes them, so the break is explicit.
- Valid residence titles: an administrative stock at 31 December, not the
  immigrant population. The 2024 vintage excludes British nationals; the
  provisional 2025 vintage includes them.
- Recorded safety: police and gendarmerie records, not all incidents,
  victimization, convictions, or individual causation. Units and denominators
  vary by category.
- The SSMSI nationality characteristics release is a national supporting view
  that distinguishes French and foreign nationality for victims and persons
  “mis en cause”; it does not provide detailed countries of origin or regional
  cross-tabs, and suppressed small cells remain unavailable.
- The Insee population series has a flagged break around 2024 and the current
  2024 value is provisional. The dashboard does not connect incompatible
  segments across the break.

Every observation retains its source ID, release, retrieval time, status,
break ID, and notes. Source revisions create a new archived release instead of
silently overwriting history.


## International comparison view

The international view is separate from the France-only regional series. It compares only rows with a documented definition, unit, denominator, geography meaning, and annual or assessment-cycle reference period. It keeps the source release, retrieval time, status, original source entity, and coverage notes with every observation.

### Country identity and source scope

- The stable internal country codes are mapped in `src/france_dashboard/countries.py`. The dashboard displays `Taiwan (ROC)`, `South Korea`, and `China (PRC)` while retaining the source label in the export and comparison table.
- OECD `Chinese Taipei` is displayed as `Taiwan (ROC)`. OECD `B-S-J-Z (China)` is displayed as `China (PRC) — B-S-J-Z (selected jurisdictions)`; it must not be read as a national mainland-China score.
- Missing coverage remains missing. A country is not filled from a different source family just to make a chart look complete.

### Indicator families

| Family | Indicators | Method and limitation | Official source |
| --- | --- | --- | --- |
| Macroeconomy | GDP per capita (PPP), GDP growth, inflation, general-government gross debt/GDP | IMF WEO definitions and release vintages are retained. Years beyond the latest actual annual data are marked as estimates or projections. | [IMF WEO](https://data.imf.org/Datasets/WEO) |
| Labour | Unemployment rate; employment-to-population ratio | ILOSTAT 19th ICLS, total sex, age 15+. These are limited-comparability contextual indicators; source status and national source notes remain visible. | [ILOSTAT data](https://ilostat.ilo.org/data/?cat_mode=database) |
| Education systems | Primary, lower-secondary, and upper-secondary completion rates | UIS annual indicators are shown only where the requested country has an observation; qualifiers are preserved. | [UNESCO UIS data](https://www.uis.unesco.org/en/data) |
| PISA outcomes | Science, reading, mathematics scores; baseline proficiency share | OECD PISA 2025 is an assessment-cycle view, not an annual time series. Baseline proficiency is derived as 100 minus the published share below Level 2 across science, reading, and mathematics. No interpolation is performed. | [OECD PISA database](https://www.oecd.org/en/data/datasets/pisa-2025-database.html) |

The machine-readable international contracts are maintained in `src/france_dashboard/international.py`; ingestion and quality checks are in the corresponding pipeline modules. The CSV export includes `geography_name`, `source_entity`, `comparability`, and `reference_type` so downstream use can preserve the same scope decisions.

International crime, residence-permit, and immigration-origin comparisons remain excluded. The current French administrative sources do not become cross-country comparable merely by adding country selectors; such a feature requires a separate harmonized source and methodology review.
