import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from france_dashboard.international_pipeline import load_international_series


class InternationalPipelineTests(unittest.TestCase):
    def test_loads_weo_country_rows_and_preserves_source_scope(self):
        with tempfile.TemporaryDirectory() as temporary:
            raw_root = Path(temporary) / "bronze"
            source_dir = raw_root / "imf_weo"
            source_dir.mkdir(parents=True)
            source_path = source_dir / "weo.xlsx"
            table = pd.DataFrame(
                [
                    {
                        "COUNTRY.ID": "FRA",
                        "COUNTRY": "France",
                        "INDICATOR.ID": "PPPPC",
                        "LATEST_ACTUAL_ANNUAL_DATA": "2025",
                        "2024": 48000,
                        "2025": 49000,
                        "2026": 50000,
                    },
                    {
                        "COUNTRY.ID": "TWN",
                        "COUNTRY": "Taiwan Province of China",
                        "INDICATOR.ID": "PPPPC",
                        "LATEST_ACTUAL_ANNUAL_DATA": "2025",
                        "2024": 38000,
                        "2025": 37000,
                        "2026": 36000,
                    },
                    {
                        "COUNTRY.ID": "CHN",
                        "COUNTRY": "China, People's Republic of",
                        "INDICATOR.ID": "GGXWDG_NGDP",
                        "LATEST_ACTUAL_ANNUAL_DATA": "2024",
                        "2024": 80.0,
                        "2025": 82.0,
                    },
                    {
                        "COUNTRY.ID": "B-S-J-Z",
                        "COUNTRY": "B-S-J-Z (China)",
                        "INDICATOR.ID": "PPPPC",
                        "LATEST_ACTUAL_ANNUAL_DATA": "2025",
                        "2025": 60000,
                    },
                ]
            )
            with pd.ExcelWriter(source_path, engine="openpyxl") as writer:
                table.to_excel(writer, sheet_name="Countries", index=False)
            (raw_root / "manifest.json").write_text(
                json.dumps(
                    {
                        "sources": {
                            "imf_weo": {
                                "path": "imf_weo/weo.xlsx",
                                "source_release": "2026-04",
                                "retrieved_at": "2026-09-29T00:00:00+00:00",
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )

            result = load_international_series(raw_root)[0]

            self.assertEqual(set(result["geography_id"]), {"FR", "TW", "CN"})
            taiwan = result[result["geography_id"].eq("TW")]
            self.assertEqual(set(taiwan["geography_name"]), {"Taiwan (ROC)"})
            self.assertEqual(set(taiwan["source_entity"]), {"Taiwan Province of China"})
            self.assertEqual(taiwan[taiwan["period"].eq("2026")].iloc[0]["status"], "projection or estimate")
            self.assertNotIn("B-S-J-Z", set(result["source_entity"]))
