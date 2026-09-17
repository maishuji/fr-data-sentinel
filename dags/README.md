# Airflow deployment notes

`france_dashboard_refresh.py` is the production orchestration boundary. It
archives registered source releases under `data/bronze/`, validates and writes
`data/silver/`, then publishes `data/gold/`. The same Python functions remain
available through `make fetch-data` and `make prepare-data` for local recovery.

Set `FRANCE_DATA_ROOT` to the mounted project data volume in the Airflow
deployment. The DAG deliberately fails when a registered source cannot be
downloaded; it never publishes a partial gold snapshot.
