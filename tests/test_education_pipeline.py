# pylint: disable=too-few-public-methods

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZIP_DEFLATED, ZipFile

import pandas as pd

from france_dashboard.education_pipeline import load_pisa_series, load_taiwan_moe_completion, load_uis_series


class _FakePage:
    def __init__(self, text: str):
        self._text = text

    def extract_text(self):
        return self._text


class _TaiwanCompletionReader:
    def __init__(self, _path: str):
        self.pages = [_FakePage(
            "中等以下教育完成率 高級中等教育\n"
            "2021年 99.98 99.98 99.99 99.75 99.76 99.74 98.81 98.72 98.91\n"
            "2022年 99.97 99.97 99.97 99.81 99.81 99.81 98.92 98.82 99.02\n"
            "2023年 99.99 99.99 99.99 99.71 99.73 99.70 98.84 98.78 98.90\n"
            "2024年 100.00 100.00 100.00 99.69 99.72 99.67 98.81 98.77 98.86"
        )]


class _FakeReader:
    def __init__(self, _path: str):
        self.pages = [
            _FakePage(
                "Table I.1. Snapshot of performance in science, reading, mathematics "
                "and computational problem-solving\n"
                "B-S-J-Z (China) 597 527 612 560 m m m\n"
                "Chinese Taipei 540 508 546 551 2 -7 -1 35.0 9.1\n"
                "Korea 526 501 522 538 -2 -15 -5 28.1 9.4\n"
                "France 483 456 458 497 -4 -18 -16 9.8 21.3"
            )
        ]


class EducationPipelineTests(unittest.TestCase):
    def test_loads_uis_completion_rates_and_country_labels(self):
        with tempfile.TemporaryDirectory() as temporary:
            raw_root = Path(temporary) / "bronze"
            source_dir = raw_root / "unesco_uis_sdg"
            source_dir.mkdir(parents=True)
            source_path = source_dir / "SDG.zip"
            countries = pd.DataFrame(
                [
                    {"COUNTRY_ID": "FRA", "COUNTRY_NAME_EN": "France"},
                    {"COUNTRY_ID": "CHN", "COUNTRY_NAME_EN": "China"},
                ]
            )
            data = pd.DataFrame(
                [
                    {"INDICATOR_ID": "CR.1", "COUNTRY_ID": "FRA", "YEAR": "2023", "VALUE": "97.4", "QUALIFIER": "E"},
                    {"INDICATOR_ID": "CR.2", "COUNTRY_ID": "CHN", "YEAR": "2022", "VALUE": "95.0", "QUALIFIER": ""},
                    {"INDICATOR_ID": "CR.3", "COUNTRY_ID": "TWN", "YEAR": "2022", "VALUE": "99.0", "QUALIFIER": ""},
                ]
            )
            with ZipFile(source_path, "w", ZIP_DEFLATED) as archive:
                archive.writestr("SDG_COUNTRY.csv", countries.to_csv(index=False))
                archive.writestr("SDG_DATA_NATIONAL.csv", data.to_csv(index=False))
            (raw_root / "manifest.json").write_text(
                json.dumps(
                    {
                        "sources": {
                            "unesco_uis_sdg": {
                                "path": "unesco_uis_sdg/SDG.zip",
                                "source_release": "2026-02",
                                "retrieved_at": "2026-09-29T00:00:00+00:00",
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )

            result = load_uis_series(raw_root)[0]

            self.assertEqual(set(result["geography_id"]), {"FR", "CN"})
            self.assertEqual(
                result.loc[result["geography_id"].eq("CN"), "geography_name"].iloc[0],
                "Chine (RPC)",
            )
            self.assertEqual(
                result.loc[result["geography_id"].eq("FR"), "status"].iloc[0],
                "published; qualifier=E",
            )

    def test_loads_taiwan_moe_upper_secondary_completion_as_national_context(self):
        with tempfile.TemporaryDirectory() as temporary:
            raw_root = Path(temporary) / "bronze"
            source_dir = raw_root / "taiwan_moe_completion"
            source_dir.mkdir(parents=True)
            (source_dir / "report.pdf").write_bytes(b"fixture")
            (raw_root / "manifest.json").write_text(
                json.dumps({"sources": {"taiwan_moe_completion": {
                    "path": "taiwan_moe_completion/report.pdf",
                    "source_release": "2025 SDG 4 indicator analysis",
                    "retrieved_at": "2026-10-12T00:00:00+00:00",
                }}}),
                encoding="utf-8",
            )
            with patch("france_dashboard.education_pipeline.PdfReader", _TaiwanCompletionReader):
                result = load_taiwan_moe_completion(raw_root)[0]
            self.assertEqual(list(result["period"]), ["2021", "2022", "2023", "2024"])
            self.assertEqual(list(result["value"]), [98.81, 98.92, 98.84, 98.81])
            self.assertEqual(set(result["geography_id"]), {"TW"})
            self.assertEqual(result.iloc[0]["source_id"], "taiwan_moe")
            self.assertEqual(result.iloc[0]["break_id"], "taiwan_moe_2021")
            self.assertIn("20–22", result.iloc[0]["denominator"])
            self.assertIn("cohort estimate", result.iloc[0]["notes"])

    def test_loads_pisa_scores_as_assessment_cycle_rows(self):
        with tempfile.TemporaryDirectory() as temporary:
            raw_root = Path(temporary) / "bronze"
            source_dir = raw_root / "oecd_pisa_2025"
            source_dir.mkdir(parents=True)
            source_path = source_dir / "pisa.pdf"
            source_path.write_bytes(b"fixture")
            (raw_root / "manifest.json").write_text(
                json.dumps(
                    {
                        "sources": {
                            "oecd_pisa_2025": {
                                "path": "oecd_pisa_2025/pisa.pdf",
                                "source_release": "2026-09",
                                "retrieved_at": "2026-09-29T00:00:00+00:00",
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )

            with patch("france_dashboard.education_pipeline.PdfReader", _FakeReader):
                result = load_pisa_series(raw_root)[0]

            taiwan_math = result[
                result["geography_id"].eq("TW")
                & result["indicator_id"].eq("pisa_mathematics_score")
            ].iloc[0]
            china_science = result[
                result["geography_id"].eq("CN")
                & result["indicator_id"].eq("pisa_science_score")
            ].iloc[0]
            self.assertEqual(taiwan_math["geography_name"], "Taiwan (ROC)")
            self.assertEqual(taiwan_math["value"], 546.0)
            self.assertEqual(taiwan_math["reference_type"], "assessment_cycle")
            taiwan_baseline = result[(result["geography_id"].eq("TW")) & result["indicator_id"].eq("pisa_baseline_proficiency_share")].iloc[0]
            self.assertEqual(taiwan_baseline["value"], 90.9)
            self.assertEqual(
                china_science["geography_name"],
                "Chine (RPC) — B-S-J-Z (juridictions sélectionnées)",
            )


if __name__ == "__main__":
    unittest.main()
