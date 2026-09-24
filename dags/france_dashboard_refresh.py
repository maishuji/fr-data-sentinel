"""Airflow DAG for the bronze -> silver -> gold dashboard refresh."""

from __future__ import annotations

import os
from datetime import datetime, timedelta
from pathlib import Path

from airflow.decorators import dag, task


def _data_root() -> Path:
    return Path(os.environ.get("FRANCE_DATA_ROOT", "/opt/france-data-vigilante")) / "data"


def _refresh_sources() -> bool:
    return os.environ.get("FRANCE_REFRESH_MODE", "archive").casefold() != "reuse"


@dag(
    dag_id="france_dashboard_refresh",
    schedule="0 6 * * 1",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["france-dashboard", "medallion"],
    description="Fetch official releases and publish validated silver and gold tables.",
)
def france_dashboard_refresh():
    """Refresh the dashboard data products from registered official sources."""

    @task(
        retries=2,
        retry_delay=timedelta(minutes=5),
        retry_exponential_backoff=True,
        max_retry_delay=timedelta(minutes=30),
    )
    def archive_bronze_releases() -> dict[str, int]:
        from france_dashboard.refresh import archive_bronze_releases as execute_archive

        return execute_archive(_data_root(), refresh=_refresh_sources())

    @task(retries=1, retry_delay=timedelta(minutes=2))
    def publish_silver_and_gold(_fetch_result: dict[str, int]) -> dict[str, str | int]:
        from france_dashboard.refresh import publish_silver_and_gold as execute_publication

        return execute_publication(_data_root())

    publish_silver_and_gold(archive_bronze_releases())


france_dashboard_refresh()
