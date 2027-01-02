"""Integrity and offline loading checks for the committed demo sample."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

import app as dashboard
from scripts.build_demo_fixture import EXCLUDED, REDISTRIBUTABLE, build_demo_fixture, select_demo_rows

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo" / "gold"
# Raised from 2.5 MB for the housing aggregates (housing PRD, M5); keep the demo small.
MAX_FIXTURE_BYTES = 3_000_000

# Runs in a fresh interpreter because app.py loads its data at import time.
LOADING_PROBE = """
import json, sys
sys.path.insert(0, sys.argv[1])
import app
data = app.DATA
points = {
    "economy": app.update_economy_chart("real_gdp_per_capita")[0],
    "migration": app.update_migration_chart("first_residence_titles")[0],
    "crime": app.update_crime_chart("Homicides", "FR", "rate")[0],
    "crime_nationality": app.update_crime_nationality_chart("share", "all", "Homicides")[0],
    "education": app.update_education_nationality("education_primary_age_foreign_share")[0],
    "filosofi": app.update_filosofi_view("filosofi_poverty_rate", "REG")[0],
    "surveys": app.update_survey_chart("survey_consumer_confidence")[0],
    "social_assistance": app.build_rsa_covered_figure(data, app.INDICATORS, app.COLORS),
    "comparison": app.update_comparison_chart("real_gdp_per_capita", "employment_rate", "Homicides", "FR", "rate")[0],
    "international": app.update_international_view("international_unemployment_rate", ["FR", "DE"], None)[0],
    "housing_ranking": app.update_housing_prices("house", "median", "2025", "DEP")[1],
    "housing_tax": app.update_housing_tax("FR")[0],
    "housing_comparison": app.housing_page.build_comparison_figure(data),
    "sector_bars": app.sectors_page.build_sector_bars(data),
    "car_index": app.sectors_page.build_car_index_figure(data),
}
print(json.dumps({
    "rows": len(data),
    "metadata": app.DATASET_METADATA,
    "layout_labelled": "ÉCHANTILLON DE DÉMONSTRATION" in str(app.app.layout),
    "traces": {name: len(figure.data) for name, figure in points.items()},
}))
"""


def load_app(data_dir: Path, working_dir: Path) -> dict:
    environment = {**os.environ, "FRANCE_DASHBOARD_DATA_DIR": str(data_dir), "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run(
        [sys.executable, "-c", LOADING_PROBE, str(ROOT)],
        cwd=working_dir, env=environment, capture_output=True, encoding="utf-8", check=False,
    )
    if result.returncode:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout.splitlines()[-1])


class DemoFixtureIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.content = (DEMO / "indicators.csv").read_bytes()
        cls.manifest = json.loads((DEMO / "manifest.json").read_text(encoding="utf-8"))
        cls.frame = pd.read_csv(DEMO / "indicators.csv", dtype=str, keep_default_na=False)

    def test_manifest_matches_committed_bytes(self):
        digest = hashlib.sha256(self.content).hexdigest()
        self.assertEqual(self.manifest["sha256"], digest)
        self.assertEqual(self.manifest["dataset_version"], digest[:16])
        self.assertEqual(self.manifest["rows"], len(self.frame))
        self.assertEqual(self.manifest["indicators"], self.frame["indicator_id"].nunique())
        self.assertLess(len(self.content), MAX_FIXTURE_BYTES)

    def test_only_redistributable_sources_are_committed_with_their_terms(self):
        sources = set(self.frame["source_id"])
        self.assertLessEqual(sources, set(REDISTRIBUTABLE))
        self.assertFalse(sources & set(EXCLUDED))
        self.assertEqual(sources, set(self.manifest["sources"]))
        for terms in self.manifest["sources"].values():
            self.assertTrue(terms["publisher"] and terms["license"])
            self.assertTrue(terms["license_url"].startswith("https://"))

    def test_housing_rows_are_aggregates_only(self):
        housing = self.frame[self.frame["source_id"].isin(["dgfip_dvf", "dgfip_rei"])]
        self.assertFalse(housing.empty)
        national = housing["geography_id"].isin(["FR", "FRANCE-DVF"])
        detail = housing["geography_id"].str.match(r"(DEP|REG)-(?:[0-9]{2,3}|2[AB])$")
        self.assertTrue((national | detail).all())
        self.assertTrue(housing.loc[detail, "period"].eq("2025").all())
        prices = housing[housing["source_id"].eq("dgfip_dvf") & housing["value"].ne("")]
        self.assertTrue(pd.to_numeric(prices["count"]).ge(30).all())

    def test_every_row_keeps_its_provenance(self):
        for column in ("source_id", "source_release", "retrieved_at", "status", "unit"):
            self.assertFalse(self.frame[column].str.strip().eq("").any(), column)

    def test_fixture_is_not_git_ignored(self):
        if not (ROOT / ".git").exists():
            self.skipTest("not a Git checkout")
        for name in ("indicators.csv", "manifest.json"):
            result = subprocess.run(
                ["git", "check-ignore", "--no-index", "-q", f"demo/gold/{name}"], cwd=ROOT, check=False,
            )
            self.assertEqual(result.returncode, 1, name)


class DemoBuilderTests(unittest.TestCase):
    def test_selection_drops_unreviewed_sources_and_keeps_values_verbatim(self):
        gold = pd.DataFrame({
            "source_id": ["eurostat_gov_debt", "imf_weo", "unknown_source", "ilostat", "eurostat_demography"],
            "geography_id": ["FR", "FR", "FR", "FR", "GB"],
            "period": ["2020", "2020", "2020", "2010", "2020"],
            "value": ["114.60", "1", "2", "3", "4"],
        })
        self.assertEqual(select_demo_rows(gold)["value"].tolist(), ["114.60"])

    def test_housing_keeps_aggregates_only(self):
        gold = pd.DataFrame({
            "source_id": ["dgfip_dvf"] * 5 + ["dgfip_rei"] * 2,
            "geography_id": ["FRANCE-DVF", "DEP-2A", "DEP-75", "REG-11", "COM-75056", "FR", "DEP-974"],
            "period": ["2022", "2025", "2024", "2025", "2025", "2023", "2025"],
            "value": ["1", "2", "3", "4", "5", "6", "7"],
        })
        self.assertEqual(select_demo_rows(gold)["value"].tolist(), ["1", "2", "4", "6", "7"])

    def test_sector_series_keep_1995_and_the_last_decade(self):
        gold = pd.DataFrame({
            "source_id": ["eurostat_sector_value_added"] * 3 + ["eurostat_car_employment", "eurostat_car_production_index",
                                                                 "eurostat_car_production_index"],
            "geography_id": ["FR"] * 6,
            "period": ["1995", "2005", "2015", "2024", "2022-12", "2023-01"],
            "value": ["1", "2", "3", "4", "5", "6"],
        })
        self.assertEqual(select_demo_rows(gold)["value"].tolist(), ["1", "3", "4", "6"])

    def test_rebuilding_from_the_sample_is_reproducible(self):
        with tempfile.TemporaryDirectory() as temporary:
            build_demo_fixture(DEMO, Path(temporary))
            self.assertEqual((Path(temporary) / "indicators.csv").read_bytes(), (DEMO / "indicators.csv").read_bytes())

    def test_builder_refuses_to_overwrite_its_input(self):
        with self.assertRaisesRegex(ValueError, "must differ"):
            build_demo_fixture(DEMO, DEMO)


class DemoLoadingTests(unittest.TestCase):
    def test_demo_renders_tabs_and_is_labelled_without_user_data(self):
        with tempfile.TemporaryDirectory() as temporary:
            result = load_app(DEMO, Path(temporary))
        manifest = json.loads((DEMO / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(result["rows"], manifest["rows"])
        self.assertTrue(result["layout_labelled"])
        self.assertIn(manifest["dataset_version"], result["metadata"]["dataset_version"])
        self.assertEqual(manifest["parent_dataset_version"], result["metadata"]["demo_parent_version"])
        for name, traces in result["traces"].items():
            self.assertGreater(traces, 0, name)

    def test_explicit_directory_never_falls_back_to_user_data(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            legacy = root / "legacy.csv"
            legacy.write_bytes((DEMO / "indicators.csv").read_bytes())
            with (
                patch.object(dashboard, "GOLD_DATA_PATH", root / "missing.csv"),
                patch.object(dashboard, "LEGACY_DATA_PATH", legacy),
            ):
                with patch.object(dashboard, "DATA_DIR_OVERRIDE", str(root)):
                    self.assertTrue(dashboard.load_indicators().empty)
                with patch.object(dashboard, "DATA_DIR_OVERRIDE", ""):
                    self.assertFalse(dashboard.load_indicators().empty)

    def test_regular_manifest_is_not_labelled_as_demo(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "manifest.json").write_text('{"dataset_version": "abc", "built_at": "now"}', encoding="utf-8")
            with patch.object(dashboard, "GOLD_DATA_PATH", root / "indicators.csv"):
                self.assertEqual(dashboard.load_dataset_metadata(), {"dataset_version": "abc", "built_at": "now"})


if __name__ == "__main__":
    unittest.main()
