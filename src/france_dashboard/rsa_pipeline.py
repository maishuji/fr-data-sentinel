"""Validate and normalize official DREES RSA aggregate workbooks."""

from __future__ import annotations

import csv
from datetime import datetime
import hashlib
import io
import json
import math
import re
import xml.etree.ElementTree as element_tree
from pathlib import Path
from zipfile import BadZipFile

from openpyxl import load_workbook

from .sources import DREES_RSA_DOWNLOADS, INSEE_RSA_POPULATION_DOWNLOADS

DREES_RSA_ENIACRAMS_SOURCE_ID = "drees_rsa_eniacrams_trajectories"
DREES_RSA_NATIONAL_SOURCE_ID = "drees_rsa_national"
DREES_RSA_PROFILE_SOURCE_ID = "drees_rsa_profiles"
INSEE_POPULATION_SOURCE_ID = "insee_population_monthly_rsa"
RSA_YEARS = tuple(str(year) for year in range(2017, 2025))
_REQUIRED_POPULATION_PERIODS = tuple(f"{year}-01" for year in range(2018, 2026))
_ENIACRAMS_COLUMNS = (
    "serie_id", "serie_label", "age", "prestation", "annee", "maturite",
    "maturite_a_privilegier", "modalite", "unite", "valeur", "statut_diffusion",
)
_ENIACRAMS_CONTRACTS = {
    "traj05": {
        "label": "Nombre cumulé d'années de présence dans les minima sociaux au 31/12 des années n-10 à n-1 selon le dispositif",
        "age": "35-64 ans",
        "unit": "Moyenne",
        "years": tuple(str(year) for year in range(2016, 2025)),
        "indicator_id": "rsa_minima_presence_years_10y_mean",
        "output_unit": "fins d'année moyennes avec un minimum social sur 10",
        "maximum": 10.0,
        "notes": (
            "Moyenne sur la fenêtre n-10 à n-1 pour les bénéficiaires du RSA âgés "
            "de 35 à 64 ans; ce n'est pas une durée complète de perception du RSA."
        ),
    },
    "traj06": {
        "label": "Ancienneté dans les minima sociaux sur la période n-10 à n-1 selon le dispositif",
        "age": "35-64 ans",
        "unit": "Moyenne",
        "years": tuple(str(year) for year in range(2016, 2025)),
        "indicator_id": "rsa_minima_continuous_seniority_10y_mean",
        "output_unit": "fins d'année consécutives moyennes avec un minimum social, maximum 10",
        "maximum": 10.0,
        "notes": (
            "Ancienneté continue moyenne sur la fenêtre n-10 à n-1 pour les bénéficiaires "
            "du RSA âgés de 35 à 64 ans; ce n'est pas une durée complète de perception du RSA."
        ),
    },
    "sor02": {
        "label": "Taux de sortie du dispositif au cours de l’année n",
        "age": "17 ans et plus",
        "unit": "Pourcentage",
        "years": tuple(str(year) for year in range(2018, 2025)),
        "indicator_id": "rsa_exit_share_1y",
        "output_unit": "% des bénéficiaires du RSA à la fin de l'année précédente",
        "maximum": 100.0,
        "notes": (
            "Part des bénéficiaires du RSA sortant du dispositif au cours de l'année n; "
            "la tranche 17 ans et plus représente la population d'âge générale publiée."
        ),
    },
}

_RSA_WORKBOOKS = {
    DREES_RSA_NATIONAL_SOURCE_ID: {
        "title": "RSA et prime d'activité : Données nationales",
        "tables": {
            "Tableau 1": "Tableau 1 Nombre d'allocataires du RSA et de la prime d'activité au 31 décembre de chaque année en France depuis 2009",
            "Tableau 2": "Tableau 2 Nombre d'adultes bénéficiaires (allocataires+conjoints) du RSA et de la prime d'activité au 31 décembre de chaque année en France depuis 2009",
            "Tableau 3": "Tableau 3 Nombre de personnes couvertes par le RSA et la prime d'activité au 31 décembre de chaque année en France depuis 2009",
        },
        "markers": {
            "Tableau 1": (2024, "RSA (socle)", "Champ : France métropolitaine."),
            "Tableau 2": (2024, "RSA (socle)", "Champ : France métropolitaine."),
            "Tableau 3": (
                2024,
                "RSA (socle)",
                'La "population couverte par le RSA" désigne l\'allocataire, le conjoint et les personnes à charge.',
                "Champ : France métropolitaine.",
            ),
        },
    },
    DREES_RSA_PROFILE_SOURCE_ID: {
        "title": "RSA et prime d'activité : Données par sexe et configuration familiale",
        "tables": {
            "Tableau 1": "Tableau 1 Répartition par sexe et situation familiale des bénéficiaires du RSA (socle) au 31 décembre de chaque année depuis 2009",
            "Tableau 2": "Tableau 2 Répartition par sexe et situation familiale des bénéficiaires de la prime d'activité au 31 décembre de chaque année depuis 2016",
        },
        "markers": {
            "Tableau 1": (2024, "Effectif", "%", "Femmes", "Hommes", "Total", "Champ : France."),
            "Tableau 2": (2024, "Effectifs", "%", "Femmes", "Hommes", "Total", "Champ : France."),
        },
    },
}


