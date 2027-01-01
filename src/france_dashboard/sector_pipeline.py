"""Value added by sector and car industry series from Eurostat (ADRs 0014 and 0015).

Every share is computed here from the industry and ``TOTAL`` of the same
country, year and unit. Both inputs stay in the row (``count`` and
``denominator_value``) so that a reader can rebuild the share.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from .catalog import INDICATORS
from .countries import display_country_name
from .eurostat import eurostat_segments, eurostat_status, explains_missing, parse_jsonstat_cube
from .sources import SECTOR_COUNTRIES, SECTOR_EUROSTAT_SERIES

# Official French labels of the NACE Rev. 2 A*10 breakdown. ``C`` is part of
# ``B-E``; it is kept as a detail row, never added to the other sectors.
SECTOR_LABELS = {
    "A": "Agriculture, sylviculture et pêche",
    "B-E": "Industrie (hors construction)",
    "C": "dont industrie manufacturière",
    "F": "Construction",
    "G-I": "Commerce, transports, hébergement et restauration",
    "J": "Information et communication",
    "K": "Activités financières et d’assurance",
    "L": "Activités immobilières",
    "M_N": "Activités spécialisées, scientifiques et techniques, services administratifs et de soutien",
    "O-Q": "Administration publique, enseignement, santé humaine et action sociale",
    "R-U": "Arts, spectacles, activités récréatives et autres services",
}
# The ten sectors that add up to TOTAL (C is inside B-E).
SECTOR_PARTITION = tuple(code for code in SECTOR_LABELS if code != "C")
SECTOR_GEOGRAPHIES = {"FR": "France", "EU27_2020": "Union européenne (27 pays)"}
CAR_INDUSTRY = "C29"

SECTOR_SHARE = "economy_sector_value_added_share"
CAR_VALUE_ADDED_SHARE = "car_industry_value_added_share"
CAR_EMPLOYMENT_SHARE = "car_industry_employment_share"
CAR_PRODUCTION_INDEX = "car_industry_production_index"
SECTOR_INDICATORS = (SECTOR_SHARE, CAR_VALUE_ADDED_SHARE, CAR_EMPLOYMENT_SHARE, CAR_PRODUCTION_INDEX)

_SHARE_SOURCES = {
    "eurostat_sector_value_added": (SECTOR_SHARE, SECTOR_LABELS, tuple(SECTOR_GEOGRAPHIES), "millions d’euros courants"),
    "eurostat_car_value_added": (CAR_VALUE_ADDED_SHARE, {CAR_INDUSTRY: "Fabrication automobile (C29)"},
                                 SECTOR_COUNTRIES, "millions d’euros courants"),
    "eurostat_car_employment": (CAR_EMPLOYMENT_SHARE, {CAR_INDUSTRY: "Fabrication automobile (C29)"},
                                SECTOR_COUNTRIES, "milliers de personnes"),
}


def _geography_name(code: str) -> str:
    return SECTOR_GEOGRAPHIES.get(code) or display_country_name(code)


def _check_dimensions(document: dict[str, Any], spec: dict[str, Any], source_id: str) -> None:
    """Refuse a response whose dimensions differ from the query in ``sources.py``."""
    allowed = {*spec["filters"], "time"} | ({"nace_r2"} if source_id == "eurostat_sector_value_added" else set())
    extra = set(document.get("id", [])) - allowed
    if extra:
        raise ValueError(f"{source_id}: unexpected Eurostat dimensions {sorted(extra)}.")
    for dimension, expected in spec["filters"].items():
        expected_codes = set(expected) if isinstance(expected, list) else {expected}
        indexes = document.get("dimension", {}).get(dimension, {}).get("category", {}).get("index", {})
        if set(indexes) != expected_codes:
            raise ValueError(f"{source_id}: Eurostat dimension {dimension} is {sorted(indexes)}, expected {sorted(expected_codes)}.")
    if source_id == "eurostat_sector_value_added":
        codes = set(document.get("dimension", {}).get("nace_r2", {}).get("category", {}).get("index", {}))
        missing = {"TOTAL", *SECTOR_LABELS} - codes
        if missing:
            raise ValueError(f"{source_id}: sectors missing from the response: {sorted(missing)}.")


def _source_entities(document: dict[str, Any]) -> dict[str, str]:
    return document.get("dimension", {}).get("geo", {}).get("category", {}).get("label", {})


def _periods_between(first: str, last: str) -> list[str]:
    """Every annual (``YYYY``) or monthly (``YYYY-MM``) period from first to last."""
    if len(first) == 4:
        return [str(year) for year in range(int(first), int(last) + 1)]
    months = pd.period_range(first, last, freq="M")
    return [str(month) for month in months]


def _check_no_silent_gap(series: list[tuple[str, bool, bool]], label: str) -> None:
    """Block an absent value whose source does not say why, inside the series' own published range.

    ``series`` holds (period, published, excused). Periods after the last published value (a year not
    yet released) are not gaps: each country is shown up to its own last year.
    """
    published = [period for period, is_published, _ in series if is_published]
    if not published:
        return
    known = {period: (is_published, excused) for period, is_published, excused in series}
    for period in _periods_between(published[0], published[-1]):
        is_published, excused = known.get(period, (False, False))
        if not is_published and not excused:
            raise ValueError(f"{label}: value missing without a flag in {period}.")


def _base_row(indicator_id: str, source_id: str, spec: dict[str, Any], metadata: dict[str, Any],
              release: str, geography_id: str, entity: str) -> dict[str, Any]:
    indicator = INDICATORS[indicator_id]
    return {
        "indicator_id": indicator_id,
        "geography_id": geography_id,
        "geography_name": _geography_name(geography_id),
        "source_entity": entity or geography_id,
        "comparability": "comparable",
        "unit": indicator["unit"],
        "denominator": indicator["denominator"],
        "population_group": indicator["description"],
        "source_id": source_id,
        "source_release": release,
        "retrieved_at": metadata.get("retrieved_at", "not recorded"),
        "notes": indicator["note"],
        "measure_type": indicator["measure_type"],
        "source_series_id": spec["dataset"],
        "license": metadata.get("license", "Eurostat reuse policy"),
    }


def _share_rows(cells: list[dict[str, Any]], source_id: str, spec: dict[str, Any],
                metadata: dict[str, Any], release: str, entities: dict[str, str]) -> list[dict[str, Any]]:
    indicator_id, industries, geographies, count_unit = _SHARE_SOURCES[source_id]
    by_key = {(cell["geo"], cell["nace_r2"], cell["time"]): cell for cell in cells}
    rows = []
    for geography_id in geographies:
        periods = sorted({cell["time"] for cell in cells if cell["geo"] == geography_id})
        for industry in industries:
            series, inputs = [], {}
            for period in periods:
                part = by_key.get((geography_id, industry, period), {"value": None, "flags": ""})
                total = by_key.get((geography_id, "TOTAL", period), {"value": None, "flags": ""})
                flags = part["flags"] + total["flags"]
                share = None
                if part["value"] is not None and total["value"]:
                    share = part["value"] / total["value"] * 100
                series.append((period, share, flags))
                inputs[period] = (part["value"], total["value"], total["flags"], part["flags"])
            label = f"{source_id} {geography_id} {industry}"
            # Every absent input needs a flag of its own that explains it (confidential…).
            _check_no_silent_gap([
                (period, share is not None,
                 (part_value is not None or explains_missing(part_flags))
                 and (total_value is not None or explains_missing(total_flags)))
                for (period, share, _), (part_value, total_value, total_flags, part_flags)
                in zip(series, (inputs[period] for period in periods))
            ], label)
            kept = {period: (value, flags, break_id)
                    for period, value, flags, break_id in eurostat_segments(series, label.replace(" ", "_"))}
            for period, value, flags in series:
                if period in kept:
                    value, flags, break_id = kept[period]
                elif ((inputs[period][0] is None and explains_missing(inputs[period][3]))
                      or (inputs[period][1] is None and explains_missing(inputs[period][2]))):
                    break_id = ""  # an input is confidential or otherwise withheld: shown as "non publié"
                else:
                    continue  # not published yet, whatever the flags of the total
                part_value, total_value, total_flags, _ = inputs[period]
                rows.append({
                    **_base_row(indicator_id, source_id, spec, metadata, release, geography_id,
                                entities.get(geography_id, "")),
                    "period": period,
                    "reference_type": "annual",
                    "value": value,
                    "category": industry,
                    "count": part_value,
                    "count_unit": count_unit,
                    "denominator_value": total_value,
                    "denominator_year": period,
                    "denominator_source_id": source_id,
                    "denominator_source_release": release,
                    "denominator_status": eurostat_status(total_flags),
                    "status": eurostat_status(flags),
                    "break_id": break_id,
                })
    return rows


def _index_rows(cells: list[dict[str, Any]], source_id: str, spec: dict[str, Any],
                metadata: dict[str, Any], release: str, entities: dict[str, str]) -> list[dict[str, Any]]:
    series = sorted((cell["time"], cell["value"], cell["flags"]) for cell in cells)
    _check_no_silent_gap([(period, value is not None, explains_missing(flags)) for period, value, flags in series],
                         source_id)
    kept = {period: (value, flags, break_id) for period, value, flags, break_id in eurostat_segments(series, source_id)}
    rows = []
    for period, value, flags in series:
        if period in kept:
            value, flags, break_id = kept[period]
        elif explains_missing(flags):
            break_id = ""
        else:
            continue
        rows.append({
            **_base_row(CAR_PRODUCTION_INDEX, source_id, spec, metadata, release, "FR", entities.get("FR", "")),
            "period": period,
            "reference_type": "monthly",
            "value": value,
            "category": CAR_INDUSTRY,
            "status": eurostat_status(flags),
            "break_id": break_id,
        })
    return rows


def sector_rows(source_id: str, document: dict[str, Any], metadata: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Check one Eurostat response and build its rows; raise ``ValueError`` when it is unusable.

    The fetch step calls it too, so that a bad response never replaces the last good archive.
    """
    spec = SECTOR_EUROSTAT_SERIES[source_id]
    metadata = metadata or {}
    _check_dimensions(document, spec, source_id)
    release = document.get("updated", metadata.get("source_release", "release not recorded"))
    cells = parse_jsonstat_cube(document)
    entities = _source_entities(document)
    if source_id == "eurostat_car_production_index":
        return _index_rows(cells, source_id, spec, metadata, release, entities)
    return _share_rows(cells, source_id, spec, metadata, release, entities)


def load_sector_series(raw_root: Path = Path("data/bronze")) -> list[pd.DataFrame]:
    """Build the sector and car industry rows from the archived Eurostat responses."""
    manifest_path = raw_root / "manifest.json"
    sources = json.loads(manifest_path.read_text(encoding="utf-8")).get("sources", {}) if manifest_path.exists() else {}
    rows: list[dict[str, Any]] = []
    for source_id in SECTOR_EUROSTAT_SERIES:
        metadata = sources.get(source_id, {})
        path = raw_root / metadata["path"] if metadata.get("path") else None
        if path is None or not path.is_file():
            continue
        rows.extend(sector_rows(source_id, json.loads(path.read_text(encoding="utf-8")), metadata))
    return [pd.DataFrame(rows)] if rows else []
