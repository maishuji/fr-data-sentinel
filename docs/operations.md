# Running and refreshing the dashboard

## Serve existing data

`make run` starts the app from the existing `data/gold/indicators.csv`. It does
not rebuild anything, and stops with instructions when that file is missing. To
rebuild Gold from downloaded files first:

```bash
make prepare-data
make run
```

| Variable | Default | Effect |
| --- | --- | --- |
| `DASH_PORT` | `8050` | HTTP port |
| `DASH_HOST` | `0.0.0.0` | Listening address, for `make run` and the image; `make demo` uses `DEMO_HOST`, `127.0.0.1` by default |
| `FRANCE_DASHBOARD_DATA_DIR` | `data/gold` | Directory holding `indicators.csv` and `manifest.json`; when set, the app never falls back to `data/processed/` |
| `FRANCE_DASHBOARD_METRICS` | `on` | `off` makes `/metrics` answer 404, for public deployments where nothing scrapes it |
| `GUNICORN_WORKERS`, `GUNICORN_THREADS`, `GUNICORN_TIMEOUT` | `2`, `4`, `60` | Production server settings in the image ([`gunicorn.conf.py`](../gunicorn.conf.py)) |

## Addresses and links

Each tab, section and main indicator has an address: `/<tab>/<section>?indicateur=<value>`.
The first section and the default indicator are left out, so `/securite` and
`/niveau-de-vie/logement` are complete addresses. The list is in
`src/france_dashboard/routing.py`. Other choices, such as region or countries,
are not part of the address. An unknown address or value opens a default view
with a short notice.

To serve the app under a path, set Dash's `DASH_URL_BASE_PATHNAME`, for example
`/donnees/`. Links and direct access then use that prefix. `/healthz` and
`/metrics` stay at the root. A reverse proxy must forward every path below the
prefix to the app, not only the prefix itself.

## Download and prepare

`make data` downloads every registered public release, then writes the Silver
and Gold tables. Downloads total about 550 MB, of which about 488 MB is the
Insee 2021 census file. `data/` is ignored by Git.

- `data/bronze/`: source files as downloaded, with URL, retrieval time, licence
  and SHA-256 in `manifest.json`.
- `data/silver/`: normalized observations.
- `data/gold/`: the table read by the app, its manifest with a content-derived
  dataset version, and the generated indicator catalogue.
- `data/processed/`: compatibility copy kept during migration.

`make prepare-data` is strict. It requires valid local archives for Insee
Camme, the DREES opinion barometer and four RSA inputs, and keeps the previous
Gold output if any of them is missing or invalid. Fetch only these with:

```bash
uv run --locked python scripts/fetch_data.py \
  --source insee_camme \
  --source drees_barometer \
  --source drees_rsa_national \
  --source drees_rsa_profiles \
  --source drees_rsa_eniacrams_trajectories \
  --source insee_population_monthly_rsa
```

For exploration only, this command accepts incomplete data. Do not publish its
output:

```bash
uv run --locked python scripts/prepare_data.py --allow-partial
```

To archive a fresh copy of every source even when one already exists:

```bash
uv run --locked python scripts/fetch_data.py --refresh
make prepare-data
```

`make refresh-data` performs both steps through the runner shared with Airflow
and Docker Compose, and logs events to `data/logs/refresh.jsonl`.

### Housing sources (opt-in)

The housing sources are not part of `make data`: they total about 1 GB and are
archived on the development machine only (the Raspberry Pi receives Gold).

```bash
make housing-data          # DVF years, REI 2020-2025, boundaries, HICP
make refresh-housing-data  # download everything again, even unchanged releases
```

- **DVF** keeps about five years: each DGFiP release (April and October)
  removes the oldest year. Run `make housing-data` after each release: it
  downloads a period again when data.gouv.fr lists a new URL or release date
  for it, and keeps the old file when the bytes changed. Files are
  never deleted; a year the DGFiP removed stays in the manifest, marked
  `retired_at_source`, so the history grows.
- DVF and REI records hold one entry per period in `files`, and replaced
  copies in `history`.
- Raw DVF describes individual sales and is subject to the DGFiP terms of use
  (no re-identification, no indexing). It must never be copied into Gold, the
  demo or git.