def _text(value) -> str:
    return " ".join(str(value or "").replace("*", "").split())


def parse_rsa_eniacrams_csv(content: bytes) -> list[dict]:
    """Parse the three audited ENIACRAMS RSA KPIs from the official CSV attachment."""
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError("DREES ENIACRAMS CSV is not valid UTF-8.") from error

    matching_delimiters = []
    for delimiter in (",", ";"):
        try:
            header = next(csv.reader(io.StringIO(text), delimiter=delimiter, strict=True))
        except (StopIteration, csv.Error):
            continue
        if tuple(header) == _ENIACRAMS_COLUMNS:
            matching_delimiters.append(delimiter)
    if len(matching_delimiters) != 1:
        raise ValueError("DREES ENIACRAMS CSV schema or separator changed.")

    reader = csv.DictReader(
        io.StringIO(text, newline=""), delimiter=matching_delimiters[0], strict=True
    )

    selected = {}
    try:
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError("DREES ENIACRAMS CSV row does not match the expected schema.")
            series_id = row["serie_id"]
            contract = _ENIACRAMS_CONTRACTS.get(series_id)
            if contract is None:
                continue
            if row["serie_label"] != contract["label"]:
                raise ValueError(f"DREES ENIACRAMS label changed for {series_id}.")
            if not (
                row["prestation"] == "RSA"
                and row["statut_diffusion"] == "Diffusée"
                and row["maturite_a_privilegier"] == "1"
                and row["age"] == contract["age"]
                and row["unite"] == contract["unit"]
                and row["modalite"] == ""
            ):
                continue
            year = row["annee"]
            if year not in contract["years"]:
                continue
            key = (series_id, year)
            if key in selected:
                raise ValueError(f"Duplicate DREES ENIACRAMS observation for {series_id} {year}.")
            try:
                value = float(row["valeur"])
            except (TypeError, ValueError) as error:
                raise ValueError(f"Invalid DREES ENIACRAMS value for {series_id} {year}.") from error
            if not math.isfinite(value) or not 0 <= value <= contract["maximum"]:
                raise ValueError(f"Out-of-range DREES ENIACRAMS value for {series_id} {year}.")
            selected[key] = {
                "indicator_id": contract["indicator_id"],
                "period": year,
                "value": value,
                "unit": contract["output_unit"],
                "age": contract["age"],
                "age_group": contract["age"],
                "source_series_id": series_id,
                "source_maturity": row["maturite"],
                "notes": contract["notes"],
            }
    except csv.Error as error:
        raise ValueError("Malformed DREES ENIACRAMS CSV.") from error

    expected = {
        (series_id, year)
        for series_id, contract in _ENIACRAMS_CONTRACTS.items()
        for year in contract["years"]
    }
    if set(selected) != expected:
        missing = ", ".join(f"{series_id}/{year}" for series_id, year in sorted(expected - set(selected)))
        raise ValueError(f"DREES ENIACRAMS CSV is missing contracted observations: {missing}.")
    return [selected[key] for key in sorted(selected)]


