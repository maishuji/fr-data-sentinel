# ADR 0010: Gold data shipped as versioned releases

- **Status:** Accepted (2026-12-22)
- **Date:** 2026-12-22

## Context
Building Gold needs about 1.5 GB of downloads (1 GB for housing) and CPU time,
and the housing PRD keeps the raw archives on the development machine. The app
reads only `data/gold`, whose manifest already carries a content-derived
dataset version.

## Decision
- Gold is built and checked on the development machine (`make prepare-data`,
  quality checks included).
- Deploying data copies Gold to the Pi as
  `~/services/fr-data-sentinel/gold/releases/<dataset-version>/` (the
  `dataset_version` from the Gold manifest), with a SHA-256 list computed before
  the copy and checked on the Pi, then points the symlink `gold/current` to it
  and recreates the container, which mounts `gold/current` read-only at
  `/app/data/gold`. Docker resolves the symlink when the container is created,
  hence the recreate.
- If the health check fails, the symlink goes back to the previous release.
  The last three releases are kept; `rollback-data` switches to the previous one.
- Raw DVF and other Bronze files never leave the development machine.

## Consequences
- The Pi needs only the Gold tables (12 MB on 2026-12-21), not the 1.5 GB of sources.
- Data updates depend on the development machine; the Airflow DAG stays a
  documented option, not the production path.
- Files must be world-readable: with rootless Docker, the container user maps
  to a host user other than `maishuji`.

## Alternatives considered
- **Refresh on the Pi** (the existing `refresh` Compose profile): downloads and
  CPU on a shared host, and it would put raw DVF on the Pi.
- **Bake Gold into the image:** one artifact, but every data update needs a new
  image and the image becomes a data release.
