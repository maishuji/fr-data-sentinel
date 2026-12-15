"""Offline tests for the national homicide rate and its population denominator."""
import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd
from test_rsa_fetch import population_xml

from france_dashboard.catalog import INDICATOR_ORDER_BY_AREA, REGIONS
from france_dashboard.pipeline import load_homicide_rate
from france_dashboard.quality import validate_context_observations, validate_observations


class HomicideRateTests(unittest.TestCase):
    @staticmethod
    def safety(missing_region=None):
        rows = []
        for year in ("2017", "2018", "2019"):
            for region in [*REGIONS, "FR"]:
                if (year, region) == ("2019", missing_region):
                    continue
                rows.append({
                    "period": year, "geography_id": region, "category": "Homicides", "count_unit": "Victime",
                    "count": 680 if region == "FR" else 10, "source_id": "ssmsi_regional_2025",
                    "source_release": "fixture", "retrieved_at": "2026-01-01",
                })
        return pd.DataFrame(rows)

    def rate(self, safety, population=None):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "population.xml").write_bytes(population or population_xml())
            (root / "manifest.json").write_text(json.dumps({"sources": {"insee_population_monthly_rsa": {
                "path": "population.xml", "retrieved_at": "2026-01-02",
            }}}), encoding="utf-8")
            return load_homicide_rate(safety, root)[0]

    def test_uses_same_year_national_population_and_skips_years_without_it(self):
        frame = self.rate(self.safety())
        self.assertEqual(frame["period"].tolist(), ["2018", "2019"])
        self.assertAlmostEqual(frame["value"].iloc[0], 1.0)
        self.assertEqual(frame["denominator_reference_date"].tolist(), ["2018-01-01", "2019-01-01"])
        self.assertEqual(frame["denominator_source_release"].iloc[0], "2026-01-15")
        self.assertEqual(frame["status"].tolist(), ["published", "published"])
        validate_observations(frame)
        validate_context_observations(frame)

    def test_year_with_an_incomplete_region_set_is_not_published(self):
        self.assertEqual(self.rate(self.safety(missing_region="06"))["period"].tolist(), ["2018"])

    def test_provisional_population_makes_the_rate_provisional(self):
        content = population_xml().replace(
            b'"2019-01" OBS_VALUE="68001" OBS_STATUS="A"', b'"2019-01" OBS_VALUE="68001" OBS_STATUS="P"'
        )
        frame = self.rate(self.safety(), content)
        self.assertEqual(frame["status"].tolist(), ["published", "provisoire"])
        self.assertEqual(frame["denominator_status"].iloc[1], "provisoire")

    def test_no_population_archive_means_no_rate(self):
        with tempfile.TemporaryDirectory() as temporary:
            self.assertEqual(load_homicide_rate(self.safety(), Path(temporary)), [])

    def test_contract_rejects_a_rate_that_does_not_match_its_count(self):
        frame = self.rate(self.safety())
        frame.loc[0, "value"] = 1.5
        with self.assertRaisesRegex(ValueError, "Homicide rate"):
            validate_context_observations(frame)

    def test_indicator_is_listed_under_safety(self):
        self.assertIn("homicide_victims_rate", INDICATOR_ORDER_BY_AREA["Sécurité"])


if __name__ == "__main__":
    unittest.main()
