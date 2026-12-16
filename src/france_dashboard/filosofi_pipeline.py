"""Parse and load Insee Filosofi 2 territorial aggregates."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import pandas as pd

from .catalog import DEPARTMENTS, REGIONS

SOURCE_ID = "insee_filosofi_2023"
TIME_PERIOD = "2023"
API_HOST = "api.insee.fr"
LICENSE = "Licence Ouverte / Open Licence 2.0 (Etalab)"
LICENSE_URL = "https://www.insee.fr/fr/information/2008466"
ATTRIBUTION = "Source : Insee — Filosofi 2, revenus 2023"
MEASURES = {
    "MED_SL": ("filosofi_median_living_standard", "€ par an par unité de consommation", "EUR_YR"),
    "PR_MD60": ("filosofi_poverty_rate", "%", "PT"),
}
GEOGRAPHY_PREFIXES = {"FRANCE": "FRANCE-", "REG": "REG-", "DEP": "DEP-"}
EXPECTED_COUNTS = {"FRANCE": 1, "REG": 14, "DEP": 97}
NOTES = (
    "Instantané Filosofi 2, revenus 2023. Ne pas comparer aux résultats Filosofi 2021 : "
    "l’Insee signale une rupture méthodologique. Les communes sont exclues."
)


def _observations(document: dict[str, Any]) -> list[dict[str, Any]]:
    rows = document.get("observations")
    if not isinstance(rows, list):
        raise ValueError("Unexpected Melodi response: observations must be a list")
    if any(not isinstance(row, dict) for row in rows):
        raise ValueError("Unexpected Melodi response: invalid observation")
    return rows


def parse_filosofi_documents(documents: list[dict[str, Any]]) -> pd.DataFrame:
    """Normalize validated Melodi pages; confidential/missing observations are rejected."""
    records: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    levels: dict[tuple[str, str], set[str]] = {
        (level, measure): set() for level in EXPECTED_COUNTS for measure in MEASURES
    }
    for document in documents:
        if not isinstance(document, dict):
            raise ValueError("Unexpected Melodi page")
        for item in _observations(document):
            dimensions = item.get("dimensions", {})
            attributes = item.get("attributes", {})
            measures = item.get("measures", {})
            dimensions = dimensions if isinstance(dimensions, dict) else {}
            attributes = attributes if isinstance(attributes, dict) else {}
            measures = measures if isinstance(measures, dict) else {}
            geo = str(item.get("GEO", dimensions.get("GEO", "")))
            measure = str(item.get("FILOSOFI_MEASURE", dimensions.get("FILOSOFI_MEASURE", "")))
            level = next((name for name, prefix in GEOGRAPHY_PREFIXES.items() if geo.startswith("2026-" + prefix)), None)
            if level is None or measure not in MEASURES:
                raise ValueError(f"Unexpected Filosofi geography or measure: {geo}, {measure}")
            if str(item.get("TIME_PERIOD", dimensions.get("TIME_PERIOD"))) != TIME_PERIOD:
                raise ValueError("Unexpected Filosofi reference year")
            expected_unit = MEASURES[measure][2]
            observed_unit = dimensions.get("UNIT_MEASURE", item.get("UNIT_MEASURE"))
            if observed_unit != expected_unit:
                raise ValueError(f"Unexpected unit for Filosofi measure {measure}")
            if attributes.get("CONF_STATUS", item.get("CONF_STATUS")) != "F" or attributes.get("OBS_STATUS", item.get("OBS_STATUS")) != "A":
                continue
            raw_measure = measures.get("OBS_VALUE_NIVEAU", item.get("OBS_VALUE_NIVEAU", item.get("OBS_VALUE")))
            raw_value = raw_measure.get("value") if isinstance(raw_measure, dict) else raw_measure
            if raw_value is None:
                raise ValueError("Published Filosofi observation has no numeric value")
            try:
                value = float(raw_value)
            except (TypeError, ValueError) as error:
                raise ValueError("Published Filosofi observation has no numeric value") from error
            if not math.isfinite(value) or value < 0 or (measure == "PR_MD60" and value > 100):
                raise ValueError("Filosofi observation is outside its valid range")
            key = (geo, measure)
            if key in seen:
                raise ValueError(f"Duplicate Filosofi observation: {key}")
            seen.add(key)
            levels[(level, measure)].add(geo)
            indicator_id, unit, _ = MEASURES[measure]
            geography_id = geo.removeprefix("2026-")
            code = geography_id.split("-", 1)[-1]
            geography_name = (
                "France métropolitaine" if level == "FRANCE"
                else REGIONS.get(code, f"Région {code}") if level == "REG"
                else DEPARTMENTS.get(code, f"Département {code}")
            )
            records.append({
                "indicator_id": indicator_id, "period": TIME_PERIOD,
                "geography_id": geography_id, "geography_name": geography_name,
                "comparison_group": "France métropolitaine", "source_entity": "Insee",
                "comparability": "single_vintage", "reference_type": "calendar_year",
                "value": value, "unit": unit, "denominator": "Ménages fiscaux avec revenu disponible non négatif",
                "denominator_year": TIME_PERIOD, "population_group": "Population des ménages fiscaux",
                "nationality": "", "source_id": SOURCE_ID,
                "source_release": "Filosofi 2, revenus 2023 (géographie 2026)",
                "retrieved_at": "", "status": "published", "break_id": "filosofi_methodological_break_2023",
                "notes": NOTES, "source_maturity": "official", "license": LICENSE,
            })
    if not records:
        raise ValueError("Filosofi response contains no publishable observations")
    for (level, measure), geographies in levels.items():
        expected = EXPECTED_COUNTS[level]
        if len(geographies) != expected:
            raise ValueError(
                f"Unexpected {level} coverage for {measure}: {len(geographies)}, expected {expected}"
            )
    return pd.DataFrame(records)


def load_filosofi_series(raw_root: Path) -> list[dict[str, Any]]:
    """Load the archived, paginated Filosofi JSON snapshot recorded in the manifest."""
    manifest_path = raw_root / "manifest.json"
    if not manifest_path.exists():
        return []
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    metadata = manifest.get("sources", {}).get(SOURCE_ID)
    if not metadata:
        return []
    archive = (raw_root / metadata["path"]).resolve()
    if raw_root.resolve() not in archive.parents or not archive.is_file():
        raise ValueError("Filosofi archive path is missing or outside the archive root")
    content = archive.read_bytes()
    if hashlib.sha256(content).hexdigest() != metadata.get("sha256"):
        raise ValueError("Filosofi archive checksum does not match the Bronze manifest")
    documents = json.loads(content.decode("utf-8"))
    frame = parse_filosofi_documents(documents)
    frame["retrieved_at"] = metadata.get("retrieved_at", "")
    frame["source_release"] = metadata.get("source_release", "Filosofi 2 revenus 2023")
    return frame.to_dict(orient="records")
