"""Load international comparison data from archived source releases."""

from __future__ import annotations

from pathlib import Path
import json

import pandas as pd

from .countries import country_code_from_source_label, display_country_name
from .demography_pipeline import parse_wdi
from .international import INTERNATIONAL_INDICATORS
from .sources import WDI_SECTOR_INDICATORS


WEO_INDICATORS = {
    "PPPPC": "international_gdp_per_capita_ppp",
    "NGDP_RPCH": "international_gdp_growth",
    "PCPIPCH": "international_inflation",
    "GGXWDG_NGDP": "international_public_debt_gdp",
}

WDI_COUNTRY_CODES = {
    "FRA": "FR", "DEU": "DE", "ITA": "IT", "ESP": "ES", "GBR": "GB",
    "BEL": "BE", "NLD": "NL", "SWE": "SE", "DNK": "DK", "CHE": "CH",
    "POL": "PL", "JPN": "JP", "KOR": "KR", "CHN": "CN",
}

TAIWAN_SECTOR_COLUMNS = {
    "agriculture": (2, "international_agriculture_value_added_gdp"),
    "industry": (3, "international_industry_value_added_gdp"),
    "services": (7, "international_services_value_added_gdp"),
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


def _load_wdi_sector_series(raw_root: Path, sources: dict) -> list[dict]:
    records: list[dict] = []
    for source_id, (wdi_code, indicator_id) in WDI_SECTOR_INDICATORS.items():
        metadata = sources.get(source_id, {})
        path = raw_root / metadata.get("path", "")
        if not path.is_file():
            continue
        vintage, observations = parse_wdi(json.loads(path.read_text(encoding="utf-8")), indicator=wdi_code)
        indicator = INTERNATIONAL_INDICATORS[indicator_id]
        for row in observations:
            country_code = WDI_COUNTRY_CODES.get(row.get("countryiso3code"))
            if country_code is None or row.get("value") is None:
                continue
            year = str(row["date"])
            records.append(
                {
                    "indicator_id": indicator_id,
                    "period": year,
                    "geography_id": country_code,
                    "geography_name": display_country_name(country_code),
                    "value": float(row["value"]),
                    "unit": indicator["unit"],
                    "denominator": indicator["denominator"],
                    "denominator_year": year,
                    "population_group": indicator["definition"],
                    "source_id": "world_bank_wdi",
                    "source_release": vintage.get("lastupdated", metadata.get("source_release", "release not recorded")),
                    "retrieved_at": metadata.get("retrieved_at", "not recorded"),
                    "status": "published WDI; observation/estimate origin unspecified",
                    "break_id": "",
                    "notes": (
                        indicator["coverage_note"]
                        + " Les parts sectorielles ne doivent pas être normalisées à 100 % ; les impôts nets sur les produits sont hors valeur ajoutée sectorielle."
                    ),
                    "comparison_group": "international",
                    "source_entity": display_country_name(country_code),
                    "comparability": indicator["comparability"],
                    "reference_type": "annual",
                }
            )
    return records


def _load_taiwan_sector_series(raw_root: Path, sources: dict) -> list[dict]:
    source_id = "taiwan_dgbas_sector_shares"
    metadata = sources.get(source_id, {})
    path = raw_root / metadata.get("path", "")
    if not path.is_file():
        return []
    table = pd.read_excel(path, sheet_name="P16", header=None)
    records: list[dict] = []
    for _, row in table.iterrows():
        try:
            year = int(row.iloc[0])
        except (TypeError, ValueError):
            continue
        if not 1981 <= year <= 2025:
            continue
        for _, (column, indicator_id) in TAIWAN_SECTOR_COLUMNS.items():
            value = pd.to_numeric(row.iloc[column], errors="coerce")
            if pd.isna(value):
                raise ValueError(f"Missing Taiwan sector share for {year}")
            indicator = INTERNATIONAL_INDICATORS[indicator_id]
            records.append(
                {
                    "indicator_id": indicator_id,
                    "period": str(year),
                    "geography_id": "TW",
                    "geography_name": display_country_name("TW"),
                    "value": float(value),
                    "unit": indicator["unit"],
                    "denominator": "DGBAS agriculture + industry + services, excluding statistical discrepancy",
                    "denominator_year": str(year),
                    "population_group": indicator["definition"],
                    "source_id": source_id,
                    "source_release": metadata.get("source_release", "release not recorded"),
                    "retrieved_at": metadata.get("retrieved_at", "not recorded"),
                    "status": "published national series",
                    "break_id": "taiwan_dgbas_sector_1981" if year == 1981 else "",
                    "notes": (
                        "DGBAS current-price sector distribution; statistical discrepancy excluded. "
                        "The Services aggregate includes import duties and VAT; national classification is ROC Rev. 11, "
                        "not a strict ISIC Rev. 4 presentation."
                    ),
                    "comparison_group": "international",
                    "source_entity": "Taiwan (ROC)",
                    "comparability": indicator["comparability"],
                    "reference_type": "annual",
                }
            )
    return records


def load_international_series(raw_root: Path = Path("data/bronze")) -> list[pd.DataFrame]:
    """Load WEO, WDI sector shares and national Taiwan sector shares."""
    manifest = _read_manifest(raw_root)
    path, metadata = _source_path(raw_root, "imf_weo")
    records: list[dict] = []
    if path is not None:
        table = pd.read_excel(path, sheet_name="Countries")
        required_columns = {"COUNTRY.ID", "COUNTRY", "INDICATOR.ID", "LATEST_ACTUAL_ANNUAL_DATA"}
        missing_columns = required_columns.difference(table.columns)
        if missing_columns:
            raise ValueError(f"IMF WEO workbook is missing columns: {', '.join(sorted(missing_columns))}")

        year_columns = [column for column in table.columns if str(column).strip().isdigit()]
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

    records.extend(_load_wdi_sector_series(raw_root, manifest.get("sources", {})))
    records.extend(_load_taiwan_sector_series(raw_root, manifest.get("sources", {})))
    return [pd.DataFrame(records)] if records else []
