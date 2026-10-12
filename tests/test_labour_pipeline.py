import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from france_dashboard.labour_pipeline import load_ilostat_series


class LabourPipelineTests(unittest.TestCase):
    def test_loads_19th_icls_total_age_rows_and_filters_other_dimensions(self):
        with tempfile.TemporaryDirectory() as temporary:
            raw_root = Path(temporary) / "bronze"
            unemployment_dir = raw_root / "ilostat_unemployment"
            employment_dir = raw_root / "ilostat_employment"
            unemployment_dir.mkdir(parents=True)
            employment_dir.mkdir(parents=True)
            pd.DataFrame(
                [
                    {
                        "REF_AREA": "FRA",
                        "FREQ": "A",
                        "MEASURE": "UNE_5EAP_RT",
                        "SEX": "SEX_T",
                        "AGE": "AGE_YTHADULT_YGE15",
                        "TIME_PERIOD": "2023",
                        "OBS_VALUE": "7.5",
                        "OBS_STATUS": "",
                        "SOURCE": "French labour force survey",
                    },
                    {
                        "REF_AREA": "TWN",
                        "FREQ": "A",
                        "MEASURE": "UNE_5EAP_RT",
                        "SEX": "SEX_T",
                        "AGE": "AGE_YTHADULT_YGE15",
                        "TIME_PERIOD": "2021",
                        "OBS_VALUE": "9.9",
                        "OBS_STATUS": "",
                        "SOURCE": "stale ILOSTAT row",
                    },
                    {
                        "REF_AREA": "FRA",
                        "FREQ": "A",
                        "MEASURE": "UNE_5EAP_RT",
                        "SEX": "SEX_F",
                        "AGE": "AGE_YTHADULT_YGE15",
                        "TIME_PERIOD": "2023",
                        "OBS_VALUE": "7.8",
                        "OBS_STATUS": "",
                        "SOURCE": "French labour force survey",
                    },
                ]
            ).to_csv(unemployment_dir / "unemployment.csv", index=False)
            pd.DataFrame(
                [
                    {
                        "REF_AREA": "TWN",
                        "FREQ": "A",
                        "MEASURE": "EMP_5WAP_RT",
                        "SEX": "SEX_T",
                        "AGE": "AGE_YTHADULT_YGE15",
                        "TIME_PERIOD": "2023",
                        "OBS_VALUE": "65.4",
                        "OBS_STATUS": "P",
                        "SOURCE": "Taiwan labour force survey",
                    }
                ]
            ).to_csv(employment_dir / "employment.csv", index=False)
            taiwan_dir = raw_root / "taiwan_dgbas_unemployment"
            taiwan_dir.mkdir()
            (taiwan_dir / "unemployment.json").write_text(
                json.dumps(
                    {
                        "funid": "A040107010",
                        "name": "人力資源主要指標",
                        "colh": [["失業率(%)"], ["合計"], []],
                        "orgdata": [[3.85, 3.95, 3.67, 3.48, 3.38, 3.35]],
                        "row": [[f"{year}年", ""] for year in range(109, 115)],
                        "cycle": 4,
                    }
                ),
                encoding="utf-8",
            )
            (raw_root / "manifest.json").write_text(
                json.dumps(
                    {
                        "sources": {
                            "ilostat_unemployment": {
                                "path": "ilostat_unemployment/unemployment.csv",
                                "source_release": "2026-09; 19th ICLS",
                                "retrieved_at": "2026-09-29T00:00:00+00:00",
                            },
                            "ilostat_employment": {
                                "path": "ilostat_employment/employment.csv",
                                "source_release": "2026-09; 19th ICLS",
                                "retrieved_at": "2026-09-29T00:00:00+00:00",
                            },
                            "taiwan_dgbas_unemployment": {
                                "path": "taiwan_dgbas_unemployment/unemployment.json",
                                "source_release": "annual table through 2025",
                                "retrieved_at": "2026-10-12T00:00:00+00:00",
                            },
                        }
                    }
                ),
                encoding="utf-8",
            )

            result = load_ilostat_series(raw_root)[0]

            self.assertEqual(len(result), 7)
            self.assertEqual(set(result["geography_id"]), {"FR", "TW"})
            taiwan_employment = result[result["indicator_id"].eq("international_employment_rate")].iloc[0]
            self.assertEqual(taiwan_employment["geography_name"], "Taiwan (ROC)")
            self.assertEqual(taiwan_employment["status"], "published; status=P")
            self.assertIn("Taiwan labour force survey", taiwan_employment["notes"])
            unemployment = result[result["indicator_id"].eq("international_unemployment_rate")]
            self.assertEqual(unemployment.loc[unemployment["geography_id"].eq("FR"), "value"].iloc[0], 7.5)
            taiwan = unemployment[unemployment["geography_id"].eq("TW")]
            self.assertEqual(list(taiwan["period"]), ["2021", "2022", "2023", "2024", "2025"])
            self.assertEqual(list(taiwan["value"]), [3.95, 3.67, 3.48, 3.38, 3.35])
            self.assertEqual(taiwan.iloc[0]["break_id"], "taiwan_dgbas_2021")
            self.assertTrue(taiwan.iloc[1:]["break_id"].eq("").all())
            self.assertTrue(taiwan["source_id"].eq("taiwan_dgbas_unemployment").all())
            self.assertIn("population civile", taiwan.iloc[0]["notes"])
            self.assertIn("19e CIST", taiwan.iloc[0]["notes"])


if __name__ == "__main__":
    unittest.main()
