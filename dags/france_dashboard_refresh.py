"""Airflow DAG for the bronze -> silver -> gold dashboard refresh."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from airflow.decorators import dag, task


def _data_root() -> Path:
    return Path(os.environ.get("FRANCE_DATA_ROOT", "/opt/france-data-vigilante")) / "data"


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

    @task(retries=2, retry_delay=300)
    def archive_bronze_releases() -> dict[str, int]:
        from france_dashboard.fetch import fetch_all

        fetched, failed = fetch_all(raw_root=_data_root() / "bronze")
        if failed:
            raise RuntimeError(f"{failed} source release(s) failed to download.")
        return {"fetched": fetched, "failed": failed}

    @task(retries=1)
    def publish_silver_and_gold(_fetch_result: dict[str, int]) -> dict[str, str | int]:
        from france_dashboard.pipeline import prepare_data

        data_root = _data_root()
        frame = prepare_data(
            raw_root=data_root / "bronze",
            fallback_root=data_root,
            silver_root=data_root / "silver",
            output_root=data_root / "gold",
            legacy_output_root=data_root / "processed",
        )
        return {"rows": len(frame), "indicators": int(frame["indicator_id"].nunique())}

    publish_silver_and_gold(archive_bronze_releases())


france_dashboard_refresh()
