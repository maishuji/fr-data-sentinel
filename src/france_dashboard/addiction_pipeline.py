"""Strict offline parsers for WHO addiction estimates and Taiwan HPA surveys."""
from __future__ import annotations

import csv
import io
import json
import math
import re
from datetime import datetime
from pathlib import Path
from zipfile import BadZipFile

import pandas as pd
from openpyxl import load_workbook

from .countries import display_country_name
from .international import ADDICTION_INDICATORS
from .sources import (
    ADDICTION_ISO3_COUNTRIES, EUROSTAT_ADDICTION_GEOGRAPHIES,
    INTERNATIONAL_DOWNLOADS, WHO_GHE_MORTALITY_COUNTRIES,
)


SOURCE_INDICATORS = {}
for _indicator_id, _contract in ADDICTION_INDICATORS.items():
    SOURCE_INDICATORS.setdefault(_contract["source_id"], []).append(_indicator_id)
GHE_MORTALITY_YEARS = (2000, 2010, 2015, 2019, 2020, 2021, 2022, 2023)
GHE_MORTALITY_CAUSES = {
    860: "addiction_alcohol_use_disorder_crude_mortality_rate",
    870: "addiction_drug_use_disorder_crude_mortality_rate",
}
GHE_COUNTRY_HEADER_ROW = 8
GHE_COUNTRY_CATEGORY_ROW = 9
GHE_DATA_START_ROW = 11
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


def parse_eurostat_drug_mortality(document):
    """Validate and flatten the pinned Eurostat national JSON-stat selection."""
    source_id = "eurostat_addiction_drug_dependence_mortality"
    spec = INTERNATIONAL_DOWNLOADS[source_id]
    if not isinstance(document, dict) or document.get("class") != "dataset":
        raise ValueError("Unexpected Eurostat addiction response")
    dimensions = ("freq", "unit", "sex", "age", "icd10", "geo", "time")
    if document.get("id") != list(dimensions):
        raise ValueError("Unexpected Eurostat addiction dimension order")
    try:
        source_time_index = document["dimension"]["time"]["category"]["index"]
        years = tuple(sorted(source_time_index, key=lambda year: source_time_index[year]))
    except (KeyError, TypeError) as error:
        raise ValueError("Missing Eurostat addiction time dimension") from error
    if (not years or any(not isinstance(year, str) or not year.isdecimal()
                         or not 2011 <= int(year) <= 2100 for year in years)
            or [int(year) for year in years] != list(range(2011, int(years[-1]) + 1))):
        raise ValueError("Unexpected Eurostat addiction annual time range")
    expected = {
        "freq": ("A",), "unit": ("RT",), "sex": ("T",), "age": ("TOTAL",),
        "icd10": ("TOXICO",), "geo": tuple(spec["geographies"]), "time": years,
    }
    indexes = {}
    for name in dimensions:
        try:
            actual = document["dimension"][name]["category"]["index"]
        except (KeyError, TypeError) as error:
            raise ValueError(f"Missing Eurostat addiction dimension {name}") from error
        if not isinstance(actual, dict) or set(actual) != set(expected[name]):
            raise ValueError(f"Unexpected Eurostat addiction dimension values for {name}")
        if set(actual.values()) != set(range(len(expected[name]))):
            raise ValueError(f"Invalid Eurostat addiction dimension index for {name}")
        indexes[name] = actual
    sizes = [len(expected[name]) for name in dimensions]
    if document.get("size") != sizes:
        raise ValueError("Unexpected Eurostat addiction dimension sizes")
    values = document.get("value")
    statuses = document.get("status", {})
    if not isinstance(values, dict) or not isinstance(statuses, dict):
        raise ValueError("Malformed Eurostat addiction values or statuses")
    total = math.prod(sizes)
    for index, value in values.items():
        if not isinstance(index, str) or not index.isdecimal() or int(index) >= total:
            raise ValueError("Invalid Eurostat addiction observation index")
        _number(value)
    if any(not isinstance(index, str) or not index.isdecimal() or int(index) >= total
           or not isinstance(flag, str) or not flag for index, flag in statuses.items()):
        raise ValueError("Invalid Eurostat addiction observation status")
    extension = document.get("extension", {})
    status_labels = extension.get("status", {}).get("label", {}) if isinstance(extension, dict) else {}
    if not isinstance(status_labels, dict):
        raise ValueError("Malformed Eurostat addiction status labels")
    records = []
    for geo_code in expected["geo"]:
        geo_index = indexes["geo"][geo_code]
        country = EUROSTAT_ADDICTION_GEOGRAPHIES[geo_code]
        for year in expected["time"]:
            time_index = indexes["time"][year]
            flat_index = geo_index * len(expected["time"]) + time_index
            raw = values.get(str(flat_index))
            flag = statuses.get(str(flat_index), "")
            notes = ""
            if flag:
                label = status_labels.get(flag, flag)
                notes = f"Eurostat observation flag: {flag} ({label})."
            records.append({"geography_id": country, "period": year, "value": _number(raw),
                            "value_lower": None, "value_upper": None,
                            "status": "registered deaths; " + (f"Eurostat flag {flag}" if flag else "published"),
                            "source_flag": flag, "notes": notes})
    if not any(row["value"] is not None for row in records):
        raise ValueError("Eurostat addiction snapshot has no numeric observations")
    return records


