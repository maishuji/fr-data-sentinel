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
                        }
                    }
                ),
                encoding="utf-8",
            )

            result = load_ilostat_series(raw_root)[0]

            self.assertEqual(len(result), 2)
            self.assertEqual(set(result["geography_id"]), {"FR", "TW"})
            taiwan = result[result["geography_id"].eq("TW")].iloc[0]
            self.assertEqual(taiwan["geography_name"], "Taiwan (ROC)")
            self.assertEqual(taiwan["status"], "published; status=P")
            self.assertIn("Taiwan labour force survey", taiwan["notes"])
            self.assertEqual(
                result.loc[result["indicator_id"].eq("international_unemployment_rate"), "value"].iloc[0],
                7.5,
            )


if __name__ == "__main__":
    unittest.main()
