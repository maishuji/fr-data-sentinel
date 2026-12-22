# ADR 0009: Production container: gunicorn and a hardened runtime

- **Status:** Accepted (2026-12-22)
- **Date:** 2026-12-22

## Context
The image starts `python app.py`, which runs Flask's development server. The
app reads only Gold, serves `/healthz` and `/metrics`, and holds no secrets or
user data.

## Decision
- Serve the Dash app's Flask server (`app.server`) with **gunicorn**: 2 worker
  processes with 4 threads each (`gthread`), `--preload` so the tables are loaded once before the workers fork (memory
  pages are shared copy-on-write), a request timeout, and access logs on stdout. `app.run` stays
  for local development only.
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
