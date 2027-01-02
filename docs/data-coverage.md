# Data coverage by domain

What each part of the dashboard covers, and what it does not. Definitions are in
the [indicator catalogue](indicator-catalog.md); commands for a complete refresh
are in [Running and refreshing the dashboard](operations.md).

## Where each domain appears

| Tab | Sections |
| --- | --- |
| Accueil | Linked cards grouped by theme |
| Économie | Indicateurs; Secteurs d’activité; Industrie automobile |
| Niveau de vie | Revenus et pauvreté par territoire; Évolution de la pauvreté; Coût du logement; Aides sociales (RSA) |
| Logement | Prix de vente; Taxe foncière; Prix et taxe |
| Société | Espérance de vie; Niveau d’études |
| Population | Population et immigration; Nationalité des enfants scolarisés |
| Sécurité | Faits enregistrés; Victimes et mis en cause par nationalité |
| Opinions | One page with seven series |
| International et comparaisons | Pays (economy, demography, addictions); Religion; Deux séries françaises |
| Sources et méthodes | Méthode et provenance; Disponibilité des données |

The change shown on a card covers ten years at most. It starts after the latest
break, missing year or definition change, and is omitted when only one
observation follows.

## First baseline

- Eurostat annual general-government debt as a share of GDP, real GDP per capita, unemployment for ages 15–74, and the employment rate for ages 20–64.
- Insee annual immigrant and foreign-national population counts and shares. Immigrant status is based on birthplace and nationality at birth; foreign-national status is based on current nationality. The source marks 2024 as a series break and the latest figure as provisional. Historical geographic coverage also changes before 2014.
- Interior Ministry first residence-title flows and valid-title stocks from the June 2024 publication, plus provisional 2025 values from the June 2026 publication, whose scope adds British nationals and is marked as a break. These are administrative measures for defined groups and are not counts of all immigrants or net migration.
- SSMSI annual regional recorded-crime indicators from 2016 through 2025. Categories use different count units; the source's per-thousand denominator can be residents or dwellings, depending on the indicator. Its reference year can vary by region.
- DREES annual RSA counts and adult-beneficiary profiles for France from 2017 through 2024. The count covers recipients, partners and dependants; profile shares cover adult beneficiaries only. The covered share of the population uses a separately sourced Insee denominator. Trajectory indicators count year-ends, not months: no mean duration on RSA or reason for entering it is inferred.

Downloaded releases, their retrieval metadata, and SHA-256 hashes are stored under `data/bronze/`. Normalized observations are written to `data/silver/`, and the app-facing gold table is written to `data/gold/` with a content-derived dataset version. Processed observations include source IDs, release details, units, denominators, and caveat notes. Source definitions and limitations are documented in the app, the public [indicator catalogue](indicator-catalog.md), and the generated `data/gold/indicator_catalog.json`.

The dashboard is descriptive. Recorded crime is not all crime, “mis en cause” is not equivalent to conviction, and an aggregate relationship between two series does not establish causation. Comparative charts stop before a flagged break in either series, and time-series charts separate observations at reported breaks or gaps longer than the source’s expected cadence.

## National context series

