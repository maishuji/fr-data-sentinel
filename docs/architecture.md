# Architecture

This page shows how the dashboard is built and run: who uses it, its runtime
parts, and three flows (a page view, a data build and a data release). The
decisions behind it are in the [architecture decision records](adr/README.md);
commands are in [Running and refreshing the dashboard](operations.md).

## System context

Visitors read the public site; the maintainer builds and publishes the data.
The dashboard never queries a publisher while serving a page: it reads the
Gold files built beforehand, plus the curated content versioned in the code
(the Religion and Disponibilité des données sections).

```mermaid
flowchart TB
    visitor["Visitor (person)"]
    maintainer["Maintainer (person)"]
    dashboard["fr-data-sentinel"]
    publishers["Public data publishers"]
    cloudflare["Cloudflare"]
    visitor -->|Reads pages| cloudflare
    cloudflare -->|Forwards requests| dashboard
    maintainer -->|Builds, releases data| dashboard
    dashboard -->|Downloads files| publishers
```

| Element | Role |
| --- | --- |
| Visitor | Opens <https://data.qcartier.dev> in a browser. |
| Maintainer | Runs the data build on a laptop and ships each Gold release to the Pi. |
| fr-data-sentinel | This repository: the data pipeline and the Dash app. |
| Public data publishers | Insee, Eurostat, DGFiP, DREES, SSMSI and the international sources listed in `src/france_dashboard/sources.py`. |
| Cloudflare | Terminates HTTPS and reaches the Pi through an outbound tunnel ([ADR 0012](adr/0012-public-access-through-cloudflare-tunnel.md)). |

## Containers

A container here is a unit that runs or stores data, not necessarily a Docker
container. The pipeline runs on the laptop; only the Gold release and the app
are on the Pi.

```mermaid
flowchart TB
    subgraph laptop["Laptop"]
        direction TB
        pipeline["Data pipeline (Python)"]
        bronze[("Bronze archive")]
        gold[("Gold table")]
        pipeline -->|Archives files| bronze
        pipeline -->|Publishes| gold
    end
    subgraph pi["Raspberry Pi 4"]
        direction TB
        release[("Gold release")]
        app["Dash app (gunicorn)"]
        tunnel["cloudflared"]
        app -->|Loads at startup| release
        tunnel -->|Forwards requests| app
    end
    gold -->|deploy-data| release
```

| Container | Technology | Code or location |
| --- | --- | --- |
| Data pipeline | Python 3.11, pandas | `src/france_dashboard/fetch.py` (download), `pipeline.py` and the `*_pipeline.py` parsers, `housing_prepare.py` (DVF and REI aggregates), `quality.py` (checks), `refresh.py` (orchestration) |
| Bronze archive | Source files plus `manifest.json` with URL, licence and SHA-256 | `data/bronze/`, git-ignored |
| Gold table | `indicators.csv`, `indicator_catalog.json`, `manifest.json` | `data/gold/`, git-ignored; a small extract is committed in `demo/gold/` |
| Gold release | One directory per Gold version, `current` and `previous` links | `~/services/fr-data-sentinel/gold/` on the Pi ([ADR 0010](adr/0010-gold-data-releases.md)) |
| Dash app | Dash, Plotly, gunicorn in a read-only, non-root image | `app.py`, `src/france_dashboard/*_page.py`, `routing.py` ([ADR 0009](adr/0009-production-container.md)) |
| cloudflared | Cloudflare Tunnel client | Service definition in the private `raspberry-utils` repository |
| Refresh | Python CLI, run directly, by Compose or by a weekly Airflow DAG | `src/france_dashboard/refresh.py`, `make refresh-data`; the DAG is in [dags/README.md](../dags/README.md) and has not been validated on a production host |

Silver (`data/silver/`) sits between Bronze and Gold in the pipeline; it is
left out of the diagram because the app never reads it. Silver and Gold hold
the same normalized table; Gold adds the indicator catalogue. `make demo`
serves the committed `demo/gold/` instead of `data/gold/`
([demo sample](../demo/README.md)).

## Page view

The app loads the Gold table once, when gunicorn starts. A page is the Dash
layout; each control change is a callback answered from memory.

```mermaid
sequenceDiagram
    autonumber
    actor V as Visitor
    participant T as Cloudflare tunnel
    participant A as Dash app
    V->>T: Open a page
    T->>A: Forward the request
    A-->>V: Layout and scripts
    V->>A: Callback with controls
    Note over A: Filter Gold in memory
    A-->>V: Figures, or a Patch
```

| # | Detail |
| --- | --- |
| 1 | An address such as `/logement/prix?indicateur=apartment`; `routing.py` maps it to a tab, a section and a value. |
| 3 | Dash layout with the default figures; static files come from `assets/`. |
| 4 | `POST /_dash-update-component` with the control values, through the same tunnel. |
| 5 | Full figures, or a Dash `Patch` for the housing map so its boundaries are sent only once ([ADR 0006](adr/0006-department-map-and-privacy.md)). |

## Data build

`make data` runs both steps; `make prepare-data` runs the second one on files
already downloaded. Housing files are large and fetched only with
`make housing-data`.

```mermaid
sequenceDiagram
    autonumber
    actor M as Maintainer
    participant P as Pipeline
    participant B as Bronze
    participant G as Gold
    M->>P: make fetch-data
    P->>B: Store files and SHA-256
    M->>P: make prepare-data
    P->>B: Read archived files
    Note over P: Parse, aggregate, check
    alt checks pass
        P->>G: Write Silver and Gold
    else a check fails
        Note over G: Previous Gold kept
    end
```

| # | Detail |
| --- | --- |
| 2 | Each file is recorded in `data/bronze/manifest.json` with its URL, retrieval time, licence and checksum. |
| 4 | Then source-specific parsers and `quality.py`: schema, duplicate keys, units, ranges and source rules. Housing aggregates are cached in `data/silver/housing/`, keyed on their inputs and code; this cache is written before the final checks. |
| 5 | The Gold manifest records a dataset version derived from the content. |

## Data release to the Pi

`make deploy-data`, run in `services/fr-data-sentinel/` of the `raspberry-utils` repository, ships a Gold table as a
new release and switches to it only if the app comes back healthy.

```mermaid
sequenceDiagram
    autonumber
    participant L as Laptop
    participant R as Pi release store
    participant A as Dash app
    L->>R: Copy Gold and checksums
    Note over R: Verify, then switch
    R->>A: Recreate the container
    alt healthy in time
        A-->>L: Serving the new release
    else unhealthy
        R->>A: Point back, recreate
    end
```

| # | Detail |
| --- | --- |
| 1 | Flat copy plus `SHA256SUMS` into a temporary directory; a release already on the Pi is not copied again. Once the checksums match, the copy becomes a release and `current` points at it. |
| 2 | `docker compose up --force-recreate --wait`, with the timeout set in `deploy-data.sh`: the app reads Gold only at startup. |
| 3 | Only now does `previous` move to the old release. |
| 4 | `current` points back at the old release. Later, `make rollback-data` does the same on request. |

## Related pages

- [Running and refreshing the dashboard](operations.md): commands, variables,
  the public deployment and its network path.
- [Indicator catalogue](indicator-catalog.md): what each Gold indicator means.
- [Housing PRD](prd/housing.md) and [deployment PRD](prd/deployment.md).
