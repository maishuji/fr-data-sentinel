"""Shared bronze -> silver -> gold refresh execution."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .drees_pipeline import load_drees_series
from .fetch import fetch_all
from .pipeline import prepare_data
from .rsa_pipeline import load_rsa_series
from .survey_pipeline import load_survey_series

DEFAULT_LOG_NAME = "refresh.jsonl"


class RefreshError(RuntimeError):
    """Raised when a refresh cannot safely publish a new gold snapshot."""


@dataclass(frozen=True)
class RefreshResult:
    """Summary of a completed refresh."""

    fetched: int
    rows: int
    indicators: int
    dataset_version: str
    built_at: str
    log_path: Path


def _timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _log_path(data_root: Path, log_path: Path | None) -> Path:
    return log_path if log_path is not None else data_root / "logs" / DEFAULT_LOG_NAME


def _event(log_path: Path, event: str, **fields: Any) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    record = {"timestamp": _timestamp(), "event": event, **fields}
    with log_path.open("a", encoding="utf-8") as log_file:
        log_file.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def _build_metadata(data_root: Path) -> dict[str, Any]:
    manifest_path = data_root / "gold" / "manifest.json"
    if not manifest_path.exists():
        return {}
    try:
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def archive_bronze_releases(
    data_root: Path,
    refresh: bool,
    log_path: Path | None = None,
) -> dict[str, int]:
    """Fetch and archive all registered releases, failing on any source error."""
    resolved_log_path = _log_path(data_root, log_path)
    _event(resolved_log_path, "bronze_refresh_started", refresh=refresh)
    try:
        fetched, failed = fetch_all(raw_root=data_root / "bronze", refresh=refresh)
    except Exception as error:
        _event(resolved_log_path, "bronze_refresh_failed", error=str(error))
        raise
    if failed:
        error = RefreshError(f"{failed} source release(s) failed to download.")
        _event(resolved_log_path, "bronze_refresh_failed", failed=failed, fetched=fetched, error=str(error))
        raise error
    _event(resolved_log_path, "bronze_refresh_completed", fetched=fetched)
    return {"fetched": fetched, "failed": failed}


def publish_silver_and_gold(
    data_root: Path,
    log_path: Path | None = None,
) -> dict[str, str | int]:
    """Build and publish silver and gold outputs after bronze succeeds."""
    resolved_log_path = _log_path(data_root, log_path)
    _event(resolved_log_path, "publication_started")
    try:
        if not load_survey_series(data_root / "bronze"):
            raise RefreshError(
                "Camme archive missing: fetch insee_camme before publishing gold data."
            )
        if not load_drees_series(data_root / "bronze"):
            raise RefreshError(
                "DREES archive missing: fetch drees_barometer before publishing gold data."
            )
        if not load_rsa_series(data_root / "bronze"):
            raise RefreshError(
                "RSA archives missing: fetch drees_rsa_eniacrams_trajectories, "
                "drees_rsa_national, drees_rsa_profiles, and insee_population_monthly_rsa "
                "before publishing gold data."
            )
        frame = prepare_data(
            raw_root=data_root / "bronze",
            fallback_root=data_root,
            silver_root=data_root / "silver",
            output_root=data_root / "gold",
            legacy_output_root=data_root / "processed",
            require_camme=True,
            require_drees=True,
            require_rsa=True,
        )
    except Exception as error:
        _event(resolved_log_path, "publication_failed", error=str(error))
        raise

    metadata = _build_metadata(data_root)
    result = {
        "rows": len(frame),
        "indicators": int(frame["indicator_id"].nunique()),
        "dataset_version": str(metadata.get("dataset_version", "unavailable")),
        "built_at": str(metadata.get("built_at", "unavailable")),
    }
    _event(resolved_log_path, "publication_completed", **result)
    return result


def run_refresh(
    data_root: Path = Path("data"),
    refresh: bool = False,
    log_path: Path | None = None,
) -> RefreshResult:
    """Run the complete refresh and leave the previous gold snapshot untouched on fetch failure."""
    data_root = Path(data_root)
    resolved_log_path = _log_path(data_root, log_path)
    _event(resolved_log_path, "refresh_started", refresh=refresh)
    try:
        bronze = archive_bronze_releases(data_root, refresh=refresh, log_path=resolved_log_path)
        publication = publish_silver_and_gold(data_root, log_path=resolved_log_path)
    except Exception as error:
        _event(resolved_log_path, "refresh_failed", error=str(error))
        raise

    result = RefreshResult(
        fetched=bronze["fetched"],
        rows=int(publication["rows"]),
        indicators=int(publication["indicators"]),
        dataset_version=str(publication["dataset_version"]),
        built_at=str(publication["built_at"]),
        log_path=resolved_log_path,
    )
    _event(
        resolved_log_path,
        "refresh_completed",
        fetched=result.fetched,
        rows=result.rows,
        indicators=result.indicators,
        dataset_version=result.dataset_version,
        built_at=result.built_at,
    )
    return result
