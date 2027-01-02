# MVP indicator catalogue

**Status:** Phase 0 locked
**Scope decision:** 24 September 2026

This is the first public baseline. It keeps unlike measures separate:
aggregate activity is not household welfare, permits are not all immigration,
and recorded offenses are not all crime.

## Included baseline

| Page | Headline measures | Supporting views |
| --- | --- | --- |
| Economy and public finances | Real GDP per capita; employment; unemployment; HICP inflation; public debt/GDP | None (sector views added later: [economy sector indicators](#economy-sector-indicators)) |
| Population and migration | Immigrant share; foreign-national share; first residence titles; valid-title stock | Immigrant and foreign-national counts |
| Safety | SSMSI recorded-offense categories with counts and compatible rates; recorded homicide victims per 100,000 inhabitants | Victims and persons “mis en cause” by French/foreign nationality |
| Social assistance — RSA | Share of the resident population covered by RSA | Covered-person count; adult-beneficiary profiles; ten-year year-end presence and seniority; annual RSA exit share |
| Living standards and poverty | Filosofi 2 median living standard; poverty rate at 60% of metropolitan median | France métropolitaine, regions and departments; 2023 snapshot |
| Housing | Median house and apartment prices, and per m²; property tax for an unchanged home; voted-rate index | Mean prices; average tax rate; revaluation coefficient |
| National context series | Life expectancy at birth; EU-SILC at-risk-of-poverty rate; tertiary attainment (25–34); early leavers (18–24); housing cost overburden | Life expectancy of women and men |

The count series remain available because they answer a different question from
shares. They are supporting views, not additional headline judgements.

## Explicitly deferred

- Victimization survey measures.
- Age structure and a general-purpose total-population product.
- Net migration and annual immigration entries; residence permits are not used
  as substitutes for these concepts.

These items remain deferred until an official source, calculation, comparable
time series, and presentation are selected. The audited Insee population series
used for the RSA coverage rate is deliberately bounded to that calculation; it
does not make a general-purpose population product available. See the
[research roadmap](research-roadmap.md) for the proposed source-audit sequence
and candidate extensions; roadmap inclusion does not approve an indicator for
implementation.

## Living standards and poverty

The **Niveau de vie** tab (section **Revenus et pauvreté par territoire**) displays an Insee Filosofi 2 snapshot for income year 2023:

| Indicator | Definition | Geography and vintage |
| --- | --- | --- |
| `filosofi_median_living_standard` | Published median living standard in annual euros per consumption unit | France métropolitaine, regions and departments; 2023 |
| `filosofi_poverty_rate` | Published poverty rate at 60% of the metropolitan median | France métropolitaine, regions and departments; 2023 |

This is a single-vintage snapshot, not a trend. The 2021 Filosofi and 2023 Filosofi 2 methods are not comparable. Commune rates are not displayed because most are suppressed. Department labels use the 2026 department-code mapping from the official French geographic API (`geo.api.gouv.fr`); the Filosofi level and code remain preserved in the exported rows. The data are attributed to Insee under Licence Ouverte 2.0, with income year, source release and retrieval metadata retained; see the [source audit](filosofi-source-audit.md) and [research roadmap](research-roadmap.md).

## National context series

National annual series for France. Dataset codes, dimensions and units were
checked against the live Eurostat API on 15 December 2026. The archive starts in
2000, like the other Eurostat series of the project.

| Indicator | Eurostat dataset and filters | Unit | Values | Flags in this release |
| --- | --- | --- | --- | --- |
| `life_expectancy_birth_total`, `_women`, `_men` | `demo_mlexpec`; `age=Y_LT1`, `sex=T/F/M` | years | 2000–2024 | breaks 2012, 2014; 2023–2024 provisional |
| `hicp_inflation_rate` | `prc_hicp_ainr`; `unit=RCH_A_AVG`, `coicop18=TOTAL` | % annual average change | 2000–2025 | none |
| `at_risk_of_poverty_rate` | `ilc_li02`; `statinfo=MED_EI`, `rskpovth=B_60`, `unit=PC` | % of people in private households | 2000–2025, 2003 missing | breaks 2001, 2004, 2020, 2022 |
| `tertiary_attainment_25_34` | `edat_lfse_03`; `isced11=ED5-8`, `age=Y25-34` | % of people aged 25–34 | 2000–2025 | breaks 2003, 2013, 2014, 2021, 2024 |
| `early_leavers_18_24` | `edat_lfse_14`; `wstatus=POP`, `age=Y18-24` | % of people aged 18–24 | 2000–2025 | breaks 2003, 2013, 2014, 2021, 2024; definition differs since 2021 |
| `housing_cost_overburden_rate` | `ilc_lvho07a`; `rskpovth=TOTAL`, `age=TOTAL` | % of people in private households | 2004–2025, 2021 missing | breaks 2020, 2022 |

Every flag is kept in `status`. A break flag, or a change in the "definition
differs" flag, also sets `break_id`, so charts start a new segment there. A
break published on a year without a value moves to the next observed year.
Missing years stay absent; nothing is interpolated.

**Coverage.** Eurostat's metadata explain some of the breaks: EU-SILC added
Guadeloupe, Martinique, French Guiana and Réunion in 2022 (Mayotte is excluded);
the Labour Force Survey added those four departments in 2014 and Mayotte in 2024;
mortality data exclude Saint-Barthélemy from 2012 and include Mayotte from 2014.
The reason for the other breaks was not established.

**Inflation.** `prc_hicp_aind` is frozen since February 2026, so the series uses
its ECOICOP version 2 successor, `prc_hicp_ainr`. The international view keeps the
IMF WEO series `international_inflation`. Over 2000–2025 the two agree for France
within rounding (largest gap 0.041 points; Eurostat publishes one decimal). They
are not merged: the WEO file also holds projections from 2026.

**Two poverty rates, not interchangeable.** `at_risk_of_poverty_rate` is a survey
estimate (EU-SILC) with a national median threshold; its year is the survey year
and incomes are those of the previous calendar year. `filosofi_poverty_rate` comes
from tax and social records and is labelled by income year. Do not subtract,
average or chain them.

### Homicide rate

`homicide_victims_rate` is calculated by the project from archived sources:

```text
SSMSI homicide victims recorded in year N, sum of the 18 regions
/ Insee total population at 1 January N (series 001641586) × 100,000
```

- **Population series.** Insee series 001641586 (total population at
  1 January, Mayotte included since 2014) is active and revised. It replaced
  the monthly series 001641607, which Insee stopped in November 2025; the
  two match for 2018–2022, and 001641586 carries the later revisions for
  2023 onward. Provisional population years make the rate provisional. An
  older Bronze archive without 001641586 falls back to 001641607.

- **Numerator: coherent.** All 18 regions have a count for every year. Their sum
  equals the national total in the SSMSI victims file for 2016–2024. For 2025 the
  regional file (25 June 2026) gives 975 and the older victims file
  (29 January 2026) gives 998; the later file is used.
- **Regional denominators: not coherent.** The SSMSI file repeats the 2023 census
  population for 2024 and 2025, and the 2017 population for Mayotte in every year.
  The existing "France (somme des régions)" aggregate of `recorded_safety`
  therefore mixes population years, as its `denominator_year` states. It is
  unchanged.
- **Denominator used.** The Insee series covers the same territory, Mayotte
  included, with one value per year. It is archived from 2018, so 2016 and 2017
  are omitted. The 2023–2025 populations are provisional, and so are those rates.
- **Effect.** The two methods differ by less than 0.5%: 1.421 against 1.426 per
  100,000 in 2025.
- **Scope.** SSMSI includes intentional assaults resulting in death and excludes
  attempts. Eurostat's intentional-homicide series (`crim_off_cat`) is narrower:
  882 victims and 1.28 per 100,000 in 2024, against 976 and 1.43 here.

## Housing indicators

The Logement page (see the [housing PRD](prd/housing.md)) uses DGFiP files
that are aggregated before they reach Gold: no single sale is kept
([ADR 0006](adr/0006-department-map-and-privacy.md)). Each indicator's
contract is in `src/france_dashboard/catalog.py`.

Units, years and scope (`included` or `supporting`) are in that contract and
in `data/gold/indicator_catalog.json`; this table only says what each one is.

| Indicator | Source | What it measures |
| --- | --- | --- |
| `housing_house_median_price`, `housing_apartment_median_price` | DVF | Median sale price |
| `housing_house_median_price_m2`, `housing_apartment_median_price_m2` | DVF | Median price per m² of built surface |
| `housing_house_mean_price`, `housing_apartment_mean_price` | DVF | Mean sale price, for the table and the CSV |
| `housing_tfpb_owner_index` | REI and HICP | Property tax on an unchanged home, 2022 = 100 |
| `housing_tfpb_rate_index` | REI | Total voted rate, 2022 = 100 |
| `housing_tfpb_average_rate` | REI | Tax product over net base |
| `housing_revaluation_coefficient` | Eurostat monthly HICP | Yearly revaluation of rental values |

- **Sales ([ADR 0003](adr/0003-sale-scope-and-aggregation.md)).** Only sales of
  a single house or a single apartment count, outbuildings and land included;
  sales of several properties and commercial premises are excluded. Houses
  and apartments are never pooled. Medians are computed from the pooled sales
  of each level, never as a median of medians.
- **Publication threshold.** A France, region or department value is published
  only from 30 sales; the count and the interquartile range come with it, and
  fewer than 100 sales are flagged.
- **Coverage.** DVF does not cover Bas-Rhin, Haut-Rhin and Moselle (land
  register of Alsace-Moselle) or Mayotte, so the France figure is "France hors
  Alsace, Moselle et Mayotte" (`FRANCE-DVF`) and Grand Est has no regional
  price.
- **Property tax ([ADR 0004](adr/0004-owner-tax-burden-index.md)).** The owner
  index follows the tax on a home that does not change: cumulative revaluation
  coefficients since 2023 times the change in the total voted rate. Only
  communes present in every year since 2022 count, weighted by their 2022 net
  base. It is not a household's bill, and it excludes the household-waste
  tax (TEOM).
- **Revaluation coefficient ([ADR 0007](adr/0007-revaluation-coefficient-from-hicp.md)).**
  Recomputed from the November HICP as article 1518 bis of the tax code
  defines it, and checked against the published values.
- **Not a price index.** A median follows what sells each year; a change in
  the mix of homes moves it without any change in prices.

## Economy sector indicators

The Économie page sections `secteurs` and `automobile` (see the
[economy sectors PRD](prd/economy-sectors.md)) use Eurostat national accounts
and short-term statistics ([ADR 0014](adr/0014-value-added-from-eurostat-national-accounts.md),
[ADR 0015](adr/0015-monthly-output-index-as-fresh-signal.md)). Each
indicator's contract is in `src/france_dashboard/catalog.py`.

| Indicator | Source | What it measures |
| --- | --- | --- |
| `economy_sector_value_added_share` | `nama_10_a10` | Share of an A*10 sector in gross value added, current prices |
| `car_industry_value_added_share` | `nama_10_a64` | Share of division C29 in gross value added, current prices |
| `car_industry_employment_share` | `nama_10_a64_e` | Share of division C29 in total employment (persons) |
| `car_industry_production_index` | `sts_inpr_m` | Volume of C29 output, 2021 = 100, seasonally and calendar adjusted |

- **Same country, same year.** Each share divides the industry by the total
  (`TOTAL`) of the same country, year and release; the row keeps both in
  `count` and `denominator_value`, and the flags of the total in
  `denominator_status`.
- **Partition.** Publication is blocked unless the ten A*10 sectors add up
  to the total within 0.1 %; manufacturing (`C`) is part of industry (`B-E`) and is not added again.
- **Missing values.** A value absent from the source is kept only when a flag
  explains it (the five flags listed in PRD D5, such as confidential or not
  available); a provisional or break flag never excuses a gap. A break opens a new segment on the charts.
- **Not GDP, not volume.** Value added excludes net taxes on products, and a
  share at current prices can fall while output holds. The monthly index is a
  volume, not a share.

## Education and nationality indicators

The **Population** tab (section **Nationalité des enfants scolarisés**) implements two weighted Insee census proxies:

| Indicator | Definition | Geography and vintage |
| --- | --- | --- |
| `education_primary_age_foreign_share` | Foreign-national share among enrolled children aged 6–10 | France and region of residence; RP 2021 |
| `education_lower_secondary_age_foreign_share` | Foreign-national share among enrolled children aged 11–14 | France and region of residence; RP 2021 |

These age groups approximate primary and lower-secondary ages but are **not**
actual school levels: the public census file reports enrolment and age, not the
level or establishment. Geography is the child's residence, not school location.
The denominator and weighted numerator are retained in the data exports. The
2021 census provides a snapshot, not an annual time series.

`INATC` distinguishes only current French and foreign nationality. It cannot
support breakdowns by country or world region, and must not be interpreted as
ethnicity, family origin, birthplace, immigrant or descendant status, home
language, or allophone/UPE2A status. No school-level result is available. See
[the source audit and technical notes](primary-pupil-nationality.md) for the
RERS/DEPP findings, formulas, scope and limitations.

## Social assistance indicators

The France-only **Social assistance — RSA** section is implemented from two
audited DREES workbooks, the DREES ENIACRAMS trajectory CSV, and Insee BDM
population series `001641607`. Strict preparation requires all four sources,
validates their contents before Bronze replacement, and publishes:

- `rsa_covered_population_share`: covered people at 31 December N divided by the
  Insee resident population at 1 January N+1, with separate denominator lineage;
- `rsa_covered_population_count`: people covered by an RSA recipient household
  at 31 December, including the recipient, partner and dependants;
- `rsa_recipient_profile_share`: adult-beneficiary distributions by sex and by
  sex and family configuration, retaining category counts and the adult
  beneficiary denominator;
- `rsa_minima_presence_years_10y_mean`: mean number of the previous ten year-ends
  with any social minimum among RSA beneficiaries aged 35–64;
- `rsa_minima_continuous_seniority_10y_mean`: mean number of immediately
  preceding consecutive year-ends with any social minimum, capped at ten, among
  RSA beneficiaries aged 35–64;
- `rsa_exit_share_1y`: share of RSA beneficiaries aged 17+ who leave the scheme
  between two 31 December observations.

The share uses one Insee snapshot updated on 28 November 2025. January 2018–2022
observations are definitive and January 2023–2025 observations are provisional.
The wording remains "share of the population covered by RSA", not "receiving
RSA": recipients, adult beneficiaries and covered people are distinct concepts.

A complete monthly national mean duration on RSA and a distribution by
"reason" are not available in the public aggregates checked for this plan. The
two ten-year measures observe social-minimum presence only at year-end and may
include a minimum other than RSA; the exit measure compares two year-ends.
Orientation delay, orientation body and CER action categories must not be
relabelled as duration or reason for entering RSA. See the
[RSA source and implementation notes](social-assistance.md) for sources,
definitions, breaks, quality gates and remaining work.

## Machine-readable contract

The contract is maintained in src/france_dashboard/catalog.py and copied to
data/gold/indicator_catalog.json by make prepare-data. Every indicator contains
scope, measure_type, calculation, denominator, geography, time_coverage, and
limitations in addition to its label, unit, source, and notes.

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
  cross-tabs, and suppressed small cells remain unavailable. The dashboard's
  foreign share is foreign / (French + foreign) for the same year, category and
  population group, and is left missing unless both counts are published. The
  2026-01-29 files and their metadata list only French and foreign values: there
  is no unknown-nationality group, and the treatment of unknown cases is not
  documented. In these files the two groups add up to the published total for
  every year and category where both are released. SSMSI states that the sum of
  homicides in the file does not match the published national total, which is
  authoritative. The resident-population context line is
  `foreign_population_share`, matched by exact year without extrapolation. The
  share is neither a risk ratio nor an offending rate: recorded people may be
  non-residents, who are outside the resident population.
- The Insee population series has a flagged break around 2024 and the current
  2024 value is provisional. The dashboard does not connect incompatible
  segments across the break.

## Opinion surveys

The France dashboard includes three monthly Insee Camme opinion-balance series:
`survey_consumer_confidence`, `survey_price_expectations`, and
`survey_unemployment_expectations`. The current audited BDM SDMX snapshot spans
1987-01 to 2026-09 (477 monthly observations per series). They are seasonally
adjusted balances (`SO`), not percentages, price inflation, or measured
unemployment. They describe opinions/expectations among households in
metropolitan France. The application keeps survey provenance in the observation
exports and displays the source and methodological limits next to the chart.
See [survey research and implementation notes](surveys.md) for series IDs,
archive/rebuild procedure, and the deferred CEVIPOF investigation.

Every observation retains its source ID, release, retrieval time, status,
break ID, and notes. Source revisions create a new archived release instead of
silently overwriting history.


## International comparison view

The international view is separate from the France-only regional series. It compares only rows with a documented definition, unit, denominator, geography meaning, and annual, irregular-estimate, or assessment-cycle reference period. It keeps the source release, retrieval time, status, original source entity, and coverage notes with every observation.

### Country identity and source scope

- The stable internal country codes are mapped in `src/france_dashboard/countries.py`. The dashboard displays `Taiwan (ROC)`, `South Korea`, and `China (PRC)` with TW source entities also normalized to exactly `Taiwan (ROC)` in tables and exports.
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

### Births, deaths and natural change

| Indicator ID | Unit | Source profile |
| --- | --- | --- |
| `international_birth_rate` | per 1,000 inhabitants | WDI eight countries + MOI TW |
| `international_death_rate` | per 1,000 inhabitants | WDI eight countries + MOI TW |
| `international_natural_change_rate` | per 1,000 inhabitants | WDI birth minus death rate, compatible vintage; MOI published rate |
| `international_births` | persons | Eurostat six countries + MOI TW |
| `international_deaths` | persons | Eurostat six countries + MOI TW |
| `international_natural_change` | persons | Published births minus deaths, Eurostat/MOI |

Scope: FR DE NL SE DK GB JP KR TW, annual since 2000. JP/KR volumes are
unavailable, not inferred from rates or silently omitted. The audited snapshot
covers WDI 2000–2024 and Eurostat/MOI 2000–2025; these are not hardcoded common
years. The UI recomputes the latest common non-null year for the indicator,
selected countries and range. No intersection means an explicit empty table;
an explicitly selected year may show a partial comparison with missing-country
notices. Curves split at annual gaps and reported breaks; zero is a valid value.

WDI uses estimated mid-year population and does not distinguish primary
observations from estimates per point. MOI describes registered events/population,
with possible registration delays and an unconfirmed exact rate denominator.
Eurostat national residence fields differ; France includes Mayotte from 2014.
The UI displays actual row source IDs and their official links, not just the
indicator's default source. Rates retain three decimal places for display.
Natural change excludes migration/adjustments; birth rates are not fertility;
crude death rates are not age-standardized health comparisons.

All displayed/exported TW country names, including `source_entity`, are exactly
`Taiwan (ROC)`. Original labels remain only in raw provenance. See
[the source audit](demography-sources.md) for coverage and outstanding checks.

### Addiction-related use indicators

| Indicator ID | Population / unit | Scope and method |
| --- | --- | --- |
| `addiction_current_smoking_share` | Both sexes, ages 15+, % | WHO-standard age-adjusted modelled current smoked-tobacco prevalence, daily and non-daily; irregular estimates with source uncertainty bounds; projections excluded |
| `addiction_recorded_alcohol_per_adult` | Ages 15+, litres of pure alcohol per person per year | WHO recorded consumption, all beverage types; may include imputation; not unrecorded or total estimated consumption |
| `addiction_taiwan_current_cigarette_smoking_share` | Ages 18+, % | Taiwan (ROC) HPA national cigarette-smoking context, adjusted to the 2000 Taiwan population; 2013–2018; `supporting` and `not_comparable` with WHO |
| `addiction_drug_dependence_mortality_rate` | All ages and sexes; age-standardised registered deaths per 100,000 | Eurostat ICD-10 drug dependence/toxicomania (F11–F16, F18–F19); FR, DE, IT, ES, GB, BE, NL, SE, DK, CH and PL; 2011–2023 snapshot; limited European cohort; not all drug-induced deaths |
| `addiction_alcohol_use_disorder_crude_mortality_rate` | All ages and sexes; modelled crude deaths per 100,000 | WHO GHE 2023 cause 860; 14 countries including JP/KR/CN, Taiwan (ROC) unavailable; benchmark years 2000, 2010, 2015, 2019–2023; not disorder prevalence or age-standardised mortality |
| `addiction_drug_use_disorder_crude_mortality_rate` | All ages and sexes; modelled crude deaths per 100,000 | WHO GHE 2023 cause 870; same 14-country cohort and benchmark years; distinct from Eurostat TOXICO and not a direct all-drug-induced-death rate |

The WHO extracts cover FR, DE, IT, ES, GB, BE, NL, SE, DK, CH, PL, JP, KR and CN.
TW remains selectable with explicit missing WHO values, never replaced by CN or
an incompatible national survey. First-entry country defaults prioritize
France, Japan, South Korea and Taiwan (ROC); subsequent user choices are kept.
All 15 registered countries have an explicit indicator-coverage matrix.

Smoking and alcohol consumption describe use, not dependence or an addiction
score. WHO GHE cause-specific mortality is modelled crude mortality, not
alcohol-/drug-use-disorder prevalence. The separate Eurostat mortality series
concerns deaths registered under a specific dependence/toxicomania cause group;
it is not a proxy for overdose or all drug-induced deaths. These mortality
measures are not interchangeable; Eurostat flags and WHO country/area codes and
release vintage are retained. Drug-use prevalence, disorder prevalence and
problem-gambling prevalence remain deferred; they are not inferred from
consumption or mortality.

The table uses the latest non-null year common to every selected country within
the year range. With no shared year, an explicit period can show partial data
and missing-country rows; latest observations are never substituted. WHO
smoking uses unconnected points and uncertainty bars. Annual alcohol and HPA
curves split at gaps and source-identity changes. The national HPA indicator is
isolated, not overlaid with WHO smoking. The Eurostat indicator is a separate
11-country European cohort; Japan, Taiwan (ROC), South Korea and China remain
explicitly unavailable for that measure. The two WHO GHE mortality indicators
cover 14 countries including Japan and South Korea, but not Taiwan (ROC). They
are benchmark-year series and are not represented as annual or age-standardised
comparisons. No measure is expanded to a full 15-country cohort by substituting
another country's data.

Schema `common-observation-v2` adds `value_lower`, `value_upper` and
`measure_type` without removing existing columns. The generated catalogue
includes the addiction contracts, and CSV exports preserve definitions, source
notes, API update/extraction timestamps and uncertainty. API `Date` is not a
verified publication date. See the [addiction source audit](addiction-sources.md)
for snapshot coverage, sample checks, source access and reuse restrictions, including deferred drug-use, disorder and gambling indicators.
