# pylint: disable=too-few-public-methods

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZIP_DEFLATED, ZipFile

import pandas as pd

from france_dashboard.education_pipeline import load_pisa_series, load_uis_series


class _FakePage:
    def __init__(self, text: str):
        self._text = text

    def extract_text(self):
        return self._text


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
                "China (PRC)",
            )
            self.assertEqual(
                result.loc[result["geography_id"].eq("FR"), "status"].iloc[0],
                "published; qualifier=E",
            )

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
                "China (PRC) — B-S-J-Z (selected jurisdictions)",
            )


if __name__ == "__main__":
    unittest.main()
