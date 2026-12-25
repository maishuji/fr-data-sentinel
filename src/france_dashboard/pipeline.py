"""Turn source releases into a documented, chart-ready indicator table."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from .addiction_pipeline import load_addiction_series
from .catalog import INDICATORS, REGIONS
from .education_pipeline import load_pisa_series, load_taiwan_moe_completion, load_uis_series
from .education_nationality_pipeline import load_education_nationality_series
from .filosofi_pipeline import load_filosofi_series
from .housing_prepare import build_housing_silver, load_housing_series, validate_housing_observations
from .demography_pipeline import load_demography_series, parse_jsonstat_series
from .drees_pipeline import load_drees_series
from .international_pipeline import load_international_series
from .labour_pipeline import load_ilostat_series
from .quality import (
    validate_context_observations, validate_international_observations, validate_observations,
)
from .rsa_pipeline import load_rsa_series, parse_insee_annual_population, parse_insee_population
from .sources import EUROSTAT_CONTEXT_SERIES, EUROSTAT_SERIES, RAW_DOWNLOADS
from .survey_pipeline import load_survey_series

COMMON_COLUMNS = [
    "indicator_id",
    "period",
    "geography_id",
    "geography_name",
    "comparison_group",
    "source_entity",
    "comparability",
    "reference_type",
    "value",
    "unit",
    "denominator",
    "denominator_year",
    "population_group",
    "nationality",
    "source_id",
    "source_release",
    "retrieved_at",
    "status",
    "break_id",
    "notes",
    "category",
    "count_unit",
    "count",
    "denominator_value",
    "denominator_source_id",
    "denominator_source_release",
    "denominator_retrieved_at",
    "denominator_reference_date",
    "denominator_status",
    "value_lower",
    "value_upper",
    "measure_type",
    "survey_id",
    "question_id",
    "question_wording",
    "fieldwork_start",
    "fieldwork_end",
    "sample_size",
    "collection_mode",
    "survey_institute",
    "commissioner",
    "response_basis",
    "profile_dimension",
    "reference_date",
    "window_start",
    "window_end",
    "age_group",
    "source_series_id",
    "source_maturity",
    "license",
]
DEFAULT_BRONZE_ROOT = Path("data/bronze")
LEGACY_BRONZE_ROOT = Path("data/raw")


def _resolve_bronze_root(raw_root: Path) -> Path:
    """Use the legacy archive only when a local bronze migration is incomplete."""
    if raw_root == DEFAULT_BRONZE_ROOT and not raw_root.exists() and LEGACY_BRONZE_ROOT.exists():
        return LEGACY_BRONZE_ROOT
    return raw_root


def _read_manifest(raw_root: Path) -> dict[str, Any]:
    manifest_path = raw_root / "manifest.json"
    if not manifest_path.exists():
        return {"sources": {}}
    with manifest_path.open(encoding="utf-8") as source_file:
        return json.load(source_file)


def _source_path(
    source_id: str,
    raw_root: Path,
    fallback_root: Path,
    manifest: dict[str, Any],
) -> tuple[Path | None, dict[str, Any]]:
    metadata = manifest.get("sources", {}).get(source_id, {})
    relative_path = metadata.get("path")
    if relative_path:
        path = raw_root / relative_path
        if path.is_file():
            return path, metadata

    spec = RAW_DOWNLOADS.get(source_id, {})
    fallback = spec.get("fallback")
    if fallback and (fallback_root / fallback).is_file():
        return fallback_root / fallback, {
            "source_release": spec.get("release", "release not recorded locally"),
            "retrieved_at": "not recorded",
        }
    return None, metadata


def _clean_label(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).replace("\xa0", " ")
    return " ".join(normalized.split()).casefold()


def _read_table(path: Path) -> list[list[str]]:
    raw_text = path.read_text(encoding="cp1252")
    probe_lines = [line for line in raw_text.splitlines()[:12] if line.strip()]
    delimiter = max(("\t", ";", ","), key=lambda item: sum(line.count(item) for line in probe_lines))
    return list(csv.reader(raw_text.splitlines(keepends=True), delimiter=delimiter))


def _parse_count(value: str) -> float | None:
    token = unicodedata.normalize("NFKC", value).strip().replace("\xa0", " ")
    if not token or token in {"-", "n.c.", "nc", "..."}:
        return None
    token = token.replace(" ", "")
    if "," in token and "." not in token:
        token = token.replace(",", ".")
    try:
        return float(token)
    except ValueError:
        return None


def _find_year_header(rows: list[list[str]]) -> tuple[int, list[tuple[int, int, str]]]:
    year_pattern = re.compile(r"^((?:19|20)\d{2})")
    for row_index, row in enumerate(rows[:18]):
        years: list[tuple[int, int, str]] = []
        for column_index, cell in enumerate(row):
            match = year_pattern.match(cell.strip())
            if match:
                years.append((column_index, int(match.group(1)), cell.strip()))
        if len(years) >= 5:
            return row_index, years
    raise ValueError("No annual year header with at least five years was found.")


def _parse_annual_total(
    path: Path,
    row_labels: set[str],
    source_id: str,
    metadata: dict[str, Any],
    indicator_id: str,
    notes: str,
) -> pd.DataFrame:
    rows = _read_table(path)
    _, year_columns = _find_year_header(rows)
    selected_row: list[str] | None = None
    selected_values: list[tuple[int, int, str, float | None]] = []

    for row in rows:
        if not any(_clean_label(cell) in row_labels for cell in row):
            continue
        values = [
            (column, year, header, _parse_count(row[column]) if column < len(row) else None)
            for column, year, header in year_columns
        ]
        if sum(value is not None for _, _, _, value in values) >= 5:
            selected_row = row
            selected_values = values
            break

    if selected_row is None:
        raise ValueError(f"Could not find an annual total row in {path.name}.")

    indicator = INDICATORS[indicator_id]
    observations = []
    for _, year, year_label, value in selected_values:
        if value is None:
            continue
        observations.append(
            {
                "indicator_id": indicator_id,
                "period": str(year),
                "geography_id": "FR",
                "geography_name": "France",
                "value": value,
                "unit": indicator["unit"],
                "denominator": "",
                "denominator_year": "",
                "population_group": indicator["description"],
                "source_id": source_id,
                "source_release": metadata.get("source_release", "release not recorded"),
                "retrieved_at": metadata.get("retrieved_at", "not recorded"),
                "status": "provisoire" if "provisoire" in year_label.casefold() else "final or not marked provisional",
                "break_id": "",
                "notes": notes,
            }
        )
    if not observations:
        raise ValueError(f"No numeric annual values were found in {path.name}.")
    return pd.DataFrame(observations)


def load_residence_title_series(
    raw_root: Path = Path("data/bronze"), fallback_root: Path = Path("data")
) -> list[pd.DataFrame]:
    """Read residence-title totals while keeping publication vintages separate."""
    manifest = _read_manifest(raw_root)
    series: list[pd.DataFrame] = []

    source_id = "interior_first_titles_2023"
    path, metadata = _source_path(source_id, raw_root, fallback_root, manifest)
    if path:
        series.append(
            _parse_annual_total(
                path,
                {"total (hors britanniques)"},
                source_id,
                metadata,
                "first_residence_titles",
                "Série de la publication de juin 2024; dernière année provisoire si indiqué par la source.",
            )
        )

    source_id = "interior_valid_titles_2023"
    path, metadata = _source_path(source_id, raw_root, fallback_root, manifest)
    if path:
        series.append(
            _parse_annual_total(
                path,
                {"total (hors britanniques)"},
                source_id,
                metadata,
                "valid_residence_titles",
                "Stock au 31 décembre; série de la publication de juin 2024, hors Britanniques.",
            )
        )

    source_id = "interior_titles_2025"
    path, metadata = _source_path(source_id, raw_root, fallback_root, manifest)
    if path:
        series.extend(_load_2025_residence_title_totals(path, source_id, metadata))
    return series


def _load_2025_residence_title_totals(
    path: Path, source_id: str, metadata: dict[str, Any]
) -> list[pd.DataFrame]:
    """Read only 2025 totals from the June 2026 workbook.

    The workbook's scope differs from the older ``hors Britanniques`` files.
    Publishing only the new 2025 observation and marking the break prevents a
    false continuous series while retaining the newer official release.
    """
    workbook = pd.ExcelFile(path)
    observations: list[pd.DataFrame] = []
    specifications = [
        (
            "Primo-délivrances par motif",
            "first_residence_titles",
            "first-title total",
            lambda row: (_clean_label(str(row[0])) == "total") if row and pd.notna(row[0]) else False,
        ),
        (
            "Stocks",
            "valid_residence_titles",
            "valid-title stock total",
            lambda row: (_clean_label(str(row[1])) == "total") if len(row) > 1 and pd.notna(row[1]) else False,
        ),
    ]
    for sheet_name, indicator_id, label, row_match in specifications:
        table = pd.read_excel(workbook, sheet_name=sheet_name, header=None, dtype=object)
        year_column = None
        for _, row in table.iterrows():
            for column, value in row.items():
                if _clean_label(str(value)) in {"2025", "2025 (provisoire)"}:
                    year_column = column
                    break
            if year_column is not None:
                break
        if year_column is None:
            raise ValueError(f"Could not find the 2025 column in {sheet_name}.")

        candidates = []
        for _, row in table.iterrows():
            values = row.tolist()
            if not row_match(values):
                continue
            value = _parse_count(str(values[year_column])) if year_column < len(values) else None
            if value is not None:
                candidates.append(value)
        if not candidates:
            raise ValueError(f"Could not find the {label} in {sheet_name}.")

        indicator = INDICATORS[indicator_id]
        observations.append(
            pd.DataFrame(
                [
                    {
                        "indicator_id": indicator_id,
                        "period": "2025",
                        "geography_id": "FR",
                        "geography_name": "France",
                        "value": max(candidates),
                        "unit": indicator["unit"],
                        "denominator": "",
                        "denominator_year": "",
                        "population_group": indicator["description"],
                        "source_id": source_id,
                        "source_release": metadata.get("source_release", "2026-06"),
                        "retrieved_at": metadata.get("retrieved_at", "not recorded"),
                        "status": "provisoire",
                        "break_id": "interior_titles_2025_coverage",
                        "notes": (
                            "Publication de juin 2026; données 2025 provisoires. "
                            "Rupture de couverture: la publication inclut les ressortissants britanniques."
                        ),
                    }
                ]
            )
        )
    return observations


def load_insee_population_series(
    raw_root: Path = Path("data/bronze"), fallback_root: Path = Path("data")
) -> list[pd.DataFrame]:
    """Read the Insee annual immigrant and foreign-national population table."""
    source_id = "insee_immigrant_population_2026"
    manifest = _read_manifest(raw_root)
    path, metadata = _source_path(source_id, raw_root, fallback_root, manifest)
    if path is None:
        return []

    table = pd.read_excel(path, sheet_name="Figure 5", header=None, dtype=object)
    year_pattern = re.compile(r"^((?:19|20)\d{2})(?:\s*\(p\))?$", re.IGNORECASE)
    columns = {
        "immigrant_population_count": (3, 0.001),
        "immigrant_population_share": (4, 1.0),
        "foreign_population_count": (1, 0.001),
        "foreign_population_share": (2, 1.0),
    }
    records: dict[str, list[dict[str, Any]]] = {indicator_id: [] for indicator_id in columns}
    for row in table.itertuples(index=False, name=None):
        if not row:
            continue
        year_label = str(row[0]).strip()
        match = year_pattern.match(year_label)
        if not match:
            continue
        year = int(match.group(1))
        provisional = "(p)" in year_label.casefold()
        for indicator_id, (column_index, conversion) in columns.items():
            if column_index >= len(row):
                continue
            value = _parse_count(str(row[column_index]))
            if value is None:
                continue
            indicator = INDICATORS[indicator_id]
            records[indicator_id].append(
                {
                    "indicator_id": indicator_id,
                    "period": str(year),
                    "geography_id": "FR",
                    "geography_name": "France",
                    "value": value * conversion,
                    "unit": indicator["unit"],
                    "denominator": "population totale" if "share" in indicator_id else "",
                    "denominator_year": str(year) if "share" in indicator_id else "",
                    "population_group": indicator["description"],
                    "source_id": source_id,
                    "source_release": metadata.get("source_release", "release not recorded"),
                    "retrieved_at": metadata.get("retrieved_at", "not recorded"),
                    "status": "provisoire" if provisional else "final or not marked provisional",
                    "break_id": "insee_population_census_2024" if year >= 2024 else "",
                    "notes": (
                        "Série Insee; le champ géographique historique évolue dans le temps. "
                        "Rupture de série signalée en 2024; ne pas relier les niveaux avant et après cette date."
                    ),
                }
            )

    return [pd.DataFrame(series) for series in records.values() if series]


def _number_series(frame: pd.DataFrame, column: str) -> pd.Series:
    return pd.to_numeric(frame[column].astype(str).str.replace(",", ".", regex=False), errors="coerce")


def _crime_denominator_by_indicator(frame: pd.DataFrame) -> dict[str, str]:
    result: dict[str, str] = {}
    for indicator, group in frame.groupby("indicateur", dropna=False):
        rate = group["_rate"]
        counts = group["_count"]
        errors: dict[str, float] = {}
        for denominator_name, denominator_column in (
            ("population", "_population"),
            ("logements", "_dwellings"),
        ):
            denominator = group[denominator_column]
            expected = counts / denominator * 1000
            differences = (rate - expected).abs().dropna()
            errors[denominator_name] = float(differences.median()) if not differences.empty else float("inf")
        result[str(indicator)] = min(errors, key=errors.get)
    return result


def load_recorded_safety(
    raw_root: Path = Path("data/bronze"), fallback_root: Path = Path("data")
) -> pd.DataFrame | None:
    """Load SSMSI regional data, retaining source units and published rates."""
    manifest = _read_manifest(raw_root)
    path, metadata = _source_path("ssmsi_regional_2025", raw_root, fallback_root, manifest)
    if path is None:
        return None

    frame = pd.read_csv(path, sep=";", decimal=",", encoding="utf-8-sig", dtype={"Code_region": str})
    required = {
        "Code_region", "annee", "indicateur", "unite_de_compte", "nombre",
        "taux_pour_mille", "insee_pop", "insee_pop_millesime", "insee_log", "insee_log_millesime",
    }
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"SSMSI source is missing expected columns: {', '.join(sorted(missing))}")

    frame["Code_region"] = frame["Code_region"].astype(str).str.zfill(2)
    frame["_count"] = _number_series(frame, "nombre")
    frame["_rate"] = _number_series(frame, "taux_pour_mille")
    frame["_population"] = _number_series(frame, "insee_pop")
    frame["_dwellings"] = _number_series(frame, "insee_log")
    frame["annee"] = pd.to_numeric(frame["annee"], errors="coerce").astype("Int64")
    denominator_types = _crime_denominator_by_indicator(frame)
    source_release = metadata.get("source_release", "2026-07-09; years 2016–2025")
    retrieved_at = metadata.get("retrieved_at", "not recorded")
    observations: list[dict[str, Any]] = []

    def add_observation(group: pd.DataFrame, geography_id: str, geography_name: str, national: bool) -> None:
        if group.empty:
            return
        indicator_name = str(group["indicateur"].iloc[0])
        denominator_kind = denominator_types[indicator_name]
        denominator_column = "_population" if denominator_kind == "population" else "_dwellings"
        denominator_label = "habitants" if denominator_kind == "population" else "logements"
        denominator_source_column = "insee_pop" if denominator_kind == "population" else "insee_log"
        denominator_year_column = "insee_pop_millesime" if denominator_kind == "population" else "insee_log_millesime"
        raw_count = group["_count"].sum(min_count=1)
        denominator_value = group[denominator_column].sum(min_count=1)
        if pd.isna(raw_count):
            return
        if national:
            rate = (raw_count / denominator_value * 1000) if denominator_value and not pd.isna(denominator_value) else None
            years = pd.to_numeric(group[denominator_year_column], errors="coerce").dropna().astype(int)
            if years.empty:
                denominator_year = "not supplied"
            elif years.min() == years.max():
                denominator_year = str(years.iloc[0])
            else:
                denominator_year = f"{years.min()}–{years.max()} (varies by region)"
            rate_note = "Taux France calculé comme somme des comptes divisée par somme des dénominateurs régionaux. "
        else:
            rate = group["_rate"].iloc[0]
            denominator_year = str(group[denominator_year_column].iloc[0])
            denominator_value = group[denominator_column].iloc[0]
            rate_note = "Taux par 1 000 publié par le SSMSI. "
        observations.append(
            {
                "indicator_id": "recorded_safety",
                "period": str(int(group["annee"].iloc[0])),
                "geography_id": geography_id,
                "geography_name": geography_name,
                "value": rate,
                "unit": f"pour 1 000 {denominator_label}",
                "denominator": denominator_label,
                "denominator_year": denominator_year,
                "population_group": "faits enregistrés par la police et la gendarmerie",
                "source_id": "ssmsi_regional_2025",
                "source_release": source_release,
                "retrieved_at": retrieved_at,
                "status": "published",
                "break_id": "",
                "notes": (
                    rate_note
                    + "Millésime du dénominateur variable selon les régions. Les unités de compte changent selon l’indicateur."
                ),
                "category": indicator_name,
                "count_unit": str(group["unite_de_compte"].iloc[0]),
                "count": raw_count,
                "denominator_value": denominator_value,
            }
        )

    for (year, indicator), group in frame.groupby(["annee", "indicateur"], sort=True):
        if pd.isna(year):
            continue
        for _, region_row in group.iterrows():
            add_observation(pd.DataFrame([region_row]), region_row["Code_region"], REGIONS.get(region_row["Code_region"], region_row["Code_region"]), False)
        add_observation(group, "FR", "France (somme des régions)", True)

    return pd.DataFrame(observations)


def _normalize_nationality(value: Any) -> str | None:
    """Normalize the public SSMSI French/foreign nationality groups."""
    token = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode("ascii").casefold()
    if token.startswith("franc"):
        return "Française"
    if token.startswith("etrang"):
        return "Étrangère"
    return None if token == "ensemble" else str(value).strip() or None


def _load_ssmsi_characteristics_file(
    path: Path,
    source_id: str,
    metadata: dict[str, Any],
    population_group: str,
) -> pd.DataFrame:
    """Read official SSMSI totals by crime indicator and nationality group."""
    frame = pd.read_excel(path, sheet_name=0)
    required = {"indicateur", "annee", "sexe", "age", "majorite", "nationalite", "nombre", "diffusion"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"SSMSI characteristics source is missing expected columns: {', '.join(sorted(missing))}")
    aggregate = frame[
        frame["sexe"].astype(str).str.strip().eq("Ensemble")
        & frame["age"].astype(str).str.strip().eq("Ensemble")
        & frame["majorite"].astype(str).str.strip().eq("Ensemble")
        & frame["nationalite"].map(_normalize_nationality).notna()
    ].copy()
    if aggregate.empty:
        raise ValueError(f"Could not find aggregate nationality rows in {path.name}.")

    observations: list[dict[str, Any]] = []
    for _, row in aggregate.iterrows():
        year = pd.to_numeric(row["annee"], errors="coerce")
        if pd.isna(year):
            continue
        raw_value = None if pd.isna(row["nombre"]) else _parse_count(str(row["nombre"]))
        diffusion = str(row["diffusion"]).strip()
        status = "published" if diffusion.casefold() == "diffusion" else "secret statistique"
        observations.append(
            {
                "indicator_id": "recorded_safety_nationality",
                "period": str(int(year)),
                "geography_id": "FR",
                "geography_name": "France",
                "value": raw_value,
                "unit": "personnes enregistrées",
                "denominator": "",
                "denominator_year": "",
                "population_group": population_group,
                "nationality": _normalize_nationality(row["nationalite"]),
                "source_id": source_id,
                "source_release": metadata.get("source_release", "release not recorded"),
                "retrieved_at": metadata.get("retrieved_at", "not recorded"),
                "status": status,
                "break_id": "",
                "notes": (
                    "La publication SSMSI distingue la nationalité française et étrangère; "
                    "les cellules sous le seuil de diffusion sont masquées. "
                    "Une personne mise en cause n'est pas nécessairement condamnée."
                ),
                "category": str(row["indicateur"]).strip(),
                "count_unit": "personnes",
                "count": raw_value,
                "denominator_value": None,
            }
        )
    return pd.DataFrame(observations)


def load_safety_nationality_series(
    raw_root: Path = Path("data/bronze"), fallback_root: Path = Path("data")
) -> list[pd.DataFrame]:
    """Load SSMSI national safety characteristics by subject and nationality."""
    manifest = _read_manifest(raw_root)
    sources = (
        ("ssmsi_victims_characteristics_2026", "Victimes enregistrées"),
        ("ssmsi_suspects_characteristics_2026", "Mis en cause"),
    )
    frames: list[pd.DataFrame] = []
    for source_id, population_group in sources:
        path, metadata = _source_path(source_id, raw_root, fallback_root, manifest)
        if path is not None:
            parsed = _load_ssmsi_characteristics_file(path, source_id, metadata, population_group)
            if not parsed.empty:
                frames.append(parsed)
    return frames


HOMICIDE_POPULATION_SOURCE_ID = "insee_population_annual"
HOMICIDE_FALLBACK_POPULATION_SOURCE_ID = "insee_population_monthly_rsa"


def _homicide_population(raw_root: Path) -> tuple[str, dict, dict[str, dict]]:
    """Return the archived population at 1 January by year, preferring the active series.

    Insee series 001641586 (annual, active) is used when archived. Older Bronze
    archives only hold the stopped monthly series 001641607; its January values
    are used then.
    """
    sources = _read_manifest(raw_root).get("sources", {})
    for source_id, parse in (
        (HOMICIDE_POPULATION_SOURCE_ID, parse_insee_annual_population),
        (HOMICIDE_FALLBACK_POPULATION_SOURCE_ID, parse_insee_population),
    ):
        metadata = sources.get(source_id, {})
        path = raw_root / metadata["path"] if metadata.get("path") else None
        if path is not None and path.is_file():
            rows = parse(path.read_bytes())
            return source_id, metadata, {row["period"][:4]: row for row in rows}
    return "", {}, {}


def load_homicide_rate(
    safety: pd.DataFrame | None, raw_root: Path = Path("data/bronze")
) -> list[pd.DataFrame]:
    """Rate SSMSI homicide victims against one national Insee population series.

    The regional file cannot supply the denominator: it repeats the 2023 census
    population for 2024 and 2025 and the 2017 one for Mayotte. A year is
    published only when all regions have a count and the Insee population at
    1 January of the same year is archived; other years are left out.
    """
    if safety is None or safety.empty:
        return []
    population_source_id, metadata, population = _homicide_population(raw_root)
    if not population:
        return []
    homicides = safety[safety["category"].eq("Homicides") & safety["count_unit"].eq("Victime")]
    regional = homicides[homicides["geography_id"].isin(REGIONS) & homicides["count"].notna()]
    indicator = INDICATORS["homicide_victims_rate"]
    records = []
    for _, national in homicides[homicides["geography_id"].eq("FR")].iterrows():
        year = national["period"]
        denominator = population.get(str(year))
        covered = set(regional.loc[regional["period"].eq(year), "geography_id"])
        if denominator is None or covered != set(REGIONS):
            continue
        provisional = denominator["status"].upper() == "P"
        records.append({
            "indicator_id": "homicide_victims_rate",
            "period": year,
            "geography_id": "FR",
            "geography_name": "France",
            "value": national["count"] / denominator["value"] * 100_000,
            "unit": indicator["unit"],
            "denominator": indicator["denominator"],
            "denominator_year": year,
            "population_group": indicator["description"],
            "source_id": national["source_id"],
            "source_release": national["source_release"],
            "retrieved_at": national["retrieved_at"],
            # The rate is as provisional as the population it is divided by.
            "status": "provisoire" if provisional else "published",
            "break_id": "",
            "notes": indicator["note"],
            "count_unit": "victimes",
            "count": national["count"],
            "denominator_value": denominator["value"],
            "denominator_source_id": population_source_id,
            "denominator_source_release": denominator["last_update"],
            "denominator_retrieved_at": metadata.get("retrieved_at", "not recorded"),
            "denominator_reference_date": f"{year}-01-01",
            "denominator_status": "provisoire" if provisional else "final or not marked provisional",
            "measure_type": indicator["measure_type"],
            "license": RAW_DOWNLOADS["ssmsi_regional_2025"]["license"],
        })
    return [pd.DataFrame(records)] if records else []


_EUROSTAT_FLAG_LABELS = {
    "b": "rupture de série",
    "c": "confidentiel",
    "d": "définition différente",
    "e": "estimé",
    "f": "prévision",
    "n": "non significatif",
    "p": "provisoire",
    "r": "révisé",
    "s": "estimation Eurostat",
    "u": "peu fiable",
}


def _eurostat_status(flags: str) -> str:
    """Translate Eurostat flags, keeping the raw code when one is unknown."""
    if not flags:
        return "published"
    if any(flag not in _EUROSTAT_FLAG_LABELS for flag in flags):
        return flags
    return ", ".join(_EUROSTAT_FLAG_LABELS[flag] for flag in flags)


def _eurostat_segments(
    series: list[tuple[str, float | None, str]], source_id: str
) -> list[tuple[str, float, str, str]]:
    """Attach a break ID wherever the source breaks or changes its definition.

    A flag published on a period without a value is carried to the next
    observed period, otherwise the break would vanish with the missing value.
    """
    segments = []
    pending_break = False
    previous_definition = None
    for period, value, flags in series:
        pending_break = pending_break or "b" in flags
        if value is None:
            continue
        definition = "d" in flags
        break_id = ""
        if pending_break:
            break_id = f"{source_id}_{period}_rupture"
        elif previous_definition is not None and definition != previous_definition:
            break_id = f"{source_id}_{period}_définition"
        segments.append((period, value, flags, break_id))
        pending_break = False
        previous_definition = definition
    return segments


def load_eurostat_series(raw_root: Path = Path("data/bronze")) -> list[pd.DataFrame]:
    """Load the most recent locally fetched Eurostat series for the MVP."""
    manifest = _read_manifest(raw_root)
    frames: list[pd.DataFrame] = []
    for source_id, spec in EUROSTAT_SERIES.items():
        metadata = manifest.get("sources", {}).get(source_id, {})
        relative_path = metadata.get("path")
        path = raw_root / relative_path if relative_path else None
        if path is None or not path.is_file():
            continue
        document = json.loads(path.read_text(encoding="utf-8"))
        source_release = document.get("updated", metadata.get("source_release", "release not recorded"))
        indicator_id = spec["indicator_id"]
        indicator = INDICATORS[indicator_id]
        is_context = source_id in EUROSTAT_CONTEXT_SERIES
        if is_context:
            series = _eurostat_segments(parse_jsonstat_series(document, include_missing=True), source_id)
        else:
            series = [(*observation, "") for observation in parse_jsonstat_series(document)]
        records = []
        for time_code, value, source_status, break_id in series:
            record = {
                "indicator_id": indicator_id,
                "period": str(time_code),
                "geography_id": "FR",
                "geography_name": "France",
                "value": value,
                "unit": indicator["unit"],
                "denominator": "",
                "denominator_year": "",
                "population_group": indicator["description"],
                "source_id": source_id,
                "source_release": source_release,
                "retrieved_at": metadata.get("retrieved_at", "not recorded"),
                "status": _eurostat_status(source_status),
                "break_id": break_id,
                "notes": indicator["note"],
            }
            if is_context:
                record.update({
                    "denominator": indicator["denominator"],
                    "measure_type": indicator["measure_type"],
                    "source_series_id": spec["dataset"],
                    "license": metadata.get("license", "Eurostat reuse policy"),
                })
            records.append(record)
        if records:
            frames.append(pd.DataFrame(records))
    return frames


def _remove_snapshot_path(path: Path) -> None:
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    elif path.exists() or path.is_symlink():
        path.unlink()


def _discard_snapshot_path(path: Path) -> None:
    try:
        _remove_snapshot_path(path)
    except OSError:
        pass


def _stage_snapshot(target: Path, files: dict[str, str]) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{target.name}.staging-", dir=target.parent))
    try:
        if target.is_dir():
            shutil.copytree(target, staging, dirs_exist_ok=True)
        elif target.exists():
            raise OSError(f"Publication target is not a directory: {target}")
        for relative_path, content in files.items():
            destination = staging / relative_path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(content, encoding="utf-8")
    except Exception:
        _discard_snapshot_path(staging)
        raise
    return staging


def _publish_snapshots(snapshots: dict[Path, dict[str, str]]) -> None:
    staged: list[tuple[Path, Path]] = []
    published: list[tuple[Path, Path | None]] = []
    try:
        for target, files in snapshots.items():
            staged.append((target, _stage_snapshot(target, files)))
        for target, staging in staged:
            backup = None
            if target.exists():
                backup = Path(tempfile.mkdtemp(
                    prefix=f".{target.name}.backup-", dir=target.parent
                ))
                backup.rmdir()
                target.replace(backup)
            try:
                staging.replace(target)
            except Exception:
                if backup is not None:
                    backup.replace(target)
                raise
            published.append((target, backup))
    except Exception:
        for target, backup in reversed(published):
            _remove_snapshot_path(target)
            if backup is not None:
                backup.replace(target)
        raise
    else:
        for _target, backup in published:
            if backup is not None:
                _discard_snapshot_path(backup)
    finally:
        for _target, staging in staged:
            _discard_snapshot_path(staging)


def prepare_data(
    raw_root: Path = DEFAULT_BRONZE_ROOT,
    fallback_root: Path = Path("data"),
    output_root: Path = Path("data/gold"),
    silver_root: Path = Path("data/silver"),
    legacy_output_root: Path = Path("data/processed"),
    require_camme: bool = False,
    require_drees: bool = False,
    require_rsa: bool = False,
) -> pd.DataFrame:
    """Build and publish the silver and gold tables, skipping optional tracks.

    ``data/processed`` remains a compatibility copy for local users during the
    medallion migration. New consumers must read the gold output.
    """
    raw_root = _resolve_bronze_root(raw_root)
    tables: list[pd.DataFrame] = []
    tables.extend(load_residence_title_series(raw_root, fallback_root))
    tables.extend(load_insee_population_series(raw_root, fallback_root))
    safety = load_recorded_safety(raw_root, fallback_root)
    if safety is not None and not safety.empty:
        tables.append(safety)
    tables.extend(load_homicide_rate(safety, raw_root))
    tables.extend(load_safety_nationality_series(raw_root, fallback_root))
    tables.extend(load_eurostat_series(raw_root))
    tables.extend(load_international_series(raw_root))
    tables.extend(load_demography_series(raw_root))
    tables.extend(load_addiction_series(raw_root))
    tables.extend(load_ilostat_series(raw_root))
    tables.extend(load_uis_series(raw_root))
    tables.extend(load_education_nationality_series(raw_root))
    filosofi = load_filosofi_series(raw_root)
    if filosofi:
        tables.append(pd.DataFrame(filosofi))
    tables.extend(load_taiwan_moe_completion(raw_root))
    tables.extend(load_pisa_series(raw_root))
    surveys = load_survey_series(raw_root)
    if require_camme and not surveys:
        raise FileNotFoundError(
            "Camme archive missing: fetch insee_camme before preparing gold data."
        )
    tables.extend(surveys)
    drees = load_drees_series(raw_root)
    if require_drees and not drees:
        raise FileNotFoundError("DREES archive missing: fetch drees_barometer before preparing gold data.")
    if drees:
        tables.append(pd.DataFrame(drees))
    rsa = load_rsa_series(raw_root)
    if require_rsa and not rsa:
        raise FileNotFoundError(
            "RSA archives missing: fetch drees_rsa_eniacrams_trajectories, "
            "drees_rsa_national, drees_rsa_profiles, and insee_population_monthly_rsa "
            "before preparing gold data."
        )
    if rsa:
        tables.append(pd.DataFrame(rsa))
    # Housing: aggregates are rebuilt only when a Bronze input changed (slow REI workbooks).
    build_housing_silver(raw_root, silver_root)
    housing = load_housing_series(silver_root)
    if housing:
        tables.append(pd.DataFrame(housing))

    if not tables:
        raise FileNotFoundError(
            "No source data is available. Run `make fetch-data` and then `make prepare-data`."
        )
    normalized = pd.concat(tables, ignore_index=True, sort=False)
    for column in COMMON_COLUMNS:
        if column not in normalized:
            normalized[column] = ""
    normalized = normalized[COMMON_COLUMNS]
    normalized["period"] = normalized["period"].astype(str)
    validate_observations(normalized)
    validate_context_observations(normalized)
    validate_international_observations(normalized)
    validate_housing_observations(normalized)
    serialized = normalized.to_csv(index=False).encode("utf-8")
    dataset_version = hashlib.sha256(serialized).hexdigest()[:16]
    build_metadata = {
        "dataset_version": dataset_version,
        "built_at": now_utc_iso(),
        "rows": len(normalized),
        "indicators": int(normalized["indicator_id"].nunique()),
        "schema": "common-observation-v6",
        "compatible_schemas": [
            "common-observation-v5", "common-observation-v4", "common-observation-v3", "common-observation-v2",
            "common-observation-v1"
        ],
        "added_columns": [
            "window_start", "window_end", "age_group", "source_series_id",
            "source_maturity",
        ],
    }
    csv_content = serialized.decode("utf-8")
    manifest_content = json.dumps(build_metadata, ensure_ascii=False, indent=2) + "\n"
    catalog_content = json.dumps(INDICATORS, ensure_ascii=False, indent=2)
    _publish_snapshots({
        silver_root: {
            "observations.csv": csv_content,
            "manifest.json": manifest_content,
        },
        output_root: {
            "indicators.csv": csv_content,
            "manifest.json": manifest_content,
            "indicator_catalog.json": catalog_content,
        },
        # Keep the old path available until all local and deployed consumers migrate.
        legacy_output_root: {
            "indicators.csv": csv_content,
            "indicator_catalog.json": catalog_content,
        },
    })
    return normalized


def now_utc_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