def validate_rsa_workbook(content: bytes, source_id: str) -> None:
    """Reject malformed, swapped, incomplete, or structurally changed RSA workbooks."""
    contract = _RSA_WORKBOOKS.get(source_id)
    if contract is None:
        raise ValueError(f"Unknown DREES RSA source: {source_id}")
    try:
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except (OSError, ValueError, TypeError, KeyError, BadZipFile) as error:
        raise ValueError("Invalid DREES RSA XLSX workbook.") from error

    try:
        if "Sommaire" not in workbook:
            raise ValueError("DREES RSA workbook has no Sommaire.")
        summary = workbook["Sommaire"]
        if _text(summary.cell(1, 1).value) != _text(contract["title"]):
            raise ValueError("Unexpected DREES RSA workbook title.")

        listed_tables = {}
        for row in summary.iter_rows(values_only=True):
            if row and row[0] in contract["tables"]:
                table_name = row[0]
                if table_name in listed_tables:
                    raise ValueError(f"Duplicate {table_name} in DREES RSA Sommaire.")
                listed_tables[table_name] = row[1] if len(row) > 1 else None
        if set(listed_tables) != set(contract["tables"]):
            raise ValueError("DREES RSA Sommaire is missing expected tables.")

        for table_name, expected_title in contract["tables"].items():
            if table_name not in workbook:
                raise ValueError(f"DREES RSA workbook is missing {table_name}.")
            if _text(listed_tables[table_name]) != _text(expected_title):
                raise ValueError(f"DREES RSA Sommaire title changed for {table_name}.")
            sheet = workbook[table_name]
            if _text(sheet.cell(1, 1).value) != _text(expected_title):
                raise ValueError(f"DREES RSA sheet title changed for {table_name}.")
            values = [
                value if not isinstance(value, str) else _text(value)
                for row in sheet.iter_rows(values_only=True)
                for value in row
                if value is not None
            ]
            for marker in contract["markers"][table_name]:
                normalized = marker if not isinstance(marker, str) else _text(marker)
                if normalized not in values:
                    raise ValueError(f"DREES RSA {table_name} is missing marker {marker!r}.")
    finally:
        workbook.close()


def _number(value, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"DREES RSA {label} is not numeric.")
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"DREES RSA {label} is invalid.")
    return number


def _year(value) -> str | None:
    match = re.fullmatch(r"((?:19|20)\d{2})(?: \(\d+\))?", _text(value))
    return match.group(1) if match else None


def _find_unique_row(sheet, label: str, start: int = 1) -> int:
    rows = [row for row in range(start, sheet.max_row + 1)
            if _text(sheet.cell(row, 2).value) == _text(label)]
    if len(rows) != 1:
        raise ValueError(f"DREES RSA expected one row labelled {label!r}.")
    return rows[0]


def _post_break_columns(sheet, header_row: int, unit_row: int | None = None) -> dict[str, int]:
    columns = {}
    for column in range(1, sheet.max_column + 1):
        year = _year(sheet.cell(header_row, column).value)
        if year not in RSA_YEARS:
            continue
        if unit_row is not None:
            if _text(sheet.cell(unit_row, column).value) not in {"Effectif", "Effectifs"}:
                raise ValueError(f"DREES RSA {year} count column changed.")
            if _text(sheet.cell(unit_row, column + 1).value) != "%":
                raise ValueError(f"DREES RSA {year} percentage column changed.")
        columns[year] = column
    if set(columns) != set(RSA_YEARS):
        raise ValueError("DREES RSA workbook is missing a post-break year.")
    return columns


def _validate_block_scope(sheet, start_row: int, expected_scope: str) -> None:
    scope_markers = [
        _text(sheet.cell(row, column).value)
        for row in range(start_row, sheet.max_row + 1)
        for column in range(1, sheet.max_column + 1)
        if _text(sheet.cell(row, column).value).startswith("Champ :")
    ]
    if scope_markers != [expected_scope]:
        raise ValueError(
            f"DREES RSA selected block must contain exactly {expected_scope!r}."
        )


