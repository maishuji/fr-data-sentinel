# France data dashboard

A data-led dashboard for examining France's economic, population, and safety trends. The app shows individual indicators with their definitions and source notes; it does not combine them into a single “decline” score or infer causes from correlations.

## Run locally

```bash
make create-env
make data
make run
```

`make data` downloads the registered public releases and creates the medallion outputs under `data/silver/` and `data/gold/`. The app reads `data/gold/indicators.csv`; `data/processed/` remains a compatibility copy during migration. `make run` starts the Dash app at the local URL printed in the terminal. The `data/` directory is ignored by Git because it contains downloaded source files and generated tables.

To rebuild charts from already downloaded files without fetching updates:

```bash
make prepare-data
make run
```

## Quality checks

Run the same lint and test checks used by CI before opening a pull request:

```bash
make lint
make test
```

CI also runs `pip-audit` against the pinned requirements and Hadolint for any
Dockerfiles introduced by the deployment packaging.

## Container and K3s deployment

Build the dashboard image for the target architecture and publish it with an
immutable tag. The Helm chart in `deploy/helm/france-dashboard` mounts the
published gold data read-only and exposes the app through an optional ingress.
See [deploy/k3s/README.md](deploy/k3s/README.md) for the Raspberry Pi
prerequisites and installation command. The `/healthz` endpoint is used by
Kubernetes readiness and liveness probes.

To archive a fresh copy of every source even when a previous copy exists:

```bash
. venv/bin/activate && python scripts/fetch_data.py --refresh
make prepare-data
```

## Data included in the first baseline

- Eurostat annual general-government debt as a share of GDP, real GDP per capita, unemployment for ages 15–74, and the employment rate for ages 20–64.
- Insee annual immigrant and foreign-national population counts and shares. Immigrant status is based on birthplace and nationality at birth; foreign-national status is based on current nationality. The source marks 2024 as a series break and the latest figure as provisional. Historical geographic coverage also changes before 2014.
- Interior Ministry first residence-title flows and valid-title stocks from the June 2024 publication. These are administrative measures for defined groups and are not counts of all immigrants or net migration.
- SSMSI annual regional recorded-crime indicators from 2016 through 2025. Categories use different count units; the source's per-thousand denominator can be residents or dwellings, depending on the indicator. Its reference year can vary by region.

Downloaded releases, their retrieval metadata, and SHA-256 hashes are stored under `data/raw/` (the current bronze-equivalent). Normalized observations are written to `data/silver/`, and the app-facing gold table is written to `data/gold/` with a content-derived dataset version. Processed observations include source IDs, release details, units, denominators, and caveat notes. Source definitions and limitations are documented in the app and the indicator catalogue in `data/gold/indicator_catalog.json`.

The dashboard is descriptive. Recorded crime is not all crime, “mis en cause” is not equivalent to conviction, and an aggregate relationship between migration and an outcome does not establish causation. Comparative charts stop before a flagged migration-series break, and time-series charts separate observations at reported breaks or gaps longer than the source’s expected cadence.
