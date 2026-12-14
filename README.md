# France data dashboard

A data-led dashboard for examining France's economic, population, and safety trends. The app shows individual indicators with their definitions and source notes; it does not combine them into a single “decline” score or infer causes from correlations.

## Run locally

The project uses [uv](https://docs.astral.sh/uv/) for dependency resolution and
virtual environments. Install uv once, then run:

```bash
uv sync
make create-env
make data
make run
```

`uv.lock` is the authoritative dependency lockfile. `make create-env` is an
alias for `uv sync`; no manual activation or pip requirements file is needed.

`make data` downloads the registered public releases, including Camme, the
DREES opinion aggregate, and the two audited DREES RSA workbooks, then creates
the medallion outputs under `data/silver/` and `data/gold/`. The app reads
`data/gold/indicators.csv`; `data/processed/` remains a compatibility copy during
migration. `make run` starts the Dash app at the local URL printed in the
terminal. The `data/` directory is ignored by Git because it contains downloaded
source files and generated tables.

To rebuild charts from already downloaded files without fetching updates:

```bash
make prepare-data
make run
```

`make prepare-data` requires valid local Camme and DREES opinion archives plus
both audited RSA workbooks. It preserves the previous Gold output if any strict
publication input is missing or invalid. Fetch these four sources first:

```bash
uv run --locked python scripts/fetch_data.py \
  --source insee_camme \
  --source drees_barometer \
  --source drees_rsa_national \
  --source drees_rsa_profiles
```

For fixture exploration only, the following command still permits incomplete
data; do not use that output for publication:

```bash
uv run --locked python scripts/prepare_data.py --allow-partial
```

## Quality checks

Run the same lint and test checks used by CI before opening a pull request:

```bash
make lint
make test
```

CI runs `pip-audit` against the locked uv environment and Hadolint for any
Dockerfiles introduced by the deployment packaging.

## Local Docker Compose environment

Build and run the dashboard with the generated data mounted read-only:

```bash
make compose-up
```

Open <http://localhost:8050>. Stop it with `make compose-down`. To refresh the
bronze, silver, and gold layers from the registered public sources, run the
optional pipeline profile:

```bash
make compose-refresh
```

The refresh service writes to the local `data/` directory; the dashboard keeps
that directory read-only. Compose is intended for local development and
recovery. Production deployment remains the K3s Helm release.

## Container and K3s deployment

Build the dashboard image for the target architecture and publish it with an
immutable tag. The Helm chart in `deploy/helm/france-dashboard` mounts the
published gold data read-only and exposes the app through an optional ingress.
See [deploy/k3s/README.md](deploy/k3s/README.md) for the Raspberry Pi
prerequisites and installation command. The `/healthz` endpoint is used by
Kubernetes readiness and liveness probes.

To archive a fresh copy of every source even when a previous copy exists:

```bash
uv run --locked python scripts/fetch_data.py --refresh
make prepare-data
```

## Data included in the first baseline

- Eurostat annual general-government debt as a share of GDP, real GDP per capita, unemployment for ages 15–74, and the employment rate for ages 20–64.
- Insee annual immigrant and foreign-national population counts and shares. Immigrant status is based on birthplace and nationality at birth; foreign-national status is based on current nationality. The source marks 2024 as a series break and the latest figure as provisional. Historical geographic coverage also changes before 2014.
- Interior Ministry first residence-title flows and valid-title stocks from the June 2024 publication. These are administrative measures for defined groups and are not counts of all immigrants or net migration.
- SSMSI annual regional recorded-crime indicators from 2016 through 2025. Categories use different count units; the source's per-thousand denominator can be residents or dwellings, depending on the indicator. Its reference year can vary by region.
- DREES annual RSA counts and adult-beneficiary profiles for France from 2017 through 2024. The count covers recipients, partners and dependants; profile shares cover adult beneficiaries only. No population share, mean duration or reason for entering RSA is inferred.

Downloaded releases, their retrieval metadata, and SHA-256 hashes are stored under `data/bronze/`. Normalized observations are written to `data/silver/`, and the app-facing gold table is written to `data/gold/` with a content-derived dataset version. Processed observations include source IDs, release details, units, denominators, and caveat notes. Source definitions and limitations are documented in the app, the public [indicator catalogue](docs/indicator-catalog.md), and the generated `data/gold/indicator_catalog.json`.

The dashboard is descriptive. Recorded crime is not all crime, “mis en cause” is not equivalent to conviction, and an aggregate relationship between migration and an outcome does not establish causation. Comparative charts stop before a flagged migration-series break, and time-series charts separate observations at reported breaks or gaps longer than the source’s expected cadence.

## International demography

In the International tab, select **Démographie — taux et volumes**. Birth rates
per 1,000 inhabitants are the default; all six birth/death/natural-change
indicators remain selectable, including volumes. The nine-country scope is
FR, DE, NL, SE, DK, GB, JP, KR and Taiwan (ROC). Curves and CSV export share
the selected year range. The table defaults to the latest non-null year shared
by every selected country; selecting another year shows missing countries
explicitly, never substitutes their latest observation.

Rates combine eight WDI series with Taiwan (ROC) MOI registrations. Volumes
combine six Eurostat series with MOI; Japanese and South Korean volumes are
unavailable. Source IDs, releases and statuses remain visible; lines stop at
gaps and reported breaks. This is not a fully harmonized comparison. See the
[indicator catalogue](docs/indicator-catalog.md) and
[source audit](docs/demography-sources.md) for methodological limits.

## Addiction-related indicators

In the International tab, select **Addictions — usages et conséquences**.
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

The [addiction source audit and usage guide](docs/addiction-sources.md) documents
country coverage, definitions, licences and Taiwan's national-context limits.

## Opinion surveys

The **Opinions et confiance** tab shows three monthly INSEE Camme series for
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

See the [survey research and implementation notes](docs/surveys.md) for the
series identifiers, coverage, methodology, and deferred survey candidates.

## Social assistance — RSA

The France-only **Aides sociales** tab displays the number of people covered by
RSA recipient households at 31 December and profile shares for adult
beneficiaries by sex or sex and family configuration. The CSV export retains the
profile dimension, reference date, licence, count and denominator. The two
populations are not interchangeable: covered people include recipients,
partners and dependants, while profile denominators include recipients and
partners only.

The France-only **Éducation** tab compares the weighted share of foreign
nationals among enrolled children aged 6–10 and 11–14, nationally and by region
of residence, from the Insee RP 2021 individual Parquet. Department-level results
remain deferred pending precision and disclosure review. These age bands are
proxies for primary and collège ages: the public source does not identify the
actual level or school. The 2021 results are a snapshot, not an annual series;
nationality is not family origin, and the source has no detailed nationality.
The source file is large (about 488 MB) and is downloaded by `make data`; only
aggregated observations are published. See the [education source and methods
audit](docs/primary-pupil-nationality.md) for definitions and limits.

The checked RSA aggregates also do not provide a national mean duration on RSA
or a distribution by reason for entering RSA. See the [RSA source, feasibility
and implementation notes](docs/social-assistance.md) for the exact limits.

Refresh only the implemented RSA sources when Camme and the DREES opinion
archive are already present:

```bash
uv run --locked python scripts/fetch_data.py \
  --source drees_rsa_national \
  --source drees_rsa_profiles
```

## Living standards — Filosofi 2

The **Niveau de vie** tab shows the Insee Filosofi 2 snapshot for income year
2023: the median living standard and the poverty rate at 60% of the
metropolitan median, for France métropolitaine, 14 regions (including La
Réunion) and 97 departments.
It is a single vintage, not a trend: Insee states that Filosofi (up to 2021) and
Filosofi 2 (from 2023) must not be compared. Commune values are excluded because
most poverty observations are confidential. Data are collected from the Insee
Melodi API, archived with retrieval metadata and a SHA-256 checksum, and
attributed under Licence Ouverte 2.0. See the [Filosofi source
audit](docs/filosofi-source-audit.md).

## Religion data

The **Religion** tab separates self-declared affiliation, religiosity/practice,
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
[religion source audit](docs/religion-source-audit.md) and
[source/construct matrix](docs/religion-source-matrix.md).