def extract_rsa_covered_counts(content: bytes) -> list[dict]:
    """Extract France-wide covered-person counts from the post-break series."""
    validate_rsa_workbook(content, DREES_RSA_NATIONAL_SOURCE_ID)
    workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    try:
        sheet = workbook["Tableau 3"]
        block_title = (
            "Nombre de personnes couvertes par le RSA et la prime d'activité au 31 décembre "
            "de chaque année en France depuis 2011"
        )
        title_row = _find_unique_row(sheet, block_title)
        header_rows = [row for row in range(title_row + 1, min(title_row + 7, sheet.max_row) + 1)
                       if any(_year(sheet.cell(row, column).value) == "2024"
                              for column in range(1, sheet.max_column + 1))]
        if len(header_rows) != 1:
            raise ValueError("DREES RSA France header row changed.")
        header_row = header_rows[0]
        columns = _post_break_columns(sheet, header_row)
        row_numbers = {
            label: _find_unique_row(sheet, label, header_row + 1)
            for label in ("RSA seul", "RSA + prime d'activité", "RSA (socle)")
        }
        total_row = row_numbers["RSA (socle)"]
        if (_text(sheet.cell(total_row + 1, 2).value) != "dont majoré"
                or _text(sheet.cell(total_row + 2, 2).value) != 'dont RSA "jeune"'):
            raise ValueError("DREES RSA total subcategory order changed.")
        row_numbers["dont majoré"] = total_row + 1
        row_numbers['dont RSA "jeune"'] = total_row + 2
        _validate_block_scope(sheet, max(row_numbers.values()) + 1, "Champ : France.")
        rows = []
        for year in RSA_YEARS:
            column = columns[year]
            total = _number(sheet.cell(row_numbers["RSA (socle)"], column).value, f"total {year}")
            rsa_only = _number(sheet.cell(row_numbers["RSA seul"], column).value, f"RSA seul {year}")
            combined = _number(
                sheet.cell(row_numbers["RSA + prime d'activité"], column).value,
                f"RSA avec prime d'activité {year}",
            )
            majorated = _number(sheet.cell(row_numbers["dont majoré"], column).value, f"RSA majoré {year}")
            young = _number(sheet.cell(row_numbers['dont RSA "jeune"'], column).value, f"RSA jeune {year}")
            if abs(rsa_only + combined - total) > 200 or majorated > total or young > total:
                raise ValueError(f"DREES RSA covered-person subtotals are inconsistent for {year}.")
            rows.append({
                "indicator_id": "rsa_covered_population_count",
                "period": year,
                "value": total,
                "population_group": "Allocataire, conjoint et personnes à charge couverts par le RSA",
            })
        return rows
    finally:
        workbook.close()


def extract_rsa_profiles(content: bytes) -> list[dict]:
    """Extract adult-beneficiary profile shares with explicit profile dimensions."""
    validate_rsa_workbook(content, DREES_RSA_PROFILE_SOURCE_ID)
    workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    try:
        sheet = workbook["Tableau 1"]
        header_rows = [row for row in range(1, min(sheet.max_row, 12) + 1)
                       if any(_year(sheet.cell(row, column).value) == "2024"
                              for column in range(1, sheet.max_column + 1))]
        if len(header_rows) != 1:
            raise ValueError("DREES RSA profile header row changed.")
        header_row = header_rows[0]
        columns = _post_break_columns(sheet, header_row, header_row + 1)
        women_row = _find_unique_row(sheet, "Femmes", header_row + 2)
        men_row = _find_unique_row(sheet, "Hommes", women_row + 1)
        total_row = _find_unique_row(sheet, "Total", men_row + 1)
        if not women_row < men_row < total_row:
            raise ValueError("DREES RSA profile category order changed.")
        dimension_rows = {
            "sex": (women_row, men_row),
            "sex_and_family_configuration": tuple(
                list(range(women_row + 1, men_row)) + list(range(men_row + 1, total_row))
            ),
        }
        if not dimension_rows["sex_and_family_configuration"]:
            raise ValueError("DREES RSA profile workbook has no family configurations.")
        _validate_block_scope(sheet, total_row + 1, "Champ : France.")

        observations = []
        for year in RSA_YEARS:
            column = columns[year]
            total = _number(sheet.cell(total_row, column).value, f"profile total {year}")
            total_share = _number(sheet.cell(total_row, column + 1).value, f"profile total share {year}")
            if total <= 0 or abs(total_share - 100) > 0.05:
                raise ValueError(f"DREES RSA profile total is invalid for {year}.")
            for dimension, rows in dimension_rows.items():
                dimension_count = 0.0
                dimension_share = 0.0
                for row in rows:
                    category = str(sheet.cell(row, 2).value or "").strip()
                    if not category:
                        raise ValueError(f"DREES RSA profile category is empty for {year}.")
                    count = _number(sheet.cell(row, column).value, f"{category} count {year}")
                    share = _number(sheet.cell(row, column + 1).value, f"{category} share {year}")
                    if share > 100 or abs(count / total * 100 - share) > 0.05:
                        raise ValueError(f"DREES RSA profile percentage is inconsistent for {category}, {year}.")
                    dimension_count += count
                    dimension_share += share
                    observations.append({
                        "indicator_id": "rsa_recipient_profile_share",
                        "period": year,
                        "value": share,
                        "count": count,
                        "denominator_value": total,
                        "profile_dimension": dimension,
                        "category": category,
                        "population_group": "Adultes bénéficiaires du RSA (allocataires et conjoints)",
                    })
                if abs(dimension_count - total) > 1000 or abs(dimension_share - 100) > 0.05:
                    raise ValueError(f"DREES RSA {dimension} categories do not total 100 for {year}.")
        return observations
    finally:
        workbook.close()


