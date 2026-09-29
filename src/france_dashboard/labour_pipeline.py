"""Load comparable labour indicators from ILOSTAT's 19th-ICLS flows."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .countries import country_code_from_source_label, display_country_name
from .international import INTERNATIONAL_INDICATORS


ILOSTAT_SOURCES = {
    "ilostat_unemployment": "international_unemployment_rate",
    "ilostat_employment": "international_employment_rate",
}


def _read_manifest(raw_root: Path) -> dict:
    manifest_path = raw_root / "manifest.json"
    if not manifest_path.exists():
        return {"sources": {}}
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def _source_path(raw_root: Path, source_id: str) -> tuple[Path | None, dict]:
    manifest = _read_manifest(raw_root)
    metadata = manifest.get("sources", {}).get(source_id, {})
    relative_path = metadata.get("path")
    if not relative_path:
        return None, metadata
    path = raw_root / relative_path
    return (path, metadata) if path.is_file() else (None, metadata)


def load_ilostat_series(raw_root: Path = Path("data/bronze")) -> list[pd.DataFrame]:
    """Load total-sex, age-15-plus annual observations from ILOSTAT."""
    records: list[dict] = []
    for source_id, indicator_id in ILOSTAT_SOURCES.items():
        path, metadata = _source_path(raw_root, source_id)
        if path is None:
            continue
        table = pd.read_csv(path, dtype=str)
        required_columns = {"REF_AREA", "FREQ", "SEX", "AGE", "TIME_PERIOD", "OBS_VALUE"}
        missing_columns = required_columns.difference(table.columns)
        if missing_columns:
            raise ValueError(f"ILOSTAT data is missing columns: {', '.join(sorted(missing_columns))}")

        selected = table[
            table["FREQ"].eq("A")
            & table["SEX"].eq("SEX_T")
            & table["AGE"].eq("AGE_YTHADULT_YGE15")
        ]
        indicator = INTERNATIONAL_INDICATORS[indicator_id]
        for _, row in selected.iterrows():
            source_label = str(row["REF_AREA"]).strip()
            country_code = country_code_from_source_label(source_label)
            value = pd.to_numeric(row["OBS_VALUE"], errors="coerce")
            period = str(row["TIME_PERIOD"]).strip()
            if country_code is None or pd.isna(value) or not period:
                continue

            observation_status = str(row.get("OBS_STATUS", "")).strip()
            status = "published"
            if observation_status and observation_status.casefold() != "nan":
                status = f"published; status={observation_status}"
            source_name = str(row.get("SOURCE", "")).strip()
            notes = indicator["coverage_note"]
            if source_name and source_name.casefold() != "nan":
                notes = f"{notes} National source: {source_name}."
            records.append(
                {
                    "indicator_id": indicator_id,
                    "period": period,
                    "geography_id": country_code,
                    "geography_name": display_country_name(country_code),
                    "value": float(value),
                    "unit": indicator["unit"],
                    "denominator": indicator["denominator"],
                    "denominator_year": period,
                    "population_group": indicator["definition"],
                    "source_id": "ilostat",
                    "source_release": metadata.get("source_release", "release not recorded"),
                    "retrieved_at": metadata.get("retrieved_at", "not recorded"),
                    "status": status,
                    "break_id": "",
                    "notes": notes,
                    "comparison_group": "international",
                    "source_entity": source_label,
                    "comparability": indicator["comparability"],
                    "reference_type": "annual",
                }
            )

    return [pd.DataFrame(records)] if records else []
