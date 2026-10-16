# Airflow deployment notes

france_dashboard_refresh.py is the production orchestration boundary. It uses
the same shared runner as the local CLI and Compose refresh profile:

- archive_bronze_releases fetches registered releases into data/bronze/. Any
  failed source raises an Airflow task failure, so publication does not
  continue.
- publish_silver_and_gold builds and validates data/silver/, then writes the
  app-facing data/gold/ products.
- The scheduled archive task retries twice with five-minute exponential
  backoff, capped at 30 minutes. Publication retries once after two minutes.
- Structured refresh events are appended to data/logs/refresh.jsonl. Airflow
  task logs remain the operator-facing execution log and must be placed on
  persistent storage in production.

Set FRANCE_DATA_ROOT to the mounted project root in the Airflow deployment; the
DAG reads and writes its data/ child. The DAG uses refresh=True so a scheduled
run checks the registered official sources and archives a new release when the
content changes. A failed refresh leaves the previous gold snapshot available
because the publication task is downstream of the archive task. The shared
publication runner also requires a valid archived INSEE Camme release before
writing any Gold outputs. This prevents an older or incomplete bronze snapshot
(including `FRANCE_REFRESH_MODE=reuse`) from silently removing all three survey
series from the dashboard. If the archive is missing, fetch `insee_camme` on the
same data volume before rerunning the publication task.

For local recovery, use:

~~~bash
make refresh-data
~~~

or run the optional Compose profile:

~~~bash
make compose-refresh
~~~

Both commands use scripts/run_refresh.py, write the same JSONL event log under
data/logs/, and return a non-zero exit code on fetch or publication failure.
The local Make/CLI commands remain available if Airflow is unavailable.

For an offline DAG smoke test against an already archived bronze snapshot, set
FRANCE_REFRESH_MODE=reuse. Production and scheduled runs should leave this
unset so the DAG checks for new official releases. The archive task includes
`insee_camme` through the shared source registry; no separate Airflow task is
needed.
