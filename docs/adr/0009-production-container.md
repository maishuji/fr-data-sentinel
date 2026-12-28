# ADR 0009: Production container: gunicorn and a hardened runtime

- **Status:** Accepted (2026-12-22)
- **Date:** 2026-12-22

## Context
The image starts `python app.py`, which runs Flask's development server. The
app reads only Gold, serves `/healthz` and `/metrics`, and holds no secrets or
user data.

## Decision
- Serve the Dash app's Flask server (`app.server`) with **gunicorn**: 2 worker
  processes with 4 threads each (`gthread`), `--preload` so the tables are
  loaded once before the workers fork (memory pages are shared copy-on-write),
  a request timeout, and access logs on stdout. `app.run` stays for local
  development only.
- Run hardened: non-root user (already in the image), `read_only: true` root
  filesystem with a small `tmpfs` for `/tmp`, `cap_drop: [ALL]`,
  `security_opt: [no-new-privileges:true]`, Gold mounted read-only.
- Health check on `/healthz`; `mem_limit` (starting value 768 MB, to be adjusted
  after measurement).
- CI builds the image, starts it on the demo data and checks `/healthz` and the
  home page before a release.

## Consequences
- One new runtime dependency (gunicorn), pinned and covered by the dependency
  audit.
- Worker count and limit are set from a measurement on the Pi, recorded in the
  service README.

## Alternatives considered
- **Waitress:** simpler, pure Python, but single process; a crash or a slow
  callback blocks every visitor.
- **uWSGI:** more options than needed and slower to configure correctly.

## Implementation notes (D2, 2026-12-23)
- gunicorn 27.0.1, configured in [`gunicorn.conf.py`](../../gunicorn.conf.py)
  and started as `gunicorn --config gunicorn.conf.py app:server`. Its control
  socket is disabled: it would be created in the read-only home directory, and
  nothing uses it.
- Each new worker loads the home page once before it serves visitors
  (2026-12-28). Dash registers its scripts during a worker's first request, and
  scripts requested meanwhile were refused, which left the page blank.
- Idle connections stay open for 120 seconds (2026-12-28; 5 before). The
  Cloudflare Tunnel reuses them for up to
  [90 seconds](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/configure-tunnels/origin-parameters/),
  and a request sent just as the server closed one failed with an error 502.
- `FRANCE_DASHBOARD_METRICS=off` makes `/metrics` answer 404 (ADR 0012).
- Prometheus counters are per process; the Helm chart, which scrapes them,
  sets `GUNICORN_WORKERS=1`.
- Measured on the development machine: about 140 MB with the demo data and
  150 MB with the full Gold, well under the 768 MB limit. The Pi measurement
  comes with D4.