`make prepare-data` turns them into aggregates when they are present
(`src/france_dashboard/housing_prepare.py`, housing PRD milestone M3):

- **Silver:** `data/silver/housing/` holds `prices.csv` (counts, medians,
  quartiles and means of retained sales by year, kind and France / region /
  department), `tax.csv` (owner-burden index, voted-rate index and average
  TFPB rate), `coefficients.csv` and a `manifest.json` with the input
  checksums and the results of the checks. No file holds a single sale.
- **Speed:** the first build takes about 5 minutes, mostly to stream the REI
  workbooks of 2020 to 2022. Later runs reuse the Silver files until a Bronze
  checksum changes.
- **Checks that stop the build (PRD D9):** a computed revaluation coefficient
  that differs from the published value; the 2021 continuity test (at least
  99 % of communes within 0.05 point); price rows for Alsace, Moselle,
  Mayotte or their regions; a published price row with fewer than 30 sales;
  a partial semester used as a year.
- Without the housing sources, or with an incomplete set (a message names
  the missing years), `make prepare-data` builds everything else and the Gold
  table has no housing rows. Silver from an earlier build is not reused
  without its Bronze inputs.
- **Cache:** Silver is rebuilt when a Bronze checksum or
  `housing_prepare.py` itself changes.
- **Memory:** reading one DVF year takes about 2 GB of RAM. Prepare housing
  on the development machine, not on the Raspberry Pi (PRD decision 2).
- The audit regression test (`tests/test_housing_prepare.py`) runs when
  `data/silver/housing` exists, or the folder in `HOUSING_SILVER_DIR`.

When a section says that its data is unavailable, the Gold table has no rows for it.
Fetch the missing source with `--source`, run `make prepare-data`, then restart
the app. The app itself shows visitors no commands.

## Docker Compose

```bash
make compose-up       # http://localhost:8050, with data/gold mounted read-only
make compose-down
make compose-refresh  # optional pipeline profile; writes to data/
make smoke-image      # build the image, start it hardened on demo/gold, check it
```

Compose is intended for local development and recovery. The `dashboard`
service runs the production image as deployed: gunicorn serving `app:server`
(2 processes with 4 threads), a read-only root filesystem with a `/tmp`
tmpfs, all capabilities dropped, `no-new-privileges`, a 768 MB memory limit,
and port 8050 bound to `127.0.0.1` only ([ADR 0009](adr/0009-production-container.md)).
`make run` and `make demo` keep Flask's development server. The service
mounts only `data/gold`: the legacy `data/processed/` fallback is not
available in the container. The app reads Gold once at start, so restart the
container after `make prepare-data`.

Prometheus counters are kept per gunicorn process. Where `/metrics` is
scraped, run one worker (`GUNICORN_WORKERS=1`, as the Helm chart does) so
the series stay consistent; the public deployment turns `/metrics` off.

`scripts/smoke_test_image.sh`, run by CI on every change, starts the image
with the same settings and `FRANCE_DASHBOARD_METRICS=off`. It first checks that
a new worker serves Dash's scripts when a browser asks for them all at once, then
`/healthz`, two pages, the Dash layout, that `/metrics` answers 404, that the
server is gunicorn running as a non-root user on a read-only filesystem, and
that the logs hold no error. With the demo data the container uses about
205 MB (2026-12-28); with the full Gold (12 MB of CSV), about 150 MB (2026-12-23, before
each worker loaded the home page at start).

## Releasing the image

The image for the Raspberry Pi is published by the
[release workflow](../.github/workflows/release.yml) ([ADR 0011](adr/0011-image-delivery.md)):

1. Set the new version in `pyproject.toml` (`version = "X.Y.Z"`), merge it to
   `main`, and wait for CI.
2. Tag that commit and push the tag:

   ```bash
   git tag -a vX.Y.Z -m "vX.Y.Z" && git push origin vX.Y.Z
   ```

