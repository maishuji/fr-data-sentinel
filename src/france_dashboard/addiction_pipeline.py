"""Strict offline parsers for WHO addiction estimates and Taiwan HPA surveys."""
from __future__ import annotations

import csv
import io
import json
import math
import re
from datetime import datetime
from pathlib import Path

import pandas as pd

from .countries import display_country_name
from .international import ADDICTION_INDICATORS
from .sources import ADDICTION_ISO3_COUNTRIES, INTERNATIONAL_DOWNLOADS


SOURCE_INDICATORS = {contract["source_id"]: key for key, contract in ADDICTION_INDICATORS.items()}
HPA_HEADER = ["年份別", "有效樣本數", "合計 (%)", "男性 (%)", "女性 (%)"]
HPA_YEARS = frozenset(range(2013, 2019))
GHO_REQUIRED_FIELDS = {
    "IndicatorCode", "SpatialDimType", "SpatialDim", "TimeDimType", "TimeDim",
    "Dim1Type", "Dim1", "Dim2Type", "Dim2", "Dim3Type", "Dim3",
    "NumericValue", "Low", "High", "Comments", "Date", "DataSourceDimType", "DataSourceDim",
}


def _number(value, percentage=False):
    """Keep nulls distinct from zero and reject coercion of malformed JSON values."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Invalid addiction numeric value: {value!r}")
    try:
        finite = math.isfinite(value)
    except OverflowError as error:
        raise ValueError("Addiction numeric value exceeds the supported range") from error
    if not finite or value < 0 or (percentage and value > 100):
        raise ValueError(f"Out-of-range addiction numeric value: {value!r}")
    return value


def _csv_number(text, percentage=False):
    if not text.strip():
        return None
    try:
        value = float(text)
    except ValueError as error:
        raise ValueError(f"Invalid HPA numeric value: {text!r}") from error
    return _number(value, percentage)


def _validate_gho_dimensions(row, spec, contract):
    if not isinstance(row, dict) or not GHO_REQUIRED_FIELDS <= row.keys():
        raise ValueError("Malformed GHO observation: missing required fields")
    expected = {"IndicatorCode": spec["gho_indicator"], "SpatialDimType": "COUNTRY",
                "TimeDimType": "YEAR", "Dim1Type": spec["gho_dimension_type"], "Dim1": spec["gho_dimension"]}
    if any(row[key] != value for key, value in expected.items()):
        raise ValueError("GHO indicator or observation dimensions do not match the selected series")
    if not isinstance(row["SpatialDim"], str) or row["SpatialDim"] not in ADDICTION_ISO3_COUNTRIES:
        raise ValueError("Unexpected GHO country")
    year = row["TimeDim"]
    if isinstance(year, bool) or not isinstance(year, int) or not 2000 <= year <= 2100:
        raise ValueError("Invalid GHO annual period")
    for key, value in row.items():
        match = re.fullmatch(r"Dim(\d+)(?:Type)?", key)
        if match and int(match[1]) > 1 and value is not None:
            raise ValueError("Unexpected non-null GHO unused dimension")
        if key in {"Unit", "UnitCode"} and value is not None and value != contract["unit"]:
            raise ValueError("Unexpected GHO unit dimension")
    for key in ("Comments", "Date", "DataSourceDim", "DataSourceDimType"):
        if row[key] is not None and not isinstance(row[key], str):
            raise ValueError(f"Invalid GHO {key}")
    if row["Date"] is not None:
        try:
            updated = datetime.fromisoformat(row["Date"].replace("Z", "+00:00"))
        except ValueError as error:
            raise ValueError("Invalid GHO API update timestamp") from error
        if updated.tzinfo is None:
            raise ValueError("GHO API update timestamp must include its timezone")


def parse_who_gho(document, source_id):
    """Validate a complete filtered GHO JSON page and return non-projection rows.

    ``NumericValue`` is authoritative, not the rounded display ``Value``.
    Validate every row (including projections) before excluding projections, so
    a malformed or truncated response cannot replace a good bronze release.
    """
    spec = INTERNATIONAL_DOWNLOADS.get(source_id, {})
    if spec.get("addiction_parser") != "who_gho":
        raise ValueError("Unknown WHO addiction source")
    if not isinstance(document, dict) or "error" in document:
        raise ValueError("Unexpected GHO response")
    count, observations = document.get("@odata.count"), document.get("value")
    if isinstance(count, bool) or not isinstance(count, int) or count <= 0:
        raise ValueError("Missing or invalid GHO count")
    if not isinstance(observations, list) or count != len(observations) or document.get("@odata.nextLink"):
        raise ValueError("Truncated GHO response: count mismatch or nextLink")
    contract = ADDICTION_INDICATORS[SOURCE_INDICATORS[source_id]]
    percentage = contract["measure_type"] == "percentage"
    records, keys = [], set()
    for row in observations:
        _validate_gho_dimensions(row, spec, contract)
        country = ADDICTION_ISO3_COUNTRIES[row["SpatialDim"]]
        year = str(row["TimeDim"])
        key = (country, year)
        if key in keys:
            raise ValueError(f"Duplicate GHO observation key: {key}")
        keys.add(key)
        value = _number(row["NumericValue"], percentage)
        lower, upper = _number(row["Low"], percentage), _number(row["High"], percentage)
        if lower is not None and upper is not None and lower > upper:
            raise ValueError("GHO uncertainty interval is inverted")
        if value is not None and ((lower is not None and lower > value) or (upper is not None and upper < value)):
            raise ValueError("GHO value lies outside its uncertainty interval")
        if "projection" in (row["Comments"] or "").casefold():
            continue
        notes = {key: row.get(key) for key in (
            "Id", "IndicatorCode", "SpatialDim", "NumericValue", "Value", "Low", "High",
            "Comments", "Date", "DataSourceDim", "DataSourceDimType",
        )}
        notes["Date_semantics"] = "API update timestamp, not a publication date"
        records.append({
            "geography_id": country, "period": year, "value": value,
            "value_lower": lower, "value_upper": upper,
            "status": "modelled estimate" if percentage else "recorded consumption; may include imputation",
            "notes": json.dumps(notes, ensure_ascii=False, sort_keys=True, allow_nan=False),
        })
    return records


def parse_taiwan_hpa_smoking(content):
    """Parse the pinned six-year national CSV, converting ROC years to Gregorian."""
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError("HPA CSV must be UTF-8") from error
    try:
        rows = list(csv.reader(io.StringIO(text), strict=True))
    except csv.Error as error:
        raise ValueError("Malformed HPA CSV") from error
    if not rows or [cell.strip() for cell in rows[0]] != HPA_HEADER:
        raise ValueError("Unexpected HPA national CSV headers")
    records, years = [], set()
    for row in rows[1:]:
        if not row or all(not cell.strip() for cell in row):
            continue
        if len(row) != len(HPA_HEADER):
            raise ValueError("Malformed HPA national CSV row")
        match = re.fullmatch(r"民國([1-9]\d{1,2})年", row[0].strip())
        if match is None:
            raise ValueError("Expected a national annual HPA ROC year, not a subnational/monthly row")
        year = int(match[1]) + 1911
        if year not in HPA_YEARS or year in years:
            raise ValueError("Invalid or duplicate HPA year: expected exactly 2013–2018")
        years.add(year)
        sample_text = row[1].strip()
        if sample_text and (not sample_text.isdecimal() or int(sample_text) <= 0):
            raise ValueError("Invalid HPA effective survey sample size")
        value = _csv_number(row[2], percentage=True)
        _csv_number(row[3], percentage=True)
        _csv_number(row[4], percentage=True)
        records.append({
            "geography_id": "TW", "period": str(year), "value": value,
            "value_lower": None, "value_upper": None, "status": "national survey",
            "notes": "HPA 2000 population adjusted; adults aged 18+; current cigarette smoking. "
                     f"Effective survey sample size={sample_text or 'not provided'}; survey sample, "
                     "not population denominator or smoker count. TW national context only.",
        })
    if years != HPA_YEARS:
        raise ValueError("Incomplete pinned HPA CSV: expected all six national years 2013–2018")
    return records


def addiction_release_description(source_id, extracted_at, api_updates=()):
    """Describe extraction/update provenance without inventing a release date."""
    if source_id.startswith("who_gho_"):
        updates = ", ".join(api_updates) or "not provided"
        return f"GHO snapshot; extraction {extracted_at}; API update timestamp(s) {updates}; publication date not provided"
    return f"HPA national survey 2013–2018; extraction {extracted_at}; publication date not provided"


def validate_addiction_content(content, source_id):
    """Validate download bytes before archival and return API update timestamps."""
    spec = INTERNATIONAL_DOWNLOADS[source_id]
    if spec["addiction_parser"] == "who_gho":
        try:
            document = json.loads(content)
        except (ValueError, UnicodeDecodeError) as error:
            raise ValueError("Invalid GHO JSON") from error
        observations = parse_who_gho(document, source_id)
        if not any(row["value"] is not None for row in observations):
            raise ValueError("GHO snapshot has no finite non-projection historical values")
        return sorted({row["Date"] for row in document["value"] if row["Date"] is not None})
    if spec["addiction_parser"] == "taiwan_hpa_smoking":
        observations = parse_taiwan_hpa_smoking(content)
        if not any(row["value"] is not None for row in observations):
            raise ValueError("HPA snapshot has no finite historical values")
        return []
    raise ValueError("Unknown addiction download parser")


def _mark_gho_source_breaks(document, observations, source_id):
    identities = {
        (ADDICTION_ISO3_COUNTRIES[row["SpatialDim"]], str(row["TimeDim"])):
        tuple((row[field] or "").strip() or None for field in ("DataSourceDimType", "DataSourceDim"))
        for row in document["value"]
    }
    previous, pending = {}, set()
    for row in sorted(observations, key=lambda item: (item["geography_id"], int(item["period"]))):
        country, year = row["geography_id"], row["period"]
        identity = identities[country, year]
        # Known/unknown transitions are conservative breaks; API dates are not
        # identities. Carry breaks across nulls, which charts omit from traces.
        if country in previous and identity != previous[country]:
            pending.add(country)
        row["break_id"] = ""
        if country in pending:
            row["break_id"] = f"{source_id}_{country}_{year}_datasource_change"
            if row["value"] is not None:
                pending.remove(country)
        previous[country] = identity


def load_addiction_series(raw_root=Path("data/bronze")):
    """Normalize archived addiction sources only; never make live requests."""
    manifest_path = raw_root / "manifest.json"
    sources = json.loads(manifest_path.read_text(encoding="utf-8")).get("sources", {}) if manifest_path.exists() else {}
    records = []
    for source_id, indicator_id in SOURCE_INDICATORS.items():
        metadata = sources.get(source_id, {})
        if not metadata.get("path"):
            continue
        path = raw_root / metadata["path"]
        if not path.is_file():
            continue
        content = path.read_bytes()
        spec, contract = INTERNATIONAL_DOWNLOADS[source_id], ADDICTION_INDICATORS[indicator_id]
        if spec["addiction_parser"] == "who_gho":
            document = json.loads(content)
            observations = parse_who_gho(document, source_id)
            _mark_gho_source_breaks(document, observations, source_id)
            updates = sorted({row["Date"] for row in document["value"] if row["Date"] is not None})
        else:
            observations, updates = parse_taiwan_hpa_smoking(content), []
        extracted_at = metadata.get("retrieved_at", "not recorded")
        release = addiction_release_description(source_id, extracted_at, updates)
        lineage = json.dumps({"bronze_source_id": source_id, **metadata}, ensure_ascii=False, sort_keys=True)
        for row in observations:
            country = row["geography_id"]
            records.append({
                **row, "indicator_id": indicator_id, "geography_name": display_country_name(country),
                "source_entity": display_country_name(country), "comparison_group": "international",
                **{field: contract[field] for field in ("unit", "denominator", "population_group", "comparability", "reference_type", "measure_type")},
                "denominator_year": row["period"], "nationality": "all", "category": "",
                "source_id": source_id, "source_release": release, "retrieved_at": extracted_at, "break_id": row.get("break_id", ""),
                "count": None, "count_unit": "", "denominator_value": None,
                "notes": contract["coverage_note"] + " " + row["notes"] + " " + lineage,
            })
    return [pd.DataFrame.from_records(records)] if records else []
