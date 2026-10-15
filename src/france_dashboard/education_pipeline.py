"""Load comparable education indicators from UIS and OECD releases."""

from __future__ import annotations

import json
import re
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
from pypdf import PdfReader

from .countries import country_code_from_source_label, display_country_name
from .international import INTERNATIONAL_INDICATORS


UIS_INDICATORS = {
    "CR.1": "uis_primary_completion_rate",
    "CR.2": "uis_lower_secondary_completion_rate",
    "CR.3": "uis_upper_secondary_completion_rate",
}

PISA_INDICATORS = {
    "science": "pisa_science_score",
    "reading": "pisa_reading_score",
    "mathematics": "pisa_mathematics_score",
}

PISA_COUNTRIES = {
    "B-S-J-Z (China)": "CN",
    "Chinese Taipei": "TW",
    "Japan": "JP",
    "Korea": "KR",
    "United Kingdom": "GB",
    "Poland": "PL",
    "Belgium": "BE",
    "Germany": "DE",
    "Netherlands": "NL",
    "Sweden": "SE",
    "France": "FR",
    "Italy": "IT",
    "Spain": "ES",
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


def _country_columns(table: pd.DataFrame) -> list[str]:
    preferred = [
        "COUNTRY_NAME_EN",
        "COUNTRY_NAME",
        "COUNTRY_NAME_SHORT",
        "COUNTRY",
    ]
    return [column for column in preferred if column in table.columns]


def _uis_country_codes(table: pd.DataFrame) -> dict[str, tuple[str, str]]:
    name_columns = _country_columns(table)
    result: dict[str, tuple[str, str]] = {}
    for _, row in table.iterrows():
        source_entity = ""
        for column in name_columns:
            value = str(row.get(column, "")).strip()
            if value and value.casefold() != "nan":
                source_entity = value
                break
        labels = [str(row.get("COUNTRY_ID", "")).strip(), source_entity]
        country_code = next(
            (country_code_from_source_label(label) for label in labels if label),
            None,
        )
        country_id = str(row.get("COUNTRY_ID", "")).strip()
        if country_code and country_id:
            result[country_id] = (country_code, source_entity or country_id)
    return result


def load_taiwan_moe_completion(raw_root: Path = Path("data/bronze")) -> list[pd.DataFrame]:
    """Load Taiwan's national upper-secondary completion series from the MOE PDF."""
    path, metadata = _source_path(raw_root, "taiwan_moe_completion")
    if path is None:
        return []
    text = "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
    if "中等以下教育完成率" not in text or "高級中等教育" not in text:
        raise ValueError("Unexpected Taiwan MOE completion report")
    records = []
    pattern = re.compile(r"(?m)^\s*(202[1-4])年\s+((?:\d+\.\d+\s+){8}\d+\.\d+)")
    indicator = INTERNATIONAL_INDICATORS["uis_upper_secondary_completion_rate"]
    for match in pattern.finditer(text):
        values = [float(value) for value in match.group(2).split()]
        if len(values) != 9:
            raise ValueError("Unexpected Taiwan MOE completion row")
        year = match.group(1)
        records.append(
            {
                "indicator_id": "uis_upper_secondary_completion_rate",
                "period": year,
                "geography_id": "TW",
                "geography_name": display_country_name("TW"),
                "value": values[6],
                "unit": indicator["unit"],
                "denominator": "population aged 20–22",
                "denominator_year": year,
                "population_group": "Population aged 20–22 having completed or attended upper-secondary education",
                "source_id": "taiwan_moe",
                "source_release": metadata.get("source_release", "release not recorded"),
                "retrieved_at": metadata.get("retrieved_at", "not recorded"),
                "status": "published national series",
                "break_id": "taiwan_moe_2021" if year == "2021" else "",
                "notes": (
                    "Taiwan MOE national indicator: completed or attended upper-secondary education "
                    "among the population aged 20–22. It is a national context series, not a UIS "
                    "cohort estimate; definition and source break limit direct comparison."
                ),
                "comparison_group": "international",
                "source_entity": "Taiwan (ROC)",
                "comparability": "limited",
                "reference_type": "annual",
            }
        )
    if not records:
        raise ValueError("Taiwan MOE report contains no completion rows")
    return [pd.DataFrame(records)]


def load_uis_series(raw_root: Path = Path("data/bronze")) -> list[pd.DataFrame]:
    """Load UIS completion-rate observations from the SDG bulk archive."""
    path, metadata = _source_path(raw_root, "unesco_uis_sdg")
    if path is None:
        return []

    with ZipFile(path) as archive:
        country_name = next(
            name for name in archive.namelist() if name.casefold().endswith("sdg_country.csv")
        )
        data_name = next(
            name
            for name in archive.namelist()
            if name.casefold().endswith("sdg_data_national.csv")
        )
        with archive.open(country_name) as country_file:
            countries = pd.read_csv(country_file, dtype=str)
        with archive.open(data_name) as data_file:
            table = pd.read_csv(data_file, dtype=str, low_memory=False)

    required_columns = {"INDICATOR_ID", "COUNTRY_ID", "YEAR", "VALUE"}
    missing_columns = required_columns.difference(table.columns)
    if missing_columns:
        raise ValueError(f"UIS SDG data is missing columns: {', '.join(sorted(missing_columns))}")

    country_codes = _uis_country_codes(countries)
    records: list[dict] = []
    for _, row in table[table["INDICATOR_ID"].isin(UIS_INDICATORS)].iterrows():
        country = country_codes.get(str(row["COUNTRY_ID"]).strip())
        indicator_id = UIS_INDICATORS.get(str(row["INDICATOR_ID"]).strip())
        if country is None or indicator_id is None:
            continue
        value = pd.to_numeric(row["VALUE"], errors="coerce")
        year = str(row["YEAR"]).strip()
        if pd.isna(value) or not year:
            continue

        indicator = INTERNATIONAL_INDICATORS[indicator_id]
        qualifier = str(row.get("QUALIFIER", "")).strip()
        status = "published"
        if qualifier and qualifier.casefold() != "nan":
            status = f"published; qualifier={qualifier}"
        country_code, source_entity = country
        records.append(
            {
                "indicator_id": indicator_id,
                "period": year,
                "geography_id": country_code,
                "geography_name": display_country_name(country_code),
                "value": float(value),
                "unit": indicator["unit"],
                "denominator": indicator["denominator"],
                "denominator_year": year,
                "population_group": indicator["definition"],
                "source_id": "unesco_uis",
                "source_release": metadata.get("source_release", "release not recorded"),
                "retrieved_at": metadata.get("retrieved_at", "not recorded"),
                "status": status,
                "break_id": "",
                "notes": indicator["coverage_note"],
                "comparison_group": "international",
                "source_entity": source_entity,
                "comparability": indicator["comparability"],
                "reference_type": "annual",
            }
        )

    return [pd.DataFrame(records)] if records else []


def _pisa_row_values(text: str, source_label: str) -> tuple[list[float], float | None] | None:
    """Extract the first three mean scores from a PISA table row."""
    for line in text.splitlines():
        stripped = " ".join(line.split())
        if not stripped.startswith(source_label):
            continue
        remainder = stripped[len(source_label) :]
        tokens = re.findall(r"\bm\b|-?\d+(?:\.\d+)?", remainder)
        values: list[float] = []
        for token in tokens[:3]:
            if token == "m":
                return None
            values.append(float(token))
        if len(values) != 3:
            return None
        baseline_share = None
        if len(tokens) >= 9 and tokens[8] != "m":
            baseline_share = 100.0 - float(tokens[8])
        return values, baseline_share
    return None


def load_pisa_series(raw_root: Path = Path("data/bronze")) -> list[pd.DataFrame]:
    """Load the published PISA 2025 country/economy mean scores."""
    path, metadata = _source_path(raw_root, "oecd_pisa_2025")
    if path is None:
        return []

    pages = PdfReader(str(path)).pages
    table_text = ""
    for page in pages:
        text = page.extract_text() or ""
        if "Table I.1. Snapshot of performance" in text and "Chinese Taipei" in text:
            table_text = text
            break
    if not table_text:
        raise ValueError("Could not find the PISA 2025 performance table in the OECD PDF.")

    records: list[dict] = []
    for source_label, country_code in PISA_COUNTRIES.items():
        parsed = _pisa_row_values(table_text, source_label)
        if parsed is None:
            continue
        values, baseline_share = parsed
        for value, subject in zip(values, ("science", "reading", "mathematics")):
            indicator_id = PISA_INDICATORS[subject]
            indicator = INTERNATIONAL_INDICATORS[indicator_id]
            records.append(
                {
                    "indicator_id": indicator_id,
                    "period": "2025",
                    "geography_id": country_code,
                    "geography_name": display_country_name(country_code, source_label),
                    "value": value,
                    "unit": indicator["unit"],
                    "denominator": indicator["denominator"],
                    "denominator_year": "2025",
                    "population_group": indicator["definition"],
                    "source_id": "oecd_pisa",
                    "source_release": metadata.get("source_release", "2026-09"),
                    "retrieved_at": metadata.get("retrieved_at", "not recorded"),
                    "status": "published assessment result",
                    "break_id": "",
                    "notes": indicator["coverage_note"],
                    "comparison_group": "international",
                    "source_entity": source_label,
                    "comparability": indicator["comparability"],
                    "reference_type": "assessment_cycle",
                }
            )

        if baseline_share is not None:
            indicator_id = "pisa_baseline_proficiency_share"
            indicator = INTERNATIONAL_INDICATORS[indicator_id]
            records.append(
                {
                    "indicator_id": indicator_id,
                    "period": "2025",
                    "geography_id": country_code,
                    "geography_name": display_country_name(country_code, source_label),
                    "value": baseline_share,
                    "unit": indicator["unit"],
                    "denominator": indicator["denominator"],
                    "denominator_year": "2025",
                    "population_group": indicator["definition"],
                    "source_id": "oecd_pisa",
                    "source_release": metadata.get("source_release", "2026-09"),
                    "retrieved_at": metadata.get("retrieved_at", "not recorded"),
                    "status": "published assessment result",
                    "break_id": "",
                    "notes": indicator["coverage_note"],
                    "comparison_group": "international",
                    "source_entity": source_label,
                    "comparability": indicator["comparability"],
                    "reference_type": "assessment_cycle",
                }
            )
    return [pd.DataFrame(records)] if records else []