def _sdmx_values(element) -> dict[str, str]:
    values = dict(element.attrib)
    for child in element.iter():
        key = child.attrib.get("id") or child.attrib.get("concept")
        value = child.attrib.get("value")
        if key and value is not None:
            values[key] = value
    return values


def parse_insee_population(content: bytes) -> list[dict]:
    """Validate and parse the required Insee monthly population denominators."""
    try:
        root = element_tree.fromstring(content)
    except element_tree.ParseError as error:
        raise ValueError("Invalid Insee population SDMX XML.") from error
    series_elements = [item for item in root.iter() if item.tag.rsplit("}", 1)[-1] == "Series"]
    if len(series_elements) != 1:
        raise ValueError("Insee population response must contain exactly one series.")
    series = series_elements[0]
    contract = _sdmx_values(series)
    expected = {
        "IDBANK": "001641607", "FREQ": "M", "REF_AREA": "FE",
        "UNIT_MEASURE": "INDIVIDUS", "UNIT_MULT": "3",
    }
    if any(contract.get(key) != value for key, value in expected.items()):
        raise ValueError("Insee population series contract changed.")
    title = contract.get("TITLE") or contract.get("TITLE_FR") or ""
    title_words = title.casefold()
    if not all(fragment in title_words for fragment in (
        "population au début du mois", "france", "mayotte", "2014"
    )):
        raise ValueError("Insee population series title changed.")
    last_update = contract.get("LAST_UPDATE")
    if not last_update:
        raise ValueError("Insee population series has no LAST_UPDATE.")

    observations = []
    seen = set()
    for observation in series.iter():
        if observation.tag.rsplit("}", 1)[-1] != "Obs":
            continue
        values = _sdmx_values(observation)
        period = values.get("TIME_PERIOD") or values.get("TIME_PERIOD_START")
        if period not in _REQUIRED_POPULATION_PERIODS:
            continue
        if period in seen:
            raise ValueError(f"Duplicate Insee population observation for {period}.")
        seen.add(period)
        raw_value = values.get("OBS_VALUE")
        try:
            if raw_value is None:
                raise ValueError("missing value")
            value = float(raw_value) * 1000
        except (TypeError, ValueError) as error:
            raise ValueError(f"Invalid Insee population value for {period}.") from error
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"Invalid Insee population value for {period}.")
        observations.append({
            "period": period,
            "value": value,
            "status": values.get("OBS_STATUS", ""),
            "last_update": values.get("LAST_UPDATE", last_update),
        })
    if seen != set(_REQUIRED_POPULATION_PERIODS):
        raise ValueError("Insee population response is missing a required January period.")
    return sorted(observations, key=lambda row: row["period"])


def parse_insee_annual_population(content: bytes) -> list[dict]:
    """Validate and parse Insee series 001641586, total population at 1 January."""
    try:
        root = element_tree.fromstring(content)
    except element_tree.ParseError as error:
        raise ValueError("Invalid Insee annual population SDMX XML.") from error
    series_elements = [item for item in root.iter() if item.tag.rsplit("}", 1)[-1] == "Series"]
    if len(series_elements) != 1:
        raise ValueError("Insee annual population response must contain exactly one series.")
    series = series_elements[0]
    contract = _sdmx_values(series)
    expected = {
        "IDBANK": "001641586", "FREQ": "A", "REF_AREA": "FE",
        "UNIT_MEASURE": "INDIVIDUS", "UNIT_MULT": "0",
    }
    if any(contract.get(key) != value for key, value in expected.items()):
        raise ValueError("Insee annual population series contract changed.")
    title = (contract.get("TITLE") or contract.get("TITLE_FR") or "").casefold()
    if not all(fragment in title for fragment in (
        "population totale au 1er janvier", "france", "mayotte", "2014"
    )):
        raise ValueError("Insee annual population series title changed.")
    last_update = contract.get("LAST_UPDATE")
    if not last_update:
        raise ValueError("Insee annual population series has no LAST_UPDATE.")

    observations = []
    seen = set()
    for observation in series.iter():
        if observation.tag.rsplit("}", 1)[-1] != "Obs":
            continue
        values = _sdmx_values(observation)
        period = values.get("TIME_PERIOD") or ""
        if not re.fullmatch(r"(19|20)\d{2}", period):
            raise ValueError(f"Invalid Insee annual population period: {period!r}.")
        if period in seen:
            raise ValueError(f"Duplicate Insee annual population observation for {period}.")
        seen.add(period)
        try:
            value = float(values["OBS_VALUE"])
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"Invalid Insee annual population value for {period}.") from error
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"Invalid Insee annual population value for {period}.")
        observations.append({
            "period": period,
            "value": value,
            "status": values.get("OBS_STATUS", ""),
            "last_update": values.get("LAST_UPDATE", last_update),
        })
    if not observations:
        raise ValueError("Insee annual population response has no observation.")
    return sorted(observations, key=lambda row: row["period"])


