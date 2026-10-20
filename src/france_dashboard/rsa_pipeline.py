"""Validate and normalize official DREES RSA aggregate workbooks."""

from __future__ import annotations

import io
from zipfile import BadZipFile

from openpyxl import load_workbook

DREES_RSA_NATIONAL_SOURCE_ID = "drees_rsa_national"
DREES_RSA_PROFILE_SOURCE_ID = "drees_rsa_profiles"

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
