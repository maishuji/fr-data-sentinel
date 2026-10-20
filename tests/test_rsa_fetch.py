"""Validate and archive the two audited DREES RSA workbooks."""

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from openpyxl import Workbook

from france_dashboard.fetch import fetch_all
from france_dashboard.rsa_pipeline import (
    DREES_RSA_NATIONAL_SOURCE_ID,
    DREES_RSA_PROFILE_SOURCE_ID,
    validate_rsa_workbook,
)
from france_dashboard.sources import DREES_RSA_DOWNLOADS


WORKBOOKS = {
    DREES_RSA_NATIONAL_SOURCE_ID: {
        "title": "RSA et prime d'activité : Données nationales",
        "tables": {
            "Tableau 1": "Tableau 1 Nombre d'allocataires du RSA et de la prime d'activité au 31 décembre de chaque année en France depuis 2009",
            "Tableau 2": "Tableau 2 Nombre d'adultes bénéficiaires (allocataires+conjoints) du RSA et de la prime d'activité au 31 décembre de chaque année en France depuis 2009",
            "Tableau 3": "Tableau 3 Nombre de personnes couvertes* par le RSA et la prime d'activité au 31 décembre de chaque année en France depuis 2009",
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
            "Tableau 1": (2024, "Effectif", "%", "Femmes", "Hommes", "Total", "Champ : France. "),
            "Tableau 2": (2024, "Effectifs", "%", "Femmes", "Hommes", "Total", "Champ : France. "),
        },
    },
}


def workbook_bytes(source_id, title_override=None):
    """Create a minimal workbook preserving the audited semantic labels."""
    contract = WORKBOOKS[source_id]
    book = Workbook()
    summary = book.active
    summary.title = "Sommaire"
    summary.append([title_override or contract["title"]])
    summary.append([])
    for sheet_name, title in contract["tables"].items():
        summary.append([sheet_name, title])
        sheet = book.create_sheet(sheet_name)
        sheet.append([title])
        for marker in contract["markers"][sheet_name]:
            sheet.append([None, marker])
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


class RsaFetchTests(unittest.TestCase):
    def test_validators_distinguish_national_and_profile_workbooks(self):
        for source_id in WORKBOOKS:
            with self.subTest(source_id=source_id):
                validate_rsa_workbook(workbook_bytes(source_id), source_id)

        with self.assertRaises(ValueError):
            validate_rsa_workbook(
                workbook_bytes(DREES_RSA_PROFILE_SOURCE_ID),
                DREES_RSA_NATIONAL_SOURCE_ID,
            )
        with self.assertRaises(ValueError):
            validate_rsa_workbook(b"<html>not a workbook</html>", DREES_RSA_PROFILE_SOURCE_ID)

    def test_fetch_archives_each_valid_workbook_with_provenance(self):
        for source_id in WORKBOOKS:
            with self.subTest(source_id=source_id), tempfile.TemporaryDirectory() as directory, patch(
                "requests.Session.get"
            ) as get:
                root = Path(directory)
                get.return_value.status_code = 200
                get.return_value.raise_for_status.return_value = None
                get.return_value.headers = {
                    "content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                }
                get.return_value.url = DREES_RSA_DOWNLOADS[source_id]["url"]
                get.return_value.content = workbook_bytes(source_id)

                self.assertEqual(fetch_all(root, source_ids=[source_id]), (1, 0))
                record = json.loads((root / "manifest.json").read_text(encoding="utf-8"))["sources"][source_id]
                self.assertTrue(record["sha256"])
                self.assertTrue((root / record["path"]).is_file())
                self.assertEqual(record["license"], "Licence Ouverte v2.0 (Etalab)")
                self.assertEqual(record["source_release"], "2024")

    def test_invalid_refresh_preserves_previous_valid_manifest_record(self):
        source_id = DREES_RSA_NATIONAL_SOURCE_ID
        with tempfile.TemporaryDirectory() as directory, patch("requests.Session.get") as get:
            root = Path(directory)
            get.return_value.status_code = 200
            get.return_value.raise_for_status.return_value = None
            get.return_value.headers = {
                "content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            }
            get.return_value.url = DREES_RSA_DOWNLOADS[source_id]["url"]
            get.return_value.content = workbook_bytes(source_id)
            self.assertEqual(fetch_all(root, source_ids=[source_id]), (1, 0))
            first = json.loads((root / "manifest.json").read_text(encoding="utf-8"))["sources"][source_id]

            for invalid in (
                b"<html>bad response</html>",
                workbook_bytes(DREES_RSA_PROFILE_SOURCE_ID),
                workbook_bytes(source_id, title_override="Changed workbook"),
            ):
                get.return_value.content = invalid
                self.assertEqual(fetch_all(root, refresh=True, source_ids=[source_id]), (0, 1))
                current = json.loads((root / "manifest.json").read_text(encoding="utf-8"))["sources"][source_id]
                self.assertEqual(current, first)


if __name__ == "__main__":
    unittest.main()
