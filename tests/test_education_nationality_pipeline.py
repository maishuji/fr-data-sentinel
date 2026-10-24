"""Tests for weighted Insee school-age nationality proxies."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from france_dashboard.education_nationality_pipeline import (
    SOURCE_ID,
    aggregate_education_nationality,
    load_education_nationality_series,
)


class EducationNationalityTests(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame(
            [
                {"INATC": 2, "ETUD": 1, "AGEREV": 7, "IPONDI": 2.0, "REGION": 11},
                {"INATC": 1, "ETUD": 1, "AGEREV": 9, "IPONDI": 3.0, "REGION": 11},
                {"INATC": 2, "ETUD": 1, "AGEREV": 12, "IPONDI": 1.0, "REGION": 11},
                {"INATC": 1, "ETUD": 1, "AGEREV": 14, "IPONDI": 3.0, "REGION": 11},
                {"INATC": 2, "ETUD": 2, "AGEREV": 8, "IPONDI": 100.0, "REGION": 11},
                {"INATC": 2, "ETUD": 1, "AGEREV": 15, "IPONDI": 100.0, "REGION": 11},
            ]
        )

    def test_calculates_weighted_primary_and_college_age_shares(self):
        result = aggregate_education_nationality(self.frame)
        primary = result[
            result["indicator_id"].eq("education_primary_age_foreign_share")
            & result["geography_id"].eq("FR")
        ].iloc[0]
        college = result[
            result["indicator_id"].eq("education_lower_secondary_age_foreign_share")
            & result["geography_id"].eq("FR")
        ].iloc[0]
        self.assertAlmostEqual(primary["value"], 40.0)
        self.assertAlmostEqual(primary["count"], 2.0)
        self.assertAlmostEqual(primary["denominator_value"], 5.0)
        self.assertAlmostEqual(college["value"], 25.0)
        self.assertIn("REG-11", set(result["geography_id"]))

    def test_keeps_enrolled_children_with_unknown_nationality_in_denominator(self):
        with_unknown = pd.concat(
            [self.frame, pd.DataFrame([{
                "INATC": pd.NA, "ETUD": 1, "AGEREV": 8, "IPONDI": 2.0,
                "REGION": 11,
            }])],
            ignore_index=True,
        )
        result = aggregate_education_nationality(with_unknown)
        primary = result[
            result["indicator_id"].eq("education_primary_age_foreign_share")
            & result["geography_id"].eq("FR")
        ].iloc[0]
        self.assertEqual(primary["denominator_value"], 7.0)
        self.assertAlmostEqual(primary["value"], 200 / 7)

    def test_preserves_string_region_codes(self):
        with_codes = self.frame.copy()
        with_codes["REGION"] = ["11", "11", "11", "11", "11", "11"]
        result = aggregate_education_nationality(with_codes)
        self.assertIn("REG-11", set(result["geography_id"]))

    def test_rejects_unexpected_nationality_and_negative_weight(self):
        invalid_nationality = self.frame.copy()
        invalid_nationality.loc[0, "INATC"] = 3
        with self.assertRaisesRegex(ValueError, "INATC modality"):
            aggregate_education_nationality(invalid_nationality)
        negative_weight = self.frame.copy()
        negative_weight.loc[0, "IPONDI"] = -1
        with self.assertRaisesRegex(ValueError, "must not be negative"):
            aggregate_education_nationality(negative_weight)

    def test_reads_only_projected_columns_and_keeps_aggregates(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "census.parquet"
            source.write_bytes(b"fixture")
            (root / "manifest.json").write_text(
                json.dumps({"sources": {SOURCE_ID: {
                    "path": "census.parquet",
                    "source_release": "RP 2021 test",
                    "retrieved_at": "2026-10-24T00:00:00+00:00",
                }}}),
                encoding="utf-8",
            )
            with patch(
                "france_dashboard.education_nationality_pipeline.pd.read_parquet",
                return_value=self.frame,
            ) as read_parquet:
                result = load_education_nationality_series(root)
            self.assertEqual(len(result), 1)
            self.assertIn("REG-11", set(result[0]["geography_id"]))
            self.assertNotIn("INATC", result[0].columns)
            self.assertEqual(result[0]["source_release"].iloc[0], "RP 2021 test")
            read_parquet.assert_called_once()
            self.assertEqual(read_parquet.call_args.kwargs["columns"], ["AGEREV", "ETUD", "INATC", "IPONDI", "REGION"])


if __name__ == "__main__":
    unittest.main()
