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

    def test_loads_wdi_sector_shares_and_taiwan_national_sector_shares(self):
        with tempfile.TemporaryDirectory() as temporary:
            raw_root = Path(temporary) / "bronze"
            for source_id, indicator_id, value in (
                ("wdi_sector_agriculture", "NV.AGR.TOTL.ZS", 2.0),
                ("wdi_sector_industry", "NV.IND.TOTL.ZS", 25.0),
                ("wdi_sector_services", "NV.SRV.TOTL.ZS", 65.0),
            ):
                source_dir = raw_root / source_id
                source_dir.mkdir(parents=True)
                document = [
                    {"page": 1, "pages": 1, "total": 2, "sourceid": "2", "lastupdated": "2026-10-08"},
                    [
                        {"countryiso3code": "FRA", "indicator": {"id": indicator_id}, "date": "2024", "value": value},
                        {"countryiso3code": "DEU", "indicator": {"id": indicator_id}, "date": "2024", "value": value + 1},
                    ],
                ]
                (source_dir / "series.json").write_text(json.dumps(document), encoding="utf-8")

            taiwan_dir = raw_root / "taiwan_dgbas_sector_shares"
            taiwan_dir.mkdir(parents=True)
            pd.DataFrame(
                [
                    ["title"],
                    ["unit"],
                    ["Year", "Total", "Agriculture", "Industry", "x", "x", "x", "Services"],
                    [2024, 100, 1.46, 40.40, 0, 0, 0, 58.14],
                    [2025, 100, 1.44, 43.45, 0, 0, 0, 55.10],
                ]
            ).to_excel(taiwan_dir / "shares.xlsx", sheet_name="P16", header=False, index=False)
            (raw_root / "manifest.json").write_text(
                json.dumps(
                    {
                        "sources": {
                            source_id: {"path": f"{source_id}/series.json", "retrieved_at": "2026-10-12"}
                            for source_id in ("wdi_sector_agriculture", "wdi_sector_industry", "wdi_sector_services")
                        } | {
                            "taiwan_dgbas_sector_shares": {
                                "path": "taiwan_dgbas_sector_shares/shares.xlsx",
                                "source_release": "National Accounts Yearbook, August 2026",
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )

            result = load_international_series(raw_root)[0]
            wdi = result[result["source_id"].eq("world_bank_wdi")]
            self.assertEqual(len(wdi), 6)
            self.assertEqual(set(wdi["geography_id"]), {"FR", "DE"})
            taiwan = result[result["geography_id"].eq("TW")]
            self.assertEqual(len(taiwan), 6)
            self.assertEqual(set(taiwan["source_id"]), {"taiwan_dgbas_sector_shares"})
            self.assertIn("statistical discrepancy", taiwan.iloc[0]["notes"])
            self.assertEqual(taiwan[taiwan["period"].eq("2025") & taiwan["indicator_id"].eq("international_industry_value_added_gdp")].iloc[0]["value"], 43.45)