def parse_who_ghe_mortality(content):
    """Parse audited WHO GHE cause-specific crude mortality workbooks."""
    expected_sheets = {"Notes", *(f"CDR {year}" for year in GHE_MORTALITY_YEARS)}
    try:
        workbook = load_workbook(io.BytesIO(content), data_only=True, read_only=False)
    except (BadZipFile, OSError, ValueError, KeyError) as error:
        raise ValueError("Invalid WHO GHE mortality workbook") from error
    try:
        if set(workbook.sheetnames) != expected_sheets:
            raise ValueError("Unexpected WHO GHE mortality workbook sheets")
        parsed = {indicator_id: [] for indicator_id in GHE_MORTALITY_CAUSES.values()}
        for year in GHE_MORTALITY_YEARS:
            sheet = workbook[f"CDR {year}"]
            if (sheet.cell(7, 1).value != "Sex" or sheet.cell(7, 2).value != "GHE code"
                    or sheet.cell(7, 4).value != "GHE cause" or sheet.cell(8, 7).value != "ISO-3 Code"):
                raise ValueError("Unexpected WHO GHE mortality worksheet headers")
            codes = {}
            for column in range(8, sheet.max_column + 1):
                code = sheet.cell(GHE_COUNTRY_HEADER_ROW, column).value
                if isinstance(code, str) and code.strip():
                    if code in codes:
                        raise ValueError("Duplicate WHO GHE country code")
                    codes[code] = column
            if not set(WHO_GHE_MORTALITY_COUNTRIES) <= codes.keys():
                raise ValueError("WHO GHE mortality workbook is missing a selected country")
            if "TWN" in codes:
                raise ValueError("WHO GHE Taiwan mapping requires a separate audited country source")
            cause_rows = {code: [] for code in GHE_MORTALITY_CAUSES}
            for row_index in range(GHE_DATA_START_ROW, sheet.max_row + 1):
                if sheet.cell(row_index, 1).value != "Persons":
                    continue
                cause_code = sheet.cell(row_index, 2).value
                if cause_code in cause_rows:
                    cause_rows[cause_code].append(row_index)
            if any(len(rows) != 1 for rows in cause_rows.values()):
                raise ValueError("WHO GHE mortality workbook must contain one Persons row per cause")
            for cause_code, row_list in cause_rows.items():
                indicator_id = GHE_MORTALITY_CAUSES[cause_code]
                row_index = row_list[0]
                contract = ADDICTION_INDICATORS[indicator_id]
                for iso3, country in WHO_GHE_MORTALITY_COUNTRIES.items():
                    column = codes[iso3]
                    quality_code = sheet.cell(GHE_COUNTRY_CATEGORY_ROW, column).value
                    if isinstance(quality_code, bool) or quality_code not in (1, 2, 3, 4):
                        raise ValueError("Invalid WHO GHE country/area source code")
                    value = _number(sheet.cell(row_index, column).value)
                    if value is None:
                        raise ValueError("WHO GHE mortality workbook has an unexpected selected-country gap")
                    parsed[indicator_id].append({
                        "geography_id": country, "period": str(year), "value": value,
                        "value_lower": None, "value_upper": None,
                        "status": f"modelled cause-specific crude mortality; WHO country code {quality_code}",
                        "source_flag": f"country-code-{quality_code}",
                        "notes": f"WHO GHE country/area code {quality_code} from the workbook; not a disorder prevalence measure.",
                    })
        expected_count = len(WHO_GHE_MORTALITY_COUNTRIES) * len(GHE_MORTALITY_YEARS)
        if any(len(rows) != expected_count for rows in parsed.values()):
            raise ValueError("Incomplete WHO GHE mortality country/year coverage")
        return parsed
    finally:
        workbook.close()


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
    contract = ADDICTION_INDICATORS[SOURCE_INDICATORS[source_id][0]]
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
    if source_id == "eurostat_addiction_drug_dependence_mortality":
        updates = ", ".join(api_updates) or "not provided"
        return f"Eurostat snapshot; extraction {extracted_at}; dataset update timestamp {updates}"
    if source_id == "who_ghe_cause_mortality":
        return f"WHO GHE 2023 summary workbook; September 2026 release; extraction {extracted_at}"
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
    if spec["addiction_parser"] == "eurostat_drug_mortality":
        try:
            document = json.loads(content)
        except (ValueError, UnicodeDecodeError) as error:
            raise ValueError("Invalid Eurostat addiction JSON") from error
        observations = parse_eurostat_drug_mortality(document)
        updated = document.get("updated")
        if not isinstance(updated, str) or not updated.strip():
            raise ValueError("Eurostat addiction response has no dataset update timestamp")
        if not any(row["value"] is not None for row in observations):
            raise ValueError("Eurostat addiction snapshot has no finite values")
        return [updated]
    if spec["addiction_parser"] == "who_ghe_mortality":
        parse_who_ghe_mortality(content)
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
    for source_id, indicator_ids in SOURCE_INDICATORS.items():
        metadata = sources.get(source_id, {})
        if not metadata.get("path"):
            continue
        path = raw_root / metadata["path"]
        if not path.is_file():
            continue
        content = path.read_bytes()
        spec = INTERNATIONAL_DOWNLOADS[source_id]
        if spec["addiction_parser"] == "who_gho":
            document = json.loads(content)
            parsed_by_indicator = {indicator_ids[0]: parse_who_gho(document, source_id)}
            _mark_gho_source_breaks(document, parsed_by_indicator[indicator_ids[0]], source_id)
            updates = sorted({row["Date"] for row in document["value"] if row["Date"] is not None})
        elif spec["addiction_parser"] == "taiwan_hpa_smoking":
            parsed_by_indicator = {indicator_ids[0]: parse_taiwan_hpa_smoking(content)}
            updates = []
        elif spec["addiction_parser"] == "eurostat_drug_mortality":
            document = json.loads(content)
            parsed_by_indicator = {indicator_ids[0]: parse_eurostat_drug_mortality(document)}
            updates = [document["updated"]]
        elif spec["addiction_parser"] == "who_ghe_mortality":
            parsed_by_indicator = parse_who_ghe_mortality(content)
            updates = []
        else:
            raise ValueError(f"Unknown addiction parser for {source_id}")
        extracted_at = metadata.get("retrieved_at", "not recorded")
        release = addiction_release_description(source_id, extracted_at, updates)
        lineage = json.dumps({"bronze_source_id": source_id, **metadata}, ensure_ascii=False, sort_keys=True)
        for indicator_id in indicator_ids:
            contract = ADDICTION_INDICATORS[indicator_id]
            for row in parsed_by_indicator[indicator_id]:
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
