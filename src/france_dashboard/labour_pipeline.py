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


def _load_taiwan_unemployment(raw_root: Path, metadata: dict) -> list[dict]:
    relative_path = metadata.get("path")
    if not relative_path:
        return []
    path = raw_root / relative_path
    if not path.is_file():
        return []
    document = json.loads(path.read_text(encoding="utf-8"))
    if (
        document.get("funid") != "A040107010"
        or document.get("cycle") != 4
        or document.get("colh", [[], []])[:2] != [["失業率(%)"], ["合計"]]
    ):
        raise ValueError("Unexpected DGBAS unemployment table structure")
    rows = document.get("row", [])
    values = document.get("orgdata", [])
    if len(values) != 1 or len(rows) != len(values[0]):
        raise ValueError("DGBAS unemployment periods and values do not align")

    indicator = INTERNATIONAL_INDICATORS["international_unemployment_rate"]
    records = []
    for row, value in zip(rows, values[0]):
        period_label = str(row[0]).strip() if row else ""
        if not period_label.endswith("年"):
            raise ValueError("Unexpected DGBAS unemployment period")
        year = int(period_label.removesuffix("年")) + 1911
        if year <= 2020:
            continue
        numeric_value = pd.to_numeric(value, errors="coerce")
        if pd.isna(numeric_value):
            continue
        records.append(
            {
                "indicator_id": "international_unemployment_rate",
                "period": str(year),
                "geography_id": "TW",
                "geography_name": display_country_name("TW"),
                "value": float(numeric_value),
                "unit": indicator["unit"],
                "denominator": indicator["denominator"],
                "denominator_year": str(year),
                "population_group": "Population civile âgée de 15 ans ou plus, en emploi ou au chômage",
                "source_id": "taiwan_dgbas_unemployment",
                "source_release": metadata.get("source_release", "release not recorded"),
                "retrieved_at": metadata.get("retrieved_at", "not recorded"),
                "status": "published; national series",
                "break_id": "taiwan_dgbas_2021" if year == 2021 else "",
                "notes": (
                    "Série nationale DGBAS, population civile de 15 ans ou plus ; Taiwan Area hors "
                    "Kinmen et Lienchiang. La période nationale de recherche d’emploi peut différer "
                    "de la définition harmonisée de la 19e CIST utilisée par ILOSTAT."
                ),
                "comparison_group": "international",
                "source_entity": "Taiwan (ROC)",
                "comparability": "limited",
                "reference_type": "annual",
            }
        )
    return records


def load_ilostat_series(raw_root: Path = Path("data/bronze")) -> list[pd.DataFrame]:
    """Load ILOSTAT labour series and Taiwan's documented national continuation."""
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
            taiwan_national_continuation = (
                indicator_id == "international_unemployment_rate"
                and country_code == "TW"
                and period.isdigit()
                and int(period) > 2020
            )
            if taiwan_national_continuation:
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

    manifest = _read_manifest(raw_root)
    records.extend(
        _load_taiwan_unemployment(
            raw_root,
            manifest.get("sources", {}).get("taiwan_dgbas_unemployment", {}),
        )
    )
    return [pd.DataFrame(records)] if records else []
