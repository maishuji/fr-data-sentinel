"""Normalize the audited post-break DREES RSA series from Bronze."""

import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

from france_dashboard.pipeline import prepare_data
from france_dashboard.rsa_pipeline import (
    DREES_RSA_NATIONAL_SOURCE_ID,
    DREES_RSA_PROFILE_SOURCE_ID,
    extract_rsa_covered_counts,
    extract_rsa_profiles,
    load_rsa_series,
)
from france_dashboard.sources import DREES_RSA_DOWNLOADS

NATIONAL_TITLE = "RSA et prime d'activité : Données nationales"
NATIONAL_TABLES = {
    "Tableau 1": "Tableau 1 Nombre d'allocataires du RSA et de la prime d'activité au 31 décembre de chaque année en France depuis 2009",
    "Tableau 2": "Tableau 2 Nombre d'adultes bénéficiaires (allocataires+conjoints) du RSA et de la prime d'activité au 31 décembre de chaque année en France depuis 2009",
    "Tableau 3": "Tableau 3 Nombre de personnes couvertes par le RSA et la prime d'activité au 31 décembre de chaque année en France depuis 2009",
}
PROFILE_TITLE = "RSA et prime d'activité : Données par sexe et configuration familiale"
PROFILE_TABLES = {
    "Tableau 1": "Tableau 1 Répartition par sexe et situation familiale des bénéficiaires du RSA (socle) au 31 décembre de chaque année depuis 2009",
    "Tableau 2": "Tableau 2 Répartition par sexe et situation familiale des bénéficiaires de la prime d'activité au 31 décembre de chaque année depuis 2016",
}
YEARS = tuple(range(2017, 2025))


def _save(book):
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


