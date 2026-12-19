# ADR 0001: Layered pipeline with checked provenance

- **Status:** Accepted (retroactive: documents the existing design)
- **Date:** 2026-12-19

## Context
The dashboard combines many public sources whose files change, move or
disappear. Readers must be able to trace each figure to a file, a release and a
licence, and a broken download must never replace good data with bad data.

## Decision
- **Bronze:** downloaded files kept as received, with a manifest per source
  (source URL, landing page, publisher, licence, retrieval time, SHA-256).
- **Silver:** normalized observations (indicator, geography, period, value,
  unit, status, source, release).
- **Gold:** the table the app reads, plus the indicator catalogue and a
  dataset version derived from its content.
- Validators check each source's structure and the manifest provenance against
  the source registry (`sources.py`). Quality checks run before publication. A
  failed build keeps the previous Gold.
- The app reads Gold only. A small committed sample (`demo/gold`) lets the app
  run without downloads.

## Consequences
- New sources must add a registry entry, a strict parser and fixtures.
- Changing a registered URL or licence needs a manifest refresh (see the
  description sync in `fetch.py`).
- Raw files stay out of git; only the demo sample is committed.
