# France data dashboard

A dashboard of French public statistics that shows each figure with its source, definition, series breaks and limits.

**Live:** <https://data.qcartier.dev>, served from a Raspberry Pi 4 through a Cloudflare Tunnel ([how it is deployed](docs/operations.md#public-deployment)).

[![CI](https://github.com/maishuji/fr-data-sentinel/actions/workflows/ci.yml/badge.svg)](https://github.com/maishuji/fr-data-sentinel/actions/workflows/ci.yml)

## Getting Started

Install [uv](https://docs.astral.sh/uv/) and Make, then run:

```bash
make demo
```

Open <http://localhost:8050>. The first run installs the dependencies. The demo serves a small committed extract of real published values: nothing is downloaded and `data/` is left untouched. If the port is taken, use `DASH_PORT=8051 make demo`.

The extract omits sources whose redistribution terms are restrictive or unclear; see [demo contents and licences](demo/README.md). To run with the full data, see [Usage](#usage).

## Overview

![Overview page in French: cards grouped by theme show the latest value, unit, year, change within an unbroken series and status for indicators such as GDP per capita, unemployment, public debt, poverty, life expectancy and recorded homicide victims.](docs/images/dashboard-overview.png)

### Why this project

The name `fr-data-sentinel` describes the aim: keeping watch over how public data is used.
I started it because I distrust the selective or biased use of figures, in the media and by political actors on all sides.
My answer is to publish the sources, definitions, breaks and limits next to the numbers, so that anyone can check them.
I try to apply one evidence standard to every claim, including those I am inclined to believe.
I have my own biases and I choose which indicators to add, so this project is not perfectly neutral.

### What it demonstrates

- **Layered data pipeline:** Bronze archives of source files, normalized Silver observations, and a Gold table read by the app.
- **Provenance:** source URL, retrieval time, licence and SHA-256 for each archived file; source, release and status on each observation; a dataset version derived from the Gold content.
- **Data-quality checks:** schema, duplicate-key, unit, range and source-specific rules run before publication. A failed build keeps the previous Gold table.
- **Tests and CI:** offline unit, pipeline, interface and documentation tests, linting and a dependency audit on every pull request ([details](#development--testing)).
- **Packaging and orchestration:** a hardened Docker image served by gunicorn (read-only, non-root, smoke-tested in CI), Compose, a Helm chart for K3s, Prometheus metrics, and a weekly Airflow DAG. The DAG and the chart have not been validated on a production host.

### Architecture

Public files are archived in a **Bronze** layer with their checksums, parsed and checked into **Silver** observations, then published as a **Gold** table that the Dash app loads at startup. A failed check keeps the previous tables. Components, the request path and the data release to the Pi are drawn in [Architecture](docs/architecture.md).

### Coverage

The interface is in French. Every tab, section and main indicator has its own address, such as `/securite?indicateur=vols-avec-armes`, so a view can be shared as a link.

| Tab | Main content | Main sources |
| --- | --- | --- |
| Accueil | Latest value, change and status of the key indicators, grouped by theme and linked to their series | All below |
| Économie | Real GDP per capita, HICP inflation, unemployment, employment, public debt; share of each sector in value added since 1995; car industry share of value added and employment, France and three neighbours, and monthly car output | Eurostat |
| Niveau de vie | Median living standard and poverty by territory, 2023 snapshot; poverty trend; housing cost overburden; RSA coverage, profiles and trajectories | Insee Filosofi 2, Eurostat (EU-SILC), DREES |
| Logement | Median house and apartment prices by department and region (map, ranking, table); property tax for an unchanged home, voted rates; prices and tax against inflation, base 100 in 2022 | DGFiP DVF and REI, Eurostat HICP |
| Société | Life expectancy at birth; tertiary attainment and early school leavers | Eurostat |
| Population | Immigrant and foreign populations, residence titles; foreign-national share among enrolled children, 2021 | Insee, Interior Ministry |
| Sécurité | Recorded crime by region, homicide victims per 100,000 inhabitants; victims and suspects by nationality | SSMSI, Insee |
| Opinions | Household confidence and expectations; perceptions of poverty and inequality | Insee Camme, DREES |
| International et comparaisons | Economy, labour, education, demography and addictions by country; published religion figures; two French series side by side | IMF, World Bank, ILO, UNESCO, OECD, Eurostat, WHO, Taiwanese agencies, Insee–Ined, ONS, Pew |
| Sources et méthodes | Method, provenance of the loaded data, availability of comparable data by country | Project review |

Details and caveats for each domain are in [Data coverage](docs/data-coverage.md).

### Limitations

- The dashboard is descriptive. It does not aggregate indicators into a composite score or infer causes from correlations.
- Definitions, populations and periods differ between sources. International comparisons are not fully harmonized, and missing values stay missing.
- Recorded crime is not all crime, and being a suspect (“mis en cause”) is not a conviction.
- Several sources are live APIs. Local archives make a retrieval traceable, but a later download can return revised values.
- The Airflow DAG and the K3s deployment have not been validated on a production host.

## Installation

Checked on Linux: x86-64 for development and CI, arm64 for the production image. Python 3.11 is required; uv installs it if needed. Docker is optional; it is used for the production image and Compose.

```bash
make create-env   # optional: the other targets create the environment when needed
```

`uv.lock` is the authoritative lockfile. Production deployment (image, Pi, Cloudflare Tunnel) is described in [Running and refreshing the dashboard](docs/operations.md#public-deployment).

## Usage

```bash
make data   # downloads about 550 MB, then prepares Silver and Gold
make run    # serves the existing Gold table
```

`make run` never rebuilds data; after a download, rebuild with `make prepare-data`. The housing sources (about 1 GB) are fetched only on request with `make housing-data`. Partial downloads, refreshes, Compose and deployment are in [Running and refreshing the dashboard](docs/operations.md).

All other documentation is indexed in [docs/README.md](docs/README.md): indicator catalogue, source audits, design records and operations.

## Development / Testing

```bash
make lint   # Pylint: any message fails the target
make test   # unit, pipeline, interface and documentation tests, offline
```

Tests use fixtures and run without network access or the real data. CI also runs `pip-audit` on the locked dependencies and Hadolint on the Dockerfile, then builds and smoke-tests the production image.

## Contributing

Issues and pull requests are welcome on GitHub. [AGENTS.md](AGENTS.md) holds the vocabulary, evidence, branch and commit rules; they apply to people and to coding agents. Keeping the documentation in step with the code is described in [docs/README.md](docs/README.md#keeping-the-documentation-current).

## License

The code is released under the [MIT License](LICENSE).
The data is not: each source keeps its own licence (for example the Licence Ouverte 2.0, the Eurostat reuse policy or CC BY 4.0). The licence of every source is declared in the [source registry](src/france_dashboard/sources.py), copied into the Bronze manifest at fetch time, and listed for the demo extract in [demo/README.md](demo/README.md).
The department boundaries used by the housing map are under the ODbL; see [their notice](src/france_dashboard/geo/NOTICE.md).