Eight Eurostat series and one calculated rate complete the baseline. Dataset
codes, filters and flags are in the [indicator catalogue](indicator-catalog.md#national-context-series).

- **Économie:** annual average HICP inflation, 2000–2025.
- **Société:** life expectancy at birth for everyone, women and men, 2000–2024;
  tertiary attainment at ages 25–34 and early leavers at ages 18–24, 2000–2025.
- **Niveau de vie:** EU-SILC at-risk-of-poverty rate, 2000–2025 without 2003, and
  housing cost overburden rate, 2004–2025 without 2021. The poverty rate is not
  interchangeable with the Filosofi rate.
- **Sécurité:** recorded homicide victims per 100,000 inhabitants, 2018–2025.

Lines stop at each break, missing year or definition change. Charts with more
than two of them list the years under the title.

**Homicide rates.** For France, the chart uses `homicide_victims_rate`: the sum of
the SSMSI regions over the Insee population on 1 January of the same year. For a
region, it multiplies the SSMSI rate per 1,000 by 100; the CSV also keeps the
published value and unit in `source_value` and `source_unit`. The two use different
populations, so regional rates do not add up exactly to the national one. Counts
remain available from 2016, and other categories keep their published unit.

**Labour series.** Eurostat flags a different definition for France from 2021 in
`une_rt_a` and `lfsi_emp_a`. Updated labour-status definitions under Regulation
(EU) 2019/1700 [took effect that year](https://ec.europa.eu/eurostat/cache/metadata/EN/lfsi_esms.htm).
The charts mark 2021 and interrupt the line. The two-series comparison stops
before that year.

## Housing — DVF and REI

The **Logement** tab answers two questions: what homes sell for, and how
property tax changed for an owner whose home did not change. Definitions are in
the [indicator catalogue](indicator-catalog.md#housing-indicators).

- **Prix de vente:** median price and median price per m² of houses and
  apartments, 2022–2025, for France without Alsace, Moselle and Mayotte, the regions
  DVF fully covers (all but Grand Est) and the departments DVF covers, overseas ones included. The map shows
  metropolitan France; overseas departments are in the ranking and the table.
- **Taxe foncière:** the owner index and the voted-rate index, 2022 = 100, for
  France and each department, with the share due to the national revaluation;
  average rate by department.
- **Prix et taxe:** house and apartment medians, the owner index and the HICP
  on one axis, 2022 = 100.

What it does not cover:

- Alsace-Moselle and Mayotte prices: DVF does not include them. They appear
  in grey and are never shown as zero.
- Communes, and any area with fewer than 30 sales: Gold holds only France,
  region and department aggregates, and no raw sale reaches git, Gold or the
  demo.
- Years before 2022: DVF files cover five years and the comparison starts at
  the 2022 base. A long-term index is a later milestone.
- Rents, the household-waste tax and individual tax bills.

Sources: [DVF](https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres/)
under the Licence Ouverte 2.0 and the DGFiP terms of use, [REI](https://www.data.gouv.fr/fr/datasets/impots-locaux-fichier-de-recensement-des-elements-dimposition-a-la-fiscalite-directe-locale-rei-4/)
under the Licence Ouverte 2.0, and Eurostat's monthly HICP. The choices behind
them are in the [housing source audit](housing-source-audit.md) (French).

## Economy by sector — Eurostat national accounts

The **Économie** tab answers two questions: which sectors create the value
produced in France, and how much weight the car industry has kept. Definitions
are in the [indicator catalogue](indicator-catalog.md#economy-sector-indicators);
the choices are in the [economy sectors PRD](prd/economy-sectors.md).

- **Secteurs d’activité:** the share of each of the ten A*10 sectors (and of
  manufacturing within industry) in gross value added at current prices,
  1995–2025, for France and the European Union.
- **Industrie automobile:** the share of the manufacture of motor vehicles
  (division C29) in value added and in employment, 1995–2024, for France,
  Germany, Spain and Italy; the monthly output index of C29 in France,
  2021 = 100, seasonally and calendar adjusted: the chart shows the last 36
  months, the CSV every month from January 2015; each month is published
  about two months later.

What it does not cover:

- Value added is not GDP: GDP adds net taxes on products. Shares at current
  prices also move with relative prices, not only with output.
- The wider car "filière" (parts made in other divisions, sales, repair) and
  agency workers, who are counted in employment services (N78).
- Brand or company shares, and the origin of cars sold: no reusable open
  source yet ([ADR 0016](adr/0016-origin-of-cars-sold.md)).
- The EU27 C29 aggregate: it is not fetched, because Eurostat flags it
  confidential from 2015 ([ADR 0014](adr/0014-value-added-from-eurostat-national-accounts.md)).

Sources: Eurostat `nama_10_a10`, `nama_10_a64`, `nama_10_a64_e` and
`sts_inpr_m`, under the Eurostat reuse policy.

## International demography

In **International et comparaisons**, open **Pays : démographie**. Birth rates
per 1,000 inhabitants are the default when the loaded data cover France,
otherwise live births; all six birth/death/natural-change
indicators remain selectable, including volumes. The nine-country scope is
FR, DE, NL, SE, DK, GB, JP, KR and Taiwan (ROC). Curves and CSV export share
the selected year range. The table defaults to the latest non-null year shared
by every selected country; selecting another year shows missing countries
explicitly, never substitutes their latest observation.

Rates combine eight WDI series with Taiwan (ROC) MOI registrations. Volumes
combine six Eurostat series with MOI; Japanese and South Korean volumes are
unavailable. Source IDs, releases and statuses remain visible; lines stop at
gaps and reported breaks. This is not a fully harmonized comparison. See the
[indicator catalogue](indicator-catalog.md) and
[source audit](demography-sources.md) for methodological limits.

## Addiction-related indicators

In **International et comparaisons**, open **Pays : addictions**.
The first release covers WHO current-smoking estimates (15+, age-standardized)
and recorded alcohol consumption (litres of pure alcohol per person aged 15+)
for 14 countries, including France, Japan and South Korea. Taiwan (ROC) remains
selectable with explicit WHO coverage gaps and a separate HPA cigarette-smoking
indicator for adults 18+ (2013–2018), not a harmonized WHO substitute.

Smoking uses irregular published points with uncertainty bounds; projections
are excluded. The table uses a common year across selected countries, or an
explicit period with missing-country rows. Consumption is not dependence;
drug-use, mortality and gambling indicators remain future audited extensions.

To refresh only these three sources when the strict Camme, DREES opinion and RSA
archives are already present:

```bash
uv run --locked python scripts/fetch_data.py --source who_gho_smoking --source who_gho_recorded_alcohol --source taiwan_hpa_smoking
make prepare-data
```

The [addiction source audit and usage guide](addiction-sources.md) documents
country coverage, definitions, licences and Taiwan's national-context limits.

## Opinion surveys

The **Opinions** tab shows three monthly INSEE Camme series for
France métropolitaine: household confidence, expected price changes, and
expected unemployment. They are seasonally adjusted opinion balances, not
percentages or objective measures of prices and unemployment. Missing months
break the chart line.

Four separate **DREES annual response shares** cover only the audited 2024 and
2025 waves: perceptions that inequalities or poverty and exclusion have risen,
and expectations that they will rise. These weighted percentages measure
opinions, not actual poverty or inequalities. Earlier years in the retrospective
workbook are intentionally excluded because question and method comparability
has not been established for the entire period. The 2025 fieldwork information
must not be applied to 2024. Source and scope notes accompany each chart, and
CSV exports retain the question, selected answer, unit, raw question base, and source release.

Refresh both opinion sources with the required RSA archives already present:

```bash
uv run --locked python scripts/fetch_data.py --source insee_camme --source drees_barometer
make prepare-data
```

See the [survey research and implementation notes](surveys.md) for the
series identifiers, coverage, methodology, and deferred survey candidates.

## Social assistance — RSA

The France-only **Aides sociales (RSA)** section of **Niveau de vie** displays the number of people covered by
RSA recipient households at 31 December and profile shares for adult
beneficiaries by sex or sex and family configuration, for every year from 2017 to 2024. The CSV export retains the
profile dimension, reference date, licence, count and denominator. The two
populations are not interchangeable: covered people include recipients,
partners and dependants, while profile denominators include recipients and
partners only.

The checked RSA aggregates do not provide a national mean duration on RSA
or a distribution by reason for entering RSA. See the [RSA source, feasibility
and implementation notes](social-assistance.md) for the exact limits.

Refresh only the RSA sources when Camme and the DREES opinion archive are
already present:

```bash
uv run --locked python scripts/fetch_data.py \
  --source drees_rsa_national \
  --source drees_rsa_profiles \
  --source drees_rsa_eniacrams_trajectories \
  --source insee_population_monthly_rsa
make prepare-data
```

## Education and nationality

The **Nationalité des enfants scolarisés** section of **Population** compares the weighted share of foreign
nationals among enrolled children aged 6–10 and 11–14, nationally and by region
of residence, from the Insee RP 2021 individual Parquet. Department-level results
remain deferred pending precision and disclosure review. These age bands are
proxies for primary and collège ages: the public source does not identify the
actual level or school. The 2021 results are a snapshot, not an annual series;
nationality is not family origin, and the source has no detailed nationality.
The source file is large (about 488 MB) and is downloaded by `make data`; only
aggregated observations are published. See the [education source and methods
audit](primary-pupil-nationality.md) for definitions and limits.

## Living standards — Filosofi 2

The **Revenus et pauvreté par territoire** section of **Niveau de vie** shows the Insee Filosofi 2 snapshot for income year
2023: the median living standard and the poverty rate at 60% of the
metropolitan median, for France métropolitaine, 14 regions (including La
Réunion) and 97 departments.
It is a single vintage, not a trend: Insee states that Filosofi (up to 2021) and
Filosofi 2 (from 2023) must not be compared. Commune values are excluded because
most poverty observations are confidential. Data are collected from the Insee
Melodi API, archived with retrieval metadata and a SHA-256 checksum, and
attributed under Licence Ouverte 2.0. See the [Filosofi source
audit](filosofi-source-audit.md).

## Religion data

The **Religion** section of **International et comparaisons** separates self-declared affiliation, religiosity/practice,
administrative membership, and religious infrastructure. A source-availability
matrix shows, for each selected country, whether a published measure exists or
the measure is explicitly unavailable. Three curated, source-labelled panels
display published figures, each with its own CSV export:

- Ined–Insee TeO2 (France, 2019–2020) self-declared affiliation;
- ONS Census 2021 for England and Wales (not the whole UK): four published
  national categories, on the all-usual-resident denominator;
- Pew Research Center 2023 "no religion" shares for Taiwan, Japan, and South
  Korea; per-country sample sizes and margins are not published in the cited
  summaries and are shown as unavailable.

These are static published excerpts, not automated collectors, and they are not
combined into a single cross-country series. Temples, organizations, and
reported adherents are never treated as the number of believers. See the
[religion source audit](religion-source-audit.md) and
[source/construct matrix](religion-source-matrix.md).
