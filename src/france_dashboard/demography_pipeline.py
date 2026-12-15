"""Independent demographic loaders for the audited MVP source profile."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree

import pandas as pd


from .countries import display_country_name
from .international import INTERNATIONAL_INDICATORS
from .sources import DEMOGRAPHY_EUROSTAT_SERIES, DEMOGRAPHY_WDI_COUNTRIES, DEMOGRAPHY_WDI_CODES

TW_COLUMNS = {"births": 1, "birth_rate": 2, "deaths": 5, "death_rate": 6,
              "natural_change": 9, "natural_change_rate": 10}
TABLE = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
OFFICE = "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}"


def parse_wdi(document, country=None, indicator=None):
    """Validate a complete unitary WDI response, retaining null observations."""
    if not isinstance(document, list) or len(document) != 2 or not isinstance(document[0], dict):
        raise ValueError("Unexpected WDI response or application error")
    metadata, observations = document
    if "message" in metadata or int(metadata.get("pages", 1)) > 1:
        raise ValueError("WDI error or incomplete pagination")
    if observations is None:
        if int(metadata.get("total", 0)) != 0:
            raise ValueError("WDI null observations with nonzero total")
        return metadata, []
    if not isinstance(observations, list):
        raise ValueError("Invalid WDI observations")
    seen = set()
    for row in observations:
        if country and row.get("countryiso3code") != country:
            raise ValueError("Unexpected WDI country")
        if indicator and row.get("indicator", {}).get("id") != indicator:
            raise ValueError("Unexpected WDI indicator")
        year = int(row["date"])
        observation_key = (row.get("countryiso3code"), year) if country is None else year
        if observation_key in seen:
            raise ValueError("Duplicate WDI country/year")
        seen.add(observation_key)
        if row["value"] is not None and not math.isfinite(float(row["value"])):
            raise ValueError("Nonfinite WDI value")
    return metadata, sorted(observations, key=lambda row: int(row["date"]))


def _ods_rows(path):
    with ZipFile(path) as archive:
        root = ElementTree.fromstring(archive.read("content.xml"))
    sheet = next((item for item in root.iter(TABLE + "table")
                  if item.get(TABLE + "name") == "年月monthly"), None)
    if sheet is None:
        raise ValueError("Missing TW monthly sheet")
    rows = []
    for row in sheet.findall(TABLE + "table-row"):
        cells = []
        for cell in row:
            if cell.tag not in (TABLE + "table-cell", TABLE + "covered-table-cell"):
                continue
            native = cell.get(OFFICE + "value")
            value = float(native) if native is not None else " ".join(cell.itertext()).strip()
            repeat = int(cell.get(TABLE + "number-columns-repeated", 1))
            cells.extend([value] * min(repeat, max(0, 11 - len(cells))))
        rows.extend([cells] * min(int(row.get(TABLE + "number-rows-repeated", 1)), 10000))
    return rows


def _xlsx_rows(path):
    """Read cells without interpreting the MOI workbook's nonstandard styles."""
    namespace = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    relations = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    with ZipFile(path) as archive:
        workbook = ElementTree.fromstring(archive.read("xl/workbook.xml"))
        sheet = next((item for item in workbook.iter(namespace + "sheet")
                      if item.get("name") == "年月monthly"), None)
        if sheet is None:
            raise ValueError("Missing TW monthly sheet")
        links = ElementTree.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        target = next(item.get("Target") for item in links
                      if item.get("Id") == sheet.get(relations + "id"))
        target = target.lstrip("/") if target.startswith("/") else "xl/" + target
        strings = []
        if "xl/sharedStrings.xml" in archive.namelist():
            strings = ["".join(item.itertext()) for item in
                       ElementTree.fromstring(archive.read("xl/sharedStrings.xml"))]
        sheet_xml = ElementTree.fromstring(archive.read(target))
        rows = []
        for row in sheet_xml.iter(namespace + "row"):
            values = [None] * 11
            for cell in row.findall(namespace + "c"):
                letters = re.match(r"[A-Z]+", cell.get("r", ""))
                if letters is None:
                    raise ValueError("Missing XLSX cell coordinate")
                column = 0
                for letter in letters[0]:
                    column = column * 26 + ord(letter) - ord("A") + 1
                if column > 11:
                    continue
                value = cell.findtext(namespace + "v")
                kind = cell.get("t")
                if kind == "s" and value is not None:
                    value = strings[int(value)]
                elif kind == "inlineStr":
                    inline = cell.find(namespace + "is")
                    value = "".join(inline.itertext()) if inline is not None else None
                elif kind == "e":
                    value = None
                elif value is not None and kind not in ("str", "b"):
                    value = float(value)
                values[column - 1] = value
            rows.append(values)
        return rows


