"""Load international comparison data from archived source releases."""

from __future__ import annotations

from pathlib import Path
import json

import pandas as pd

from .countries import country_code_from_source_label, display_country_name
from .international import INTERNATIONAL_INDICATORS


WEO_INDICATORS = {
    "PPPPC": "international_gdp_per_capita_ppp",
    "NGDP_RPCH": "international_gdp_growth",
    "PCPIPCH": "international_inflation",
    "GGXWDG_NGDP": "international_public_debt_gdp",
    "LUR": "international_unemployment_rate",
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


def _latest_actual_year(value: object) -> int | None:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _status_for_year(year: int, latest_actual_year: int | None) -> str:
    if latest_actual_year is not None and year > latest_actual_year:
        return "projection or estimate"
    return "published actual or not marked provisional"


def load_international_series(raw_root: Path = Path("data/bronze")) -> list[pd.DataFrame]:
    """Load selected WEO country indicators from the archived Excel release."""
    path, metadata = _source_path(raw_root, "imf_weo")
    if path is None:
        return []

    table = pd.read_excel(path, sheet_name="Countries")
    required_columns = {"COUNTRY.ID", "COUNTRY", "INDICATOR.ID", "LATEST_ACTUAL_ANNUAL_DATA"}
    missing_columns = required_columns.difference(table.columns)
    if missing_columns:
        raise ValueError(f"IMF WEO workbook is missing columns: {', '.join(sorted(missing_columns))}")

    year_columns = [column for column in table.columns if str(column).strip().isdigit()]
    records: list[dict] = []
    for _, row in table.iterrows():
        indicator_id = WEO_INDICATORS.get(str(row["INDICATOR.ID"]).strip())
        country_code = country_code_from_source_label(str(row["COUNTRY.ID"]).strip())
        if indicator_id is None or country_code is None:
            continue

        indicator = INTERNATIONAL_INDICATORS[indicator_id]
        latest_actual_year = _latest_actual_year(row["LATEST_ACTUAL_ANNUAL_DATA"])
        source_entity = str(row["COUNTRY"]).strip()
        for year_column in year_columns:
            value = pd.to_numeric(row[year_column], errors="coerce")
            if pd.isna(value):
                continue
            year = int(str(year_column).strip())
            records.append(
                {
                    "indicator_id": indicator_id,
                    "period": str(year),
                    "geography_id": country_code,
                    "geography_name": display_country_name(country_code),
                    "value": float(value),
                    "unit": indicator["unit"],
                    "denominator": indicator["denominator"],
                    "denominator_year": str(year),
                    "population_group": indicator["definition"],
                    "source_id": "imf_weo",
                    "source_release": metadata.get("source_release", "release not recorded"),
                    "retrieved_at": metadata.get("retrieved_at", "not recorded"),
                    "status": _status_for_year(year, latest_actual_year),
                    "break_id": "",
                    "notes": indicator["coverage_note"],
                    "comparison_group": "international",
                    "source_entity": source_entity,
                    "comparability": indicator["comparability"],
                    "reference_type": "annual",
                }
            )

    if not records:
        return []
    return [pd.DataFrame(records)]
