"""Enforce the normalized RSA observation contract."""

import tempfile
import unittest
from pathlib import Path

import pandas as pd
from test_rsa_pipeline import archived_rsa_sources

from france_dashboard.quality import validate_observations
from france_dashboard.rsa_pipeline import load_rsa_series


class RsaQualityTests(unittest.TestCase):
    @staticmethod
    def _frame():
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archived_rsa_sources(root)
            return pd.DataFrame(load_rsa_series(root))

    def test_accepts_complete_post_break_count_and_profile_series(self):
        validate_observations(self._frame())

    def test_accepts_complete_trajectory_series(self):
        frame = self._frame()
        trajectory_ids = {
            "rsa_minima_presence_years_10y_mean",
            "rsa_minima_continuous_seniority_10y_mean",
            "rsa_exit_share_1y",
        }
        self.assertEqual(set(frame[frame["source_id"].eq("drees_rsa_eniacrams_trajectories")]["indicator_id"]), trajectory_ids)
        validate_observations(frame)

    def test_rejects_trajectory_semantic_substitution(self):
        mutations = (
            ("age_group", "all"),
            ("source_series_id", "sor01"),
            ("source_maturity", "invalid"),
            ("window_start", "2015-12-31"),
            ("reference_type", "stock_31_december"),
            ("value", 11),
        )
        for column, value in mutations:
            frame = self._frame()
            row = frame.index[
                frame["indicator_id"].eq("rsa_minima_presence_years_10y_mean")
            ][0]
            frame.loc[row, column] = value
            with self.subTest(column=column), self.assertRaises(ValueError):
                validate_observations(frame)

    def test_rejects_incompatible_scope_and_lineage(self):
        mutations = (
            ("geography_id", "DE"),
            ("comparison_group", "international"),
            ("comparability", "limited"),
            ("reference_type", "annual"),
            ("reference_date", "2024-01-01"),
            ("license", ""),
            ("status", "estimated"),
        )
        for column, value in mutations:
            frame = self._frame()
            frame.loc[frame.index[0], column] = value
            with self.subTest(column=column), self.assertRaises(ValueError):
                validate_observations(frame)

    def test_rejects_count_semantic_substitution(self):
        mutations = (
            ("source_id", "drees_rsa_profiles"),
            ("unit", "allocataires"),
            ("measure_type", "percentage"),
            ("population_group", "Allocataires du RSA"),
            ("count", 1),
            ("denominator_value", 100),
            ("profile_dimension", "sex"),
        )
        for column, value in mutations:
            frame = self._frame()
            row = frame.index[frame["indicator_id"].eq("rsa_covered_population_count")][0]
            frame.loc[row, column] = value
            with self.subTest(column=column), self.assertRaises(ValueError):
                validate_observations(frame)

    def test_rejects_profile_semantic_substitution(self):
        mutations = (
            ("source_id", "drees_rsa_national"),
            ("unit", "% de la population"),
            ("measure_type", "count"),
            ("denominator", "Population totale"),
            ("denominator_value", None),
            ("profile_dimension", "reason"),
            ("category", ""),
            ("value", 101),
        )
        for column, value in mutations:
            frame = self._frame()
            row = frame.index[frame["indicator_id"].eq("rsa_recipient_profile_share")][0]
            frame.loc[row, column] = value
            with self.subTest(column=column), self.assertRaises(ValueError):
                validate_observations(frame)

    def test_rejects_incomplete_or_inconsistent_profile_distribution(self):
        frame = self._frame()
        profile = frame[frame["indicator_id"].eq("rsa_recipient_profile_share")]
        row = int(profile.index[0])
        with self.assertRaises(ValueError):
            validate_observations(frame.drop(index=row))

        frame = self._frame()
        row = frame.index[frame["indicator_id"].eq("rsa_recipient_profile_share")][0]
        frame.loc[row, "value"] = float(frame.loc[row, "value"]) + 0.5
        with self.assertRaises(ValueError):
            validate_observations(frame)

    def test_rejects_period_or_break_mismatch(self):
        mutations = (
            ("period", "2016"),
            ("break_id", ""),
        )
        for column, value in mutations:
            frame = self._frame()
            row = frame.index[
                frame["period"].eq("2017")
                & frame["indicator_id"].eq("rsa_covered_population_count")
            ][0]
            frame.loc[row, column] = value
            with self.subTest(column=column), self.assertRaises(ValueError):
                validate_observations(frame)


if __name__ == "__main__":
    unittest.main()