def parse_taiwan(path):
    """Validate bilingual column layout and use native ODS/XLSX numbers."""
    if path.suffix == ".ods":
        rows = _ods_rows(path)
    else:
        rows = _xlsx_rows(path)
    first_annual = next((index for index, row in enumerate(rows)
                         if row and re.search(r"年\s+(20\d{2})\s*$", str(row[0]))), None)
    if first_annual is None:
        raise ValueError("Missing annual TW rows")
    headers = rows[:first_annual]
    text = " ".join(str(value) for row in headers for value in row).casefold()
    for chinese, english in (("出生", "birth"), ("死亡", "death"), ("自然", "natural")):
        if chinese not in text or english not in text:
            raise ValueError("Unexpected TW bilingual headers")
    for column, tokens in ((1, ("出生", "birth")), (5, ("死亡", "death")),
                           (9, ("自然", "natural"))):
        heading = " ".join(str(row[column]) for row in headers if len(row) > column).casefold()
        if not any(token in heading for token in tokens):
            raise ValueError("Shifted TW event columns")
    for column in (2, 6, 10):
        heading = " ".join(str(row[column]) for row in headers if len(row) > column).casefold()
        if not any(token in heading for token in ("率", "rate", "‰", "1,000", "1000")):
            raise ValueError("Unexpected TW rate columns")
    result = []
    seen = set()
    for row in rows[first_annual:]:
        match = re.search(r"年\s+(20\d{2})\s*$", str(row[0])) if row else None
        if not match:
            continue
        year = int(match[1])
        # Audited 2026 row is January–August; require a new period audit before admitting it.
        if not 2000 <= year <= 2025:
            continue
        if year in seen:
            raise ValueError("Duplicate TW annual year")
        seen.add(year)
        values = {}
        for name, column in TW_COLUMNS.items():
            value = row[column] if len(row) > column else None
            if value in (None, "", "-", "…", ":"):
                values[name] = None
            else:
                number = float(str(value).replace(",", ""))
                if not math.isfinite(number) or (not name.endswith("rate") and not number.is_integer()):
                    raise ValueError("Invalid TW numeric value")
                values[name] = number
        if all(values[name] is not None for name in ("births", "deaths", "natural_change")):
            if values["births"] - values["deaths"] != values["natural_change"]:
                raise ValueError("TW natural change does not match births minus deaths")
        result.append((str(year), values))
    return result


def _record(name, country, year, value, source, metadata, status, notes, break_id=""):
    indicator_id = "international_" + name
    indicator = INTERNATIONAL_INDICATORS[indicator_id]
    return {"indicator_id": indicator_id, "period": str(year), "geography_id": country,
            "geography_name": display_country_name(country), "source_entity": display_country_name(country),
            "value": value, "unit": indicator["unit"],
            "denominator": ("estimated mid-year population" if source == "world_bank_wdi"
                            else "national published denominator; exact definition unconfirmed")
            if name.endswith("rate") else "not applicable",
            "denominator_year": str(year) if name.endswith("rate") else "",
            "population_group": indicator["definition"], "source_id": source,
            "source_release": metadata.get("source_release", "not recorded"),
            "retrieved_at": metadata.get("retrieved_at", "not recorded"), "status": status,
            "break_id": break_id, "notes": indicator["coverage_note"] + " " + notes,
            "comparison_group": "international", "comparability": "limited", "reference_type": "annual"}


def _lineage(source_id, metadata):
    return json.dumps({"bronze_source_id": source_id, **metadata}, ensure_ascii=False, sort_keys=True)