def validate_rsa_content(content: bytes, source_id: str) -> None:
    """Run the complete source-specific semantic validation before archival."""
    if source_id == DREES_RSA_ENIACRAMS_SOURCE_ID:
        parse_rsa_eniacrams_csv(content)
    elif source_id == DREES_RSA_NATIONAL_SOURCE_ID:
        extract_rsa_covered_counts(content)
    elif source_id == DREES_RSA_PROFILE_SOURCE_ID:
        extract_rsa_profiles(content)
    elif source_id == INSEE_POPULATION_SOURCE_ID:
        parse_insee_population(content)
    else:
        raise ValueError(f"Unknown DREES RSA source: {source_id}")


def _manifest_record(raw_root: Path, manifest: dict, source_id: str) -> tuple[Path, dict]:
    record = manifest["sources"].get(source_id)
    if not isinstance(record, dict):
        raise ValueError(f"DREES RSA manifest record is invalid for {source_id}.")
    required = {
        "path", "source_id", "publisher", "source_url", "dataset_url", "license",
        "source_release", "retrieved_at", "sha256", "size_bytes",
    }
    missing = sorted(required.difference(record))
    if missing:
        raise ValueError(
            f"DREES RSA manifest provenance is missing for {source_id}: "
            + ", ".join(missing)
        )

    spec = DREES_RSA_DOWNLOADS[source_id]
    expected = {
        "source_id": source_id,
        "publisher": spec["publisher"],
        "source_url": spec["url"],
        "dataset_url": spec["dataset_url"],
        "license": spec["license"],
        "source_release": spec["release"],
    }
    if any(record[field] != value for field, value in expected.items()):
        raise ValueError(f"DREES RSA manifest provenance changed for {source_id}.")

    try:
        retrieved_at = datetime.fromisoformat(
            str(record["retrieved_at"]).replace("Z", "+00:00")
        )
    except ValueError as error:
        raise ValueError(f"DREES RSA retrieval timestamp is invalid for {source_id}.") from error
    if retrieved_at.tzinfo is None:
        raise ValueError(f"DREES RSA retrieval timestamp has no timezone for {source_id}.")

    relative_path = Path(str(record["path"]))
    if relative_path.is_absolute() or ".." in relative_path.parts:
        raise ValueError(f"DREES RSA archive path is unsafe for {source_id}.")
    path = raw_root / relative_path
    if not path.is_file() or not path.resolve().is_relative_to(raw_root.resolve()):
        raise FileNotFoundError(f"Archived DREES RSA workbook is missing for {source_id}.")

    content = path.read_bytes()
    size_bytes = record["size_bytes"]
    if isinstance(size_bytes, bool) or not isinstance(size_bytes, int) or size_bytes != len(content):
        raise ValueError(f"DREES RSA archive size changed for {source_id}.")
    digest = hashlib.sha256(content).hexdigest()
    if record["sha256"] != digest:
        raise ValueError(f"DREES RSA archive checksum changed for {source_id}.")
    return path, record


def _with_provenance(rows: list[dict], record: dict, source_id: str) -> list[dict]:
    for row in rows:
        year = row["period"]
        is_profile = row["indicator_id"] == "rsa_recipient_profile_share"
        row.update({
            "geography_id": "FR",
            "geography_name": "France",
            "comparison_group": "france",
            "source_entity": "France",
            "comparability": "national",
            "reference_type": "stock_31_december",
            "reference_date": f"{year}-12-31",
            "unit": "% des adultes bénéficiaires du RSA" if is_profile else "personnes couvertes",
            "denominator": (
                "Adultes bénéficiaires du RSA (allocataires et conjoints)" if is_profile
                else "Aucun; dénombrement de personnes couvertes"
            ),
            "denominator_year": year if is_profile else "",
            "nationality": "all",
            "source_id": source_id,
            "source_release": record["source_release"],
            "retrieved_at": record["retrieved_at"],
            "status": "published",
            "break_id": "rsa_cnaf_2016_production_change" if year == "2017" else "",
            "notes": (
                "Parts publiées des adultes bénéficiaires; couples comptés pour chaque adulte. "
                "Rupture CNAF en 2016; série publiée ici à partir de 2017."
                if is_profile else
                "Population couverte = allocataire, conjoint et personnes à charge. "
                "Rupture CNAF en 2016; série France publiée ici à partir de 2017."
            ),
            "count_unit": "personnes",
            "count": row.get("count", row["value"]),
            "denominator_value": row.get("denominator_value"),
            "measure_type": "percentage" if is_profile else "count",
            "profile_dimension": row.get("profile_dimension", ""),
            "license": record["license"],
            "category": row.get("category", ""),
        })
    return rows


