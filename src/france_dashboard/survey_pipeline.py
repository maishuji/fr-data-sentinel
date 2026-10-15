"""Normalize archived INSEE Camme SDMX observations for the dashboard."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as element_tree
from pathlib import Path

import pandas as pd

from .catalog import INDICATORS
from .sources import SURVEY_DOWNLOADS

MONTH_PATTERN = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
CAMME_NOTES = (
    "Enquête mensuelle de conjoncture auprès des ménages (Camme), France métropolitaine. "
    "Collecte téléphonique ; le solde d’opinion mesure la différence entre réponses "
    "favorables et défavorables, pas une part de personnes. Les séries CVS sont "
    "conservées telles que publiées."
)


def _source_metadata(raw_root: Path) -> dict:
    manifest_path = raw_root / "manifest.json"
    if not manifest_path.exists():
        return {}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return manifest.get("sources", {}).get("insee_camme", {})


def load_survey_series(raw_root: Path = Path("data/bronze")) -> list[pd.DataFrame]:
    """Load the explicitly registered Camme series from an archived SDMX release."""
    metadata = _source_metadata(raw_root)
    relative_path = metadata.get("path")
    if not relative_path:
        return []
    path = raw_root / relative_path
    if not path.is_file():
        raise FileNotFoundError(f"Archived INSEE Camme release not found: {path}")

    try:
        root = element_tree.fromstring(path.read_bytes())
    except element_tree.ParseError as error:
        raise ValueError("Archived INSEE Camme release is not valid SDMX XML.") from error

    spec = SURVEY_DOWNLOADS["insee_camme"]
    expected_ids = spec["series"]
    found = {series.attrib.get("IDBANK"): series for series in root.iter("Series")}
    missing_ids = set(expected_ids) - set(found)
    if missing_ids:
        raise ValueError("Archived INSEE Camme release is missing series: " + ", ".join(sorted(missing_ids)))

    frames = []
    for series_id, indicator_id in expected_ids.items():
        series = found[series_id]
        title = series.attrib.get("TITLE_FR", "").strip()
        if not title or series.attrib.get("FREQ") != "M":
            raise ValueError(f"INSEE Camme series {series_id} has missing metadata or is not monthly.")
        if series.attrib.get("UNIT_MEASURE") != "SO":
            raise ValueError(f"INSEE Camme series {series_id} is not a published opinion balance.")
        if "Données CVS" not in title:
            raise ValueError(f"INSEE Camme series {series_id} is not the selected CVS series.")

        indicator = INDICATORS[indicator_id]
        observations = []
        for observation in series.findall("Obs"):
            period = observation.attrib.get("TIME_PERIOD", "")
            if not MONTH_PATTERN.fullmatch(period):
                raise ValueError(f"INSEE Camme series {series_id} has an invalid monthly period: {period!r}.")
            raw_value = observation.attrib.get("OBS_VALUE", "").strip()
            value = float(raw_value) if raw_value else None
            observations.append(
                {
                    "indicator_id": indicator_id,
                    "period": period,
                    "geography_id": "FR",
                    "geography_name": "France",
                    "value": value,
                    "unit": indicator["unit"],
                    "denominator": "",
                    "denominator_year": "",
                    "population_group": "Ménages de France métropolitaine",
                    "source_id": "insee_camme",
                    "source_release": metadata.get("source_release", "release not recorded"),
                    "retrieved_at": metadata.get("retrieved_at", "not recorded"),
                    "status": observation.attrib.get("OBS_STATUS", "published"),
                    "break_id": "",
                    "notes": CAMME_NOTES,
                    "survey_id": "insee_camme",
                    "question_id": series_id,
                    "question_wording": title,
                    "fieldwork_start": "",
                    "fieldwork_end": "",
                    "sample_size": "",
                    "collection_mode": "telephone",
                    "survey_institute": "Insee",
                    "commissioner": "European Commission; French implementation by Insee",
                    "response_basis": "balance",
                }
            )
        if not observations:
            raise ValueError(f"INSEE Camme series {series_id} contains no observations.")
        frames.append(pd.DataFrame(observations))
    return frames
