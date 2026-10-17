"""Guard the explicitly bounded DREES pilot against workbook revisions."""

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import openpyxl
import pandas as pd

from france_dashboard.drees_pipeline import extract_drees_percentages, load_drees_series
from france_dashboard.fetch import fetch_all
from france_dashboard.quality import validate_observations


QUESTIONS = (
    ("IN02", "Globalement, depuis 5 ans, diriez-vous que les inégalités en France", "Ont plutôt augmenté"),
    ("IN03", "À l'avenir, pensez-vous que les inégalités en France", "Vont plutôt augmenter"),
    ("PE01", "Selon vous, depuis 5 ans, la pauvreté et l'exclusion en France", "Ont augmenté"),
    ("PE02", "Et à l'avenir, pensez-vous que la pauvreté et l'exclusion en France", "Vont plutôt augmenter"),
)


def workbook_bytes(question_override=None, response_override=None):
    book = openpyxl.Workbook()
    summary = book.active
    summary.title = "SOMMAIRE"
    book.create_sheet("unrelated")
    for index, (code, wording, response) in enumerate(QUESTIONS, start=1):
        title = f"{code}. {wording}..."
        if code == question_override:
            title = f"{code}. Autre question..."
        sheet = book.create_sheet(str(index + 10))
        summary.append([sheet.title, title])
        sheet["B9"] = title
        sheet["C8"], sheet["E8"], sheet["G8"] = "2025", "2024", "2023"
        sheet["B10"] = "Base brute"
        sheet["C10"], sheet["E10"] = 4002, 4002
        sheet["B11"] = "Autre réponse"
        sheet["B12"] = "Autre modalité" if code == response_override else response
        sheet["C12"], sheet["D12"] = 3221.61, 80.5
        sheet["E12"], sheet["F12"] = 3181.59, 79.5
        sheet["G12"], sheet["H12"] = 3200, 77.0
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


class DreesPipelineTests(unittest.TestCase):
    def test_only_recent_weighted_percentages_are_selected_by_code_not_sheet_number(self):
        rows = extract_drees_percentages(workbook_bytes())
        self.assertEqual(len(rows), 8)
        self.assertEqual({row["period"] for row in rows}, {"2024", "2025"})
        self.assertEqual({row["value"] for row in rows}, {79.5, 80.5})
        self.assertEqual({row["sample_size"] for row in rows}, {4002})

    def test_rejects_changed_question_or_modalities(self):
        for content in (workbook_bytes(question_override="IN02"), workbook_bytes(response_override="PE01")):
            with self.subTest(content=content[:20]), self.assertRaises(ValueError):
                extract_drees_percentages(content)

    def test_rejects_missing_year_and_invalid_percentage(self):
        for mutate in (lambda s: setattr(s["E8"], "value", "2023"),
                       lambda s: setattr(s["D12"], "value", 3500)):
            book = openpyxl.load_workbook(io.BytesIO(workbook_bytes()))
            mutate(book["11"])
            output = io.BytesIO()
            book.save(output)
            with self.assertRaises(ValueError):
                extract_drees_percentages(output.getvalue())

    def test_fetch_archives_only_valid_aggregate_without_overwriting_on_failure(self):
        with tempfile.TemporaryDirectory() as directory, patch("requests.Session.get") as get:
            root = Path(directory)
            get.return_value.status_code = 200
            get.return_value.raise_for_status.return_value = None
            get.return_value.headers = {"content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}
            get.return_value.url = "https://example.test/drees.xlsx"
            get.return_value.content = workbook_bytes()
            self.assertEqual(fetch_all(root, source_ids=["drees_barometer"]), (1, 0))
            first = json.loads((root / "manifest.json").read_text())["sources"]["drees_barometer"]
            self.assertTrue(first["sha256"])
            self.assertTrue((root / first["path"]).is_file())
            for content in (b"<html>bad response</html>", workbook_bytes(question_override="IN02")):
                get.return_value.content = content
                self.assertEqual(fetch_all(root, refresh=True, source_ids=["drees_barometer"]), (0, 1))
                self.assertEqual(json.loads((root / "manifest.json").read_text())["sources"]["drees_barometer"], first)

    def test_loads_only_archived_aggregate_with_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "drees_barometer").mkdir()
            (root / "drees_barometer" / "2025.xlsx").write_bytes(workbook_bytes())
            (root / "manifest.json").write_text(json.dumps({"sources": {"drees_barometer": {
                "path": "drees_barometer/2025.xlsx", "source_release": "2025",
                "retrieved_at": "2026-10-17T00:00:00+00:00",
            }}}))
            rows = load_drees_series(root)
        self.assertEqual(len(rows), 8)
        self.assertEqual({row["survey_id"] for row in rows}, {"drees_barometer"})
        self.assertEqual({row["response_basis"] for row in rows}, {"weighted_percentage"})
        self.assertEqual({row["category"] for row in rows}, {
            "Ont plutôt augmenté", "Vont plutôt augmenter", "Ont augmenté"
        })
        self.assertEqual({row["survey_institute"] for row in rows if row["period"] == "2024"}, {""})
        validate_observations(pd.DataFrame(rows))

    def test_quality_rejects_historical_or_cammes_semantics(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "drees_barometer").mkdir()
            (root / "drees_barometer" / "2025.xlsx").write_bytes(workbook_bytes())
            (root / "manifest.json").write_text(json.dumps({"sources": {"drees_barometer": {
                "path": "drees_barometer/2025.xlsx"
            }}}))
            for changes in ({"period": "2023"}, {"unit": "solde d’opinion (points)"},
                            {"value": 150}, {"sample_size": 0},
                            {"response_basis": "balance"},
                            {"fieldwork_start": "2025-10-13"}):
                rows = load_drees_series(root)
                rows[0].update(changes)
                with self.subTest(changes=changes), self.assertRaises(ValueError):
                    validate_observations(pd.DataFrame(rows))


if __name__ == "__main__":
    unittest.main()
