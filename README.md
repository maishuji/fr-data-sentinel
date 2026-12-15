# France data dashboard

A dashboard of French public statistics that shows each figure with its source, definition, series breaks and limits.

<!-- screenshot -->

[![CI](https://github.com/maishuji/fr-data-vigilante/actions/workflows/ci.yml/badge.svg)](https://github.com/maishuji/fr-data-vigilante/actions/workflows/ci.yml)

## Why this project

The name `fr-data-vigilante` refers to vigilance about how public data is used.
I started it because I distrust the selective or biased use of figures, in the media and by political actors on all sides.
My answer is to publish the sources, definitions, breaks and limits next to the numbers, so that anyone can check them.
I try to apply one evidence standard to every claim, including those I am inclined to believe.
I have my own biases and I choose which indicators to add, so this project is not perfectly neutral.

## What it demonstrates

- **Layered data pipeline:** Bronze archives of source files, normalized Silver observations, and a Gold table read by the app.
- **Provenance:** source URL, retrieval time, licence and SHA-256 for each archived file; source, release and status on each observation; a dataset version derived from the Gold content.
- **Data-quality checks:** schema, duplicate-key, unit, range and source-specific rules run before publication. A failed build keeps the previous Gold table.
- **Tests and CI:** unit, pipeline and interface tests, Pylint, a dependency audit with `pip-audit`, and Hadolint for the Dockerfile.
- **Packaging and orchestration:** Docker image and Compose, a Helm chart for K3s, Prometheus metrics, and a weekly Airflow DAG. The DAG and the chart have not been validated on a production host.

## Architecture

```mermaid
flowchart LR
    S["Public sources<br/>APIs, CSV, XLSX, Parquet, PDF"] --> F["fetch.py"]
    F --> B[("Bronze<br/>source files + SHA-256 manifest")]
    B --> P["pipeline.py<br/>source-specific parsers"]
    P --> Q{"quality.py<br/>validation"}
    Q -- pass --> SI[("Silver<br/>normalized observations")]
    Q -- pass --> G[("Gold<br/>table, manifest, catalogue")]
    Q -- fail --> K["Previous tables kept"]
    G --> A["app.py<br/>Dash dashboard"]
    D[("demo/gold<br/>committed sample")] -. "make demo" .-> A
    R["refresh.py<br/>CLI, Compose or Airflow DAG"] -. orchestrates .-> F
    R -. orchestrates .-> P
```

Silver and Gold currently hold the same normalized table; Gold adds the indicator catalogue and is the only layer the app reads by default. The **Religion** and **Disponibilité des données** tabs use curated content versioned in the code.

## Quick start

Install [uv](https://docs.astral.sh/uv/) and Make, then run:

```bash
make demo
```

Open <http://localhost:8050>. Dependencies are installed on the first run. The demo uses a small committed extract of real published values, so no dataset is downloaded and `data/` is left untouched. Use `DASH_PORT=8051 make demo` if the port is taken.

The extract omits sources whose redistribution terms are restrictive or unclear, and has no Filosofi data. See [demo contents and licences](demo/README.md).

## Full data run

```bash
make data   # downloads about 550 MB, then prepares Silver and Gold
make run    # serves the existing Gold table
```

`make run` never rebuilds data. To rebuild from files already downloaded, run `make prepare-data` first. Partial downloads, refreshes, Compose and deployment are covered in [Running and refreshing the dashboard](docs/operations.md).

## Development

```bash
make lint
make test
```

`uv.lock` is the authoritative lockfile. Make targets create the environment when needed; `make create-env` does it explicitly. Contribution and evidence rules are in [AGENTS.md](AGENTS.md).

## Coverage

The interface is in French.

| Domain | Main content | Main sources |
| --- | --- | --- |
| Economy | Public debt, real GDP per capita, employment, unemployment | Eurostat |
| Living standards | Median living standard and poverty rate, 2023 snapshot | Insee Filosofi 2 |
| Education | Foreign-national share among enrolled children, by age band, 2021 | Insee census |
| Opinion | Household confidence and expectations; perceptions of poverty and inequality | Insee Camme, DREES |
| Social assistance | RSA coverage, beneficiary profiles and trajectories | DREES, Insee |
| Population and migration | Immigrant and foreign populations, residence titles | Insee, Interior Ministry |
| Safety | Recorded crime by region; victims and suspects by nationality | SSMSI |
| International | Economy, labour, education, demography, addictions | IMF, World Bank, ILO, UNESCO, OECD, Eurostat, WHO, Taiwanese agencies |
| Religion | Published affiliation figures, kept separate by country | Insee–Ined, ONS, Pew |

Details and caveats for each domain are in [Data coverage](docs/data-coverage.md).

## Limitations

- The dashboard is descriptive. It does not aggregate indicators into a composite score or infer causes from correlations.
- Definitions, populations and periods differ between sources. International comparisons are not fully harmonized, and missing values stay missing.
- Recorded crime is not all crime, and being a suspect (“mis en cause”) is not a conviction.
- Several sources are live APIs. Local archives make a retrieval traceable, but a later download can return revised values.
- The Airflow DAG and the K3s deployment have not been validated on a production host.

## Documentation

- [Indicator catalogue](docs/indicator-catalog.md) and [data coverage](docs/data-coverage.md)
- [Data availability by country](docs/data-availability.md) (French)
- [Research roadmap](docs/research-roadmap.md)
- Source audits: [demography](docs/demography-sources.md), [addictions](docs/addiction-sources.md), [surveys](docs/surveys.md), [RSA](docs/social-assistance.md), [education](docs/primary-pupil-nationality.md), [Filosofi](docs/filosofi-source-audit.md), [religion](docs/religion-source-audit.md)
- Operations: [running and refreshing](docs/operations.md), [K3s](deploy/k3s/README.md), [Airflow](dags/README.md), [dependency security](docs/dependency-security.md)