def load_rsa_population_denominators(raw_root: Path = Path("data/bronze")) -> list[dict]:
    """Load the archived Insee denominator series with verified provenance."""
    manifest_path = raw_root / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError("Insee RSA population manifest is missing.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    record = manifest.get("sources", {}).get(INSEE_POPULATION_SOURCE_ID)
    if not isinstance(record, dict):
        raise FileNotFoundError("Insee RSA population manifest record is missing.")
    required = {
        "path", "source_id", "publisher", "source_url", "dataset_url", "license",
        "source_release", "retrieved_at", "sha256", "size_bytes",
    }
    missing = sorted(required.difference(record))
    if missing:
        raise ValueError("Insee population manifest provenance is missing: " + ", ".join(missing))
    spec = INSEE_RSA_POPULATION_DOWNLOADS[INSEE_POPULATION_SOURCE_ID]
    expected = {
        "source_id": INSEE_POPULATION_SOURCE_ID, "publisher": spec["publisher"],
        "source_url": spec["url"], "dataset_url": spec["dataset_url"],
        "license": spec["license"],
    }
    if any(record[field] != value for field, value in expected.items()):
        raise ValueError("Insee population manifest provenance changed.")
    try:
        retrieved_at = datetime.fromisoformat(str(record["retrieved_at"]).replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError("Insee population retrieval timestamp is invalid.") from error
    if retrieved_at.tzinfo is None:
        raise ValueError("Insee population retrieval timestamp has no timezone.")
    relative_path = Path(str(record["path"]))
    if relative_path.is_absolute() or ".." in relative_path.parts:
        raise ValueError("Insee population archive path is unsafe.")
    path = raw_root / relative_path
    if not path.is_file() or not path.resolve().is_relative_to(raw_root.resolve()):
        raise FileNotFoundError("Archived Insee population series is missing.")
    content = path.read_bytes()
    if (isinstance(record["size_bytes"], bool) or not isinstance(record["size_bytes"], int)
            or record["size_bytes"] != len(content)):
        raise ValueError("Insee population archive size changed.")
    if record["sha256"] != hashlib.sha256(content).hexdigest():
        raise ValueError("Insee population archive checksum changed.")
    rows = parse_insee_population(content)
    if record["source_release"] != rows[0]["last_update"]:
        raise ValueError("Insee population source release changed.")
    for row in rows:
        row.update({
            "source_id": INSEE_POPULATION_SOURCE_ID,
            "source_release": record["source_release"],
            "retrieved_at": record["retrieved_at"],
        })
    return rows


def calculate_rsa_population_shares(
    rsa_counts: list[dict], population_denominators: list[dict]
) -> list[dict]:
    """Calculate RSA population shares using year N's count and January N+1 population."""
    denominators = {}
    for denominator in population_denominators:
        period = denominator.get("period")
        if period in denominators:
            raise ValueError(f"Duplicate population denominator for {period}.")
        value = denominator.get("value")
        if (not isinstance(period, str) or isinstance(value, bool)
                or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0):
            raise ValueError("Invalid population denominator.")
        denominators[period] = denominator

    output = []
    seen_years = set()
    for count_row in rsa_counts:
        year = count_row.get("period")
        value = count_row.get("value")
        if not isinstance(year, str) or not re.fullmatch(r"\d{4}", year) or year in seen_years:
            raise ValueError("Invalid or duplicate RSA year.")
        seen_years.add(year)
        if (isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value) or value < 0):
            raise ValueError(f"Invalid RSA count for {year}.")
        reference_period = f"{int(year) + 1}-01"
        denominator = denominators.get(reference_period)
        if denominator is None:
            raise ValueError(f"Missing population denominator for {reference_period}.")
        if value > denominator["value"]:
            raise ValueError(f"RSA count exceeds population for {year}.")
        row = dict(count_row)
        row.update({
            "indicator_id": "rsa_covered_population_share",
            "value": value / denominator["value"] * 100,
            "unit": "% de la population résidente",
            "denominator": "Population résidente Insee au 1er janvier suivant",
            "denominator_year": str(int(year) + 1),
            "denominator_value": denominator["value"],
            "denominator_source_id": denominator.get("source_id", ""),
            "denominator_source_release": denominator.get("source_release", ""),
            "denominator_retrieved_at": denominator.get("retrieved_at", ""),
            "denominator_reference_date": f"{reference_period}-01",
            "denominator_status": denominator.get("status", ""),
        })
        output.append(row)
    return output


def _with_trajectory_provenance(rows: list[dict], record: dict) -> list[dict]:
    """Add explicit year-end windows and Bronze lineage to ENIACRAMS rows."""
    for row in rows:
        year = int(row["period"])
        is_exit = row["indicator_id"] == "rsa_exit_share_1y"
        row.update({
            "geography_id": "FR",
            "geography_name": "France",
            "comparison_group": "france",
            "source_entity": "France",
            "comparability": "national",
            "reference_type": "year_end_transition" if is_exit else "retrospective_year_end_window",
            "reference_date": f"{year}-12-31",
            "window_start": f"{year - (1 if is_exit else 10)}-12-31",
            "window_end": f"{year if is_exit else year - 1}-12-31",
            "denominator": (
                "Bénéficiaires du RSA âgés de 17 ans et plus au 31 décembre de l'année n-1"
                if is_exit else
                "Bénéficiaires du RSA âgés de 35 à 64 ans au 31 décembre de l'année n"
            ),
            "denominator_year": str(year - 1) if is_exit else str(year),
            "population_group": (
                "Bénéficiaires du RSA âgés de 17 ans et plus au 31 décembre de l'année n-1"
                if is_exit else
                "Bénéficiaires du RSA âgés de 35 à 64 ans au 31 décembre de l'année n"
            ),
            "nationality": "all",
            "source_id": DREES_RSA_ENIACRAMS_SOURCE_ID,
            "source_release": record["source_release"],
            "retrieved_at": record["retrieved_at"],
            "status": "published",
            "break_id": "",
            "measure_type": "percentage" if is_exit else "mean_year_end_count",
            "license": record["license"],
        })
    return rows


def load_rsa_series(raw_root: Path = Path("data/bronze")) -> list[dict]:
    """Load all archived RSA sources, or skip the wholly absent optional track."""
    manifest_path = raw_root / "manifest.json"
    if not manifest_path.exists():
        return []
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    sources = manifest.get("sources", {})
    required = {
        DREES_RSA_ENIACRAMS_SOURCE_ID,
        DREES_RSA_NATIONAL_SOURCE_ID,
        DREES_RSA_PROFILE_SOURCE_ID,
        INSEE_POPULATION_SOURCE_ID,
    }
    present = required.intersection(sources)
    if not present:
        return []
    if present != required:
        raise FileNotFoundError(
            "The DREES RSA workbooks, ENIACRAMS CSV, and Insee population series are "
            "required when the RSA track is present."
        )
    trajectories_path, trajectories_record = _manifest_record(
        raw_root, manifest, DREES_RSA_ENIACRAMS_SOURCE_ID
    )
    national_path, national_record = _manifest_record(
        raw_root, manifest, DREES_RSA_NATIONAL_SOURCE_ID
    )
    profile_path, profile_record = _manifest_record(
        raw_root, manifest, DREES_RSA_PROFILE_SOURCE_ID
    )
    rows = _with_trajectory_provenance(
        parse_rsa_eniacrams_csv(trajectories_path.read_bytes()),
        trajectories_record,
    )
    rows.extend(_with_provenance(
        extract_rsa_covered_counts(national_path.read_bytes()),
        national_record,
        DREES_RSA_NATIONAL_SOURCE_ID,
    ))
    count_rows = [
        row for row in rows if row["indicator_id"] == "rsa_covered_population_count"
    ]
    rows.extend(_with_provenance(
        extract_rsa_profiles(profile_path.read_bytes()),
        profile_record,
        DREES_RSA_PROFILE_SOURCE_ID,
    ))
    shares = calculate_rsa_population_shares(
        count_rows,
        load_rsa_population_denominators(raw_root),
    )
    for row in shares:
        row.update({
            "measure_type": "percentage",
            "count": next(
                count["value"] for count in count_rows if count["period"] == row["period"]
            ),
            "count_unit": "personnes couvertes",
            "notes": (
                "Population couverte par le RSA au 31 décembre rapportée à la population "
                "résidente Insee au 1er janvier suivant."
            ),
        })
    rows.extend(shares)
    return rows