3. The workflow runs on a native arm64 GitHub runner. It checks that the tag
   matches `pyproject.toml` and that the commit is on `main`, builds the image with version and commit labels,
   runs `scripts/smoke_test_image.sh` on that exact image, and only then
   pushes `ghcr.io/maishuji/fr-data-sentinel:X.Y.Z` and `:sha-<commit>`. It
   refuses to overwrite a version that is already published.
   Running the workflow by hand from the Actions tab is a dry run: it builds
   and tests on the arm64 runner without publishing.
4. The run summary gives the reference to pin on the Pi,
   `ghcr.io/maishuji/fr-data-sentinel:X.Y.Z@sha256:…`.
5. After the first release only, open the package settings on GitHub and set
   the visibility to public if it is private, so the Pi can pull it without
   credentials.

Only arm64 is published, because the Pi is the only deployment target. On
another machine, build locally with `docker build` or `make smoke-image`.

## Public deployment

The dashboard is live at <https://data.qcartier.dev> since 2026-12-23
([deployment PRD](prd/deployment.md), ADRs 0008 to 0012).

```mermaid
flowchart LR
  V[Visitor] -->|HTTPS| CF[Cloudflare edge]
  C[cloudflared on the Pi] -->|outbound connection| CF
  C -->|Docker network tunnel| D[fr-data-sentinel:8050]
```

The Pi opens the connection to Cloudflare; visitors' requests come back over
it, so nothing listens on the home network.

- **Host:** a Raspberry Pi 4 runs the released image with Docker Compose,
  pinned by version and digest, next to other services. Gold is built on
  the development machine and shipped to the Pi as a versioned release, with
  one-command rollback ([ADR 0010](adr/0010-gold-data-releases.md)).
- **Public access:** the Pi opens an outbound Cloudflare Tunnel, so no router
  port is opened and the home IP stays private. Cloudflare terminates HTTPS
  ([ADR 0012](adr/0012-public-access-through-cloudflare-tunnel.md)). The
  container port is bound to `127.0.0.1` only.

### Publishing the hostname

Done once in the Cloudflare dashboard:

1. **Networking** > **Tunnels** > the tunnel > **Add route** >
   **Published application**: subdomain `data`, domain `qcartier.dev`, empty
   path, service `http://fr-data-sentinel:8050`. Cloudflare creates the DNS
   record and the certificate. The container name resolves because the
   connector and the dashboard share the Docker network `tunnel`.
2. **Domains** > `qcartier.dev` > **Security** > **Security rules** (formerly
   **WAF**) > **Create rule** > **Custom rules**: name `Block metrics`, field
   URI Path, operator equals, value `/metrics`, action Block. The **Rules**
   menu (redirects, cache, Trace) cannot block requests.
3. Check from outside the home network:

   ```bash
   curl -s -o /dev/null -w "%{http_code}\n" https://data.qcartier.dev/         # 200
   curl -s -o /dev/null -w "%{http_code}\n" https://data.qcartier.dev/metrics  # 403
   ```

### Why `/metrics` is blocked twice

`/metrics` reports how the server is running: request counts, response
times, memory use. It helps the owner and is useless to visitors. Public, it
would give information away (load, software in use) to someone preparing an
attack, and anyone could request it in a loop to make the Pi work.

The app already turns it off in production (`FRANCE_DASHBOARD_METRICS=off`,
404). The Cloudflare rule is a second, independent lock:

- **Against a config mistake:** a future image or an edited compose file
  could drop the setting, and metrics would be public without anyone
  noticing. The rule still blocks them.
- **Stopped earlier:** Cloudflare refuses the request at its edge, so it
  never reaches the home connection or the Pi.

The rule matches the exact path. `/metrics/` and `/METRICS` are not
blocked, and need not be: the app serves metrics only at `/metrics`, and
these variants return the normal dashboard page.

## Container, K3s and Airflow

Build the image for the target architecture and publish it with an immutable
tag. The Helm chart mounts the published Gold data read-only and exposes the app
through an optional ingress. Kubernetes readiness and liveness probes use
`/healthz`; `/metrics` exposes Prometheus metrics. See the
[K3s guide](../deploy/k3s/README.md) for Raspberry Pi prerequisites and
installation, and the [Airflow notes](../dags/README.md) for the weekly DAG.

Neither the K3s deployment nor the Airflow DAG has been validated on a
production host.