def national_workbook_bytes(inconsistent_total=False, scope="Champ : France."):
    book = Workbook()
    summary = book.active
    summary.title = "Sommaire"
    summary.append([NATIONAL_TITLE])
    summary.append([])
    for name, title in NATIONAL_TABLES.items():
        summary.append([name, title])
        sheet = book.create_sheet(name)
        sheet["A1"] = title
        if name != "Tableau 3":
            sheet.append([None, 2024])
            sheet.append([None, "RSA (socle)"])
            sheet.append([None, "Champ : France métropolitaine."])

    sheet = book["Tableau 3"]
    sheet["B33"] = "Nombre de personnes couvertes par le RSA et la prime d'activité au 31 décembre de chaque année en France depuis 2011"
    headers = (2011, 2012, 2013, 2014, 2015, 2016, 2017, "2016 (2)", *YEARS)
    for column, header in enumerate(headers, start=3):
        sheet.cell(35, column, header)
    labels = {
        42: "RSA seul",
        43: "RSA + prime d'activité",
        44: "RSA (socle)",
        45: "dont majoré ",
        46: 'dont RSA "jeune"',
        47: "RSA activité seul",
        48: "dont majoré ",
        49: 'dont RSA "jeune"',
    }
    for row, label in labels.items():
        sheet.cell(row, 2, label)
    for column, header in enumerate(headers, start=3):
        normalized_year = int(str(header).split()[0])
        total = 9000 if column == 9 else 2000 + normalized_year - 2017
        rsa_only = total * 7 // 10
        combined = total - rsa_only
        sheet.cell(42, column, rsa_only)
        sheet.cell(43, column, combined)
        sheet.cell(44, column, total + (1000 if inconsistent_total and header == 2024 else 0))
        sheet.cell(45, column, total // 5)
        sheet.cell(46, column, total // 100)
    sheet["B29"] = "Champ : France métropolitaine."
    sheet["B58"] = 'La "population couverte par le RSA" désigne l\'allocataire, le conjoint et les personnes à charge.'
    sheet["B60"] = scope
    sheet["B61"] = "Sources : CNAF ; MSA."
    return _save(book)


def profile_workbook_bytes(inconsistent_percentage=False, scope="Champ : France. "):
    book = Workbook()
    summary = book.active
    summary.title = "Sommaire"
    summary.append([PROFILE_TITLE])
    summary.append([])
    for name, title in PROFILE_TABLES.items():
        summary.append([name, title])
        sheet = book.create_sheet(name)
        sheet["A1"] = title

    sheet = book["Tableau 1"]
    headers = (2016, 2017, "2016 (4)", *YEARS)
    for index, header in enumerate(headers):
        column = 3 + 2 * index
        sheet.cell(4, column, header)
        sheet.cell(5, column, "Effectif")
        sheet.cell(5, column + 1, "%")
    categories = (
        (6, "Femmes", 60),
        (7, "femmes seules sans personne à charge", 20),
        (8, "femmes en couple avec 1 personne à charge", 40),
        (9, "Hommes", 40),
        (10, "hommes seuls sans personne à charge", 15),
        (11, "hommes en couple avec 1 personne à charge", 25),
        (12, "Total", 100),
    )
    for row, label, _count in categories:
        sheet.cell(row, 2, label)
    for index, header in enumerate(headers):
        column = 3 + 2 * index
        for row, _label, count in categories:
            sheet.cell(row, column, 999 if index == 1 else count)
            percentage = float(count)
            if inconsistent_percentage and header == 2024 and row == 7:
                percentage += 1
            sheet.cell(row, column + 1, percentage)
    sheet["B30"] = "Attention, rupture de série."
    sheet["B35"] = scope
    if scope.strip() != "Champ : France.":
        sheet["B2"] = "Champ : France."
    sheet["B36"] = "Sources : CNAF ; MSA."

    activity = book["Tableau 2"]
    for marker in (2024, "Effectifs", "%", "Femmes", "Hommes", "Total", "Champ : France. "):
        activity.append([None, marker])
    return _save(book)


def rsa_manifest_record(source_id, path, content, root):
    """Build the complete provenance record produced by the Bronze fetcher."""
    spec = DREES_RSA_DOWNLOADS[source_id]
    return {
        "path": str(path.relative_to(root)),
        "source_id": source_id,
        "publisher": spec["publisher"],
        "source_url": spec["url"],
        "dataset_url": spec["dataset_url"],
        "license": spec["license"],
        "source_release": spec["release"],
        "retrieved_at": "2026-10-20T00:00:00+00:00",
        "sha256": hashlib.sha256(content).hexdigest(),
        "size_bytes": len(content),
    }


def archived_rsa_sources(root):
    national_path = root / DREES_RSA_NATIONAL_SOURCE_ID / "national.xlsx"
    profile_path = root / DREES_RSA_PROFILE_SOURCE_ID / "profiles.xlsx"
    national_path.parent.mkdir(parents=True)
    profile_path.parent.mkdir(parents=True)
    national_content = national_workbook_bytes()
    profile_content = profile_workbook_bytes()
    national_path.write_bytes(national_content)
    profile_path.write_bytes(profile_content)
    manifest = {
        "sources": {
            DREES_RSA_NATIONAL_SOURCE_ID: rsa_manifest_record(
                DREES_RSA_NATIONAL_SOURCE_ID, national_path, national_content, root
            ),
            DREES_RSA_PROFILE_SOURCE_ID: rsa_manifest_record(
                DREES_RSA_PROFILE_SOURCE_ID, profile_path, profile_content, root
            ),
        }
    }
    (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


class RsaPipelineTests(unittest.TestCase):
    def test_extracts_post_break_france_covered_population(self):
        rows = extract_rsa_covered_counts(national_workbook_bytes())
        self.assertEqual([row["period"] for row in rows], [str(year) for year in YEARS])
        self.assertEqual(rows[0]["value"], 2000.0)
        self.assertEqual(rows[-1]["value"], 2007.0)
        self.assertEqual({row["population_group"] for row in rows}, {
            "Allocataire, conjoint et personnes à charge couverts par le RSA"
        })
        with self.assertRaises(ValueError):
            extract_rsa_covered_counts(national_workbook_bytes(inconsistent_total=True))

    def test_rejects_changed_scope_in_the_selected_france_blocks(self):
        with self.assertRaisesRegex(ValueError, "selected block.*Champ : France"):
            extract_rsa_covered_counts(
                national_workbook_bytes(scope="Champ : France métropolitaine.")
            )
        with self.assertRaisesRegex(ValueError, "selected block.*Champ : France"):
            extract_rsa_profiles(
                profile_workbook_bytes(scope="Champ : France métropolitaine. ")
            )

    def test_extracts_separate_sex_and_family_profile_dimensions(self):
        rows = extract_rsa_profiles(profile_workbook_bytes())
        self.assertEqual(len(rows), len(YEARS) * 6)
        self.assertEqual({row["profile_dimension"] for row in rows}, {
            "sex", "sex_and_family_configuration"
        })
        recent = [row for row in rows if row["period"] == "2024"]
        self.assertEqual(sum(row["value"] for row in recent if row["profile_dimension"] == "sex"), 100)
        self.assertEqual(sum(row["count"] for row in recent if row["profile_dimension"] == "sex"), 100)
        self.assertTrue(all(row["denominator_value"] == 100 for row in recent))
        with self.assertRaises(ValueError):
            extract_rsa_profiles(profile_workbook_bytes(inconsistent_percentage=True))

    def test_loads_complete_archives_with_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archived_rsa_sources(root)
            rows = load_rsa_series(root)
        self.assertEqual(len(rows), len(YEARS) * 7)
        self.assertEqual({row["indicator_id"] for row in rows}, {
            "rsa_covered_population_count", "rsa_recipient_profile_share"
        })
        self.assertEqual({row["reference_date"][-5:] for row in rows}, {"12-31"})
        self.assertEqual({row["license"] for row in rows}, {"Licence Ouverte v2.0 (Etalab)"})

    def test_partial_archive_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archived_rsa_sources(root)
            manifest_path = root / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            del manifest["sources"][DREES_RSA_PROFILE_SOURCE_ID]
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(FileNotFoundError):
                load_rsa_series(root)

    def test_strict_preparation_keeps_previous_gold_without_rsa(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            gold_root = root / "gold"
            gold_root.mkdir()
            previous = gold_root / "indicators.csv"
            previous.write_text("previous gold snapshot\n", encoding="utf-8")

            with self.assertRaisesRegex(FileNotFoundError, "drees_rsa_national.*drees_rsa_profiles"):
                prepare_data(
                    raw_root=root / "bronze",
                    fallback_root=root / "fallback",
                    output_root=gold_root,
                    silver_root=root / "silver",
                    legacy_output_root=root / "processed",
                    require_rsa=True,
                )

            self.assertEqual(previous.read_text(encoding="utf-8"), "previous gold snapshot\n")
            self.assertFalse((root / "silver").exists())

    def test_missing_or_changed_bronze_provenance_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archived_rsa_sources(root)
            manifest_path = root / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            record = manifest["sources"][DREES_RSA_NATIONAL_SOURCE_ID]
            manifest["sources"][DREES_RSA_NATIONAL_SOURCE_ID] = {"path": record["path"]}
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "manifest provenance is missing"):
                load_rsa_series(root)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archived_rsa_sources(root)
            manifest_path = root / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            record = manifest["sources"][DREES_RSA_NATIONAL_SOURCE_ID]
            national_path = root / record["path"]
            national_path.write_bytes(national_path.read_bytes() + b"tampered")
            record["size_bytes"] = national_path.stat().st_size
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "archive checksum changed"):
                load_rsa_series(root)

    def test_prepare_data_publishes_rsa_schema_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bronze = root / "bronze"
            archived_rsa_sources(bronze)
            frame = prepare_data(
                raw_root=bronze,
                fallback_root=root / "fallback",
                output_root=root / "gold",
                silver_root=root / "silver",
                legacy_output_root=root / "processed",
                require_rsa=True,
            )
            metadata = json.loads((root / "gold" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(set(frame["indicator_id"]), {
            "rsa_covered_population_count", "rsa_recipient_profile_share"
        })
        self.assertTrue({"profile_dimension", "reference_date", "license"}.issubset(frame.columns))
        self.assertEqual(metadata["schema"], "common-observation-v4")


if __name__ == "__main__":
    unittest.main()