def load_demography_series(raw_root=Path("data/bronze")):
    """Load only explicitly selected sources, independently of WEO availability."""
    manifest_path = raw_root / "manifest.json"
    sources = json.loads(manifest_path.read_text(encoding="utf-8")).get("sources", {}) if manifest_path.exists() else {}
    records = []
    components = {}
    for country, iso in DEMOGRAPHY_WDI_COUNTRIES.items():
        for name, code in DEMOGRAPHY_WDI_CODES.items():
            source_id = f"wdi_{country.lower()}_{name}"
            metadata = sources.get(source_id, {})
            path = raw_root / metadata.get("path", "")
            if not path.is_file():
                continue
            vintage, observations = parse_wdi(json.loads(path.read_text(encoding="utf-8")), iso, code)
            metadata = {**metadata, "source_release": vintage.get("lastupdated", "not recorded"), "wdi_metadata": vintage}
            for row in observations:
                year = str(row["date"])
                if int(year) < 2000 or row["value"] is None:
                    continue
                notes = _lineage(source_id, metadata) + f" obs_status={row.get('obs_status', '')}; decimal={row.get('decimal', '')}. Mid-year population; primary observation/estimate origin unknown."
                record = _record(name, country, year, float(row["value"]), "world_bank_wdi", metadata,
                                 "published WDI; observation/estimate origin unspecified", notes,
                                 f"wdi_{country}_{year}" if "b" in row.get("obs_status", "") else "")
                records.append(record)
                components[country, year, name] = (record, vintage)
    for (country, year, name), (birth, vintage) in components.items():
        death_pair = components.get((country, year, "death_rate"))
        if name != "birth_rate" or death_pair is None:
            continue
        death, death_vintage = death_pair
        if not vintage.get("lastupdated") or str(vintage.get("sourceid")) != "2":
            continue
        if any(vintage.get(key) != death_vintage.get(key) for key in ("lastupdated", "sourceid")):
            continue
        records.append(_record("natural_change_rate", country, year, birth["value"] - death["value"],
                               "world_bank_wdi", birth, "derived from published WDI rates",
                               "Compatible same-country/year/field/vintage difference. Components: " + birth["notes"] + " " + death["notes"],
                               birth["break_id"] or death["break_id"]))
    for source_id, spec in DEMOGRAPHY_EUROSTAT_SERIES.items():
        metadata = sources.get(source_id, {})
        path = raw_root / metadata.get("path", "")
        if not path.is_file():
            continue
        document = json.loads(path.read_text(encoding="utf-8"))
        for dimension, expected in spec["filters"].items():
            indexes = document.get("dimension", {}).get(dimension, {}).get("category", {}).get("index", {})
            if list(indexes) != [expected]:
                raise ValueError("Unexpected Eurostat demographic dimension")
        metadata = {**metadata, "source_release": document.get("updated", metadata.get("source_release", "not recorded"))}
        for year, value, flags in parse_jsonstat_series(document):
            if int(year) < 2000 or "f" in flags:
                continue
            country = spec["country"]
            rupture = "b" in flags or (country == "FR" and year == "2014")
            notes = _lineage(source_id, metadata) + f" Original flags={flags}; usual/registered residence varies nationally; FR Mayotte included from 2014."
            records.append(_record(spec["indicator_id"].removeprefix("international_"), country, year,
                                   value, "eurostat_demography", metadata,
                                   "published" + (f"; flags={flags}" if flags else ""), notes,
                                   f"eurostat_{country}_{year}" if rupture else ""))
    for kind in ("archive", "current"):
        source_id = "taiwan_moi_vital_" + kind
        metadata = sources.get(source_id, {})
        path = raw_root / metadata.get("path", "")
        if not path.is_file():
            continue
        for year, values in parse_taiwan(path):
            for name, value in values.items():
                if value is not None:
                    records.append(_record(name, "TW", year, value, "taiwan_moi", metadata, "published registrations",
                                           _lineage(source_id, metadata) + " Registered population/events; registration delays possible; precise rate denominator unconfirmed. Published rate, not recalculated."))
    if not records:
        return []
    eurostat_balances = {}
    for record in records:
        if record["source_id"] == "eurostat_demography":
            key = (record["geography_id"], record["period"], record["source_release"])
            eurostat_balances.setdefault(key, {})[record["indicator_id"]] = record["value"]
    for values in eurostat_balances.values():
        names = ["international_births", "international_deaths", "international_natural_change"]
        if all(name in values for name in names):
            if values[names[0]] - values[names[1]] != values[names[2]]:
                raise ValueError("Eurostat same-vintage natural change does not match births minus deaths")
    frame = pd.DataFrame(records)
    if frame.duplicated(["indicator_id", "geography_id", "period"]).any():
        raise ValueError("Duplicate demographic observations; source overlap must be resolved explicitly")
    return [frame]


def parse_jsonstat_series(
    document: dict, include_missing: bool = False,
) -> list[tuple[str, float | None, str]]:
    """Extract one Eurostat annual series from a filtered JSON-stat response.

    Periods without a value are dropped unless ``include_missing`` is set, in
    which case they are returned as ``None`` so that their flags are not lost.
    """
    dimension_ids = document.get("id", [])
    sizes = document.get("size", [])
    dimensions = document.get("dimension", {})
    if "time" not in dimension_ids:
        raise ValueError("Eurostat response does not have a time dimension.")

    category_indexes: dict[str, dict[str, int]] = {}
    for dimension_id in dimension_ids:
        indexes = dimensions.get(dimension_id, {}).get("category", {}).get("index", {})
        if isinstance(indexes, list):
            indexes = {code: position for position, code in enumerate(indexes)}
        category_indexes[dimension_id] = indexes
        if dimension_id != "time" and len(indexes) != 1:
            raise ValueError(
                f"Eurostat query must filter {dimension_id} to one value; got {len(indexes)}."
            )

    time_index = category_indexes["time"]
    sorted_times = sorted(time_index.items(), key=lambda item: item[1])
    values = document.get("value", [])
    statuses = document.get("status", {})
    results: list[tuple[str, float, str]] = []

    for time_code, time_position in sorted_times:
        coordinates = [
            time_position if dimension_id == "time" else next(iter(category_indexes[dimension_id].values()))
            for dimension_id in dimension_ids
        ]
        flat_position = 0
        for index, coordinate in enumerate(coordinates):
            stride = 1
            for dimension_size in sizes[index + 1 :]:
                stride *= dimension_size
            flat_position += coordinate * stride

        if isinstance(values, dict):
            value = values.get(str(flat_position))
        elif flat_position < len(values):
            value = values[flat_position]
        else:
            value = None
        if value is None and not include_missing:
            continue
        try:
            numeric_value = None if value is None else float(value)
        except (TypeError, ValueError):
            continue

        if isinstance(statuses, dict):
            status = str(statuses.get(str(flat_position), ""))
        elif flat_position < len(statuses):
            status = str(statuses[flat_position] or "")
        else:
            status = ""
        results.append((time_code, numeric_value, status))
    return results
