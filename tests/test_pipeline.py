import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from france_dashboard.analysis import build_comparison_frame
from france_dashboard.catalog import INDICATORS
from france_dashboard.pipeline import (
    _publish_snapshots,
    prepare_data,
    load_insee_population_series,
    load_recorded_safety,
    load_residence_title_series,
    load_safety_nationality_series,
    parse_jsonstat_series,
)
from france_dashboard.quality import validate_observations


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class IndicatorCatalogTests(unittest.TestCase):
    def test_every_indicator_has_the_phase_zero_contract(self):
        required = {
            "scope",
            "measure_type",
            "calculation",
            "denominator",
            "geography",
            "time_coverage",
            "limitations",
        }
        self.assertEqual(len(INDICATORS), 54)
        for indicator_id, indicator in INDICATORS.items():
            with self.subTest(indicator_id=indicator_id):
                self.assertTrue(required.issubset(indicator))
                self.assertIn(indicator["scope"], {"included", "supporting"})
                for field in required:
                    self.assertTrue(str(indicator[field]).strip())

    def test_counts_and_national_context_are_supporting_views(self):
        self.assertEqual(
            {
                indicator_id
                for indicator_id, indicator in INDICATORS.items()
                if indicator["scope"] == "supporting"
            },
            {
                "immigrant_population_count",
                "foreign_population_count",
                "life_expectancy_birth_women",
                "life_expectancy_birth_men",
                "recorded_safety_nationality",
                "rsa_covered_population_count",
                "rsa_recipient_profile_share",
                "rsa_minima_presence_years_10y_mean",
                "rsa_minima_continuous_seniority_10y_mean",
                "rsa_exit_share_1y",
                "addiction_taiwan_current_cigarette_smoking_share",
                "survey_consumer_confidence",
                "survey_price_expectations",
                "survey_unemployment_expectations",
                "survey_drees_inequality_past",
                "survey_drees_inequality_future",
                "survey_drees_poverty_past",
                "survey_drees_poverty_future",
                "housing_house_mean_price",
                "housing_apartment_mean_price",
                "housing_tfpb_average_rate",
                "housing_revaluation_coefficient",
            },
        )


class JsonStatTests(unittest.TestCase):
    def test_extracts_annual_values_and_keeps_status_flags(self):
        document = {
            "id": ["freq", "geo", "time"],
            "size": [1, 1, 3],
            "dimension": {
                "freq": {"category": {"index": {"A": 0}}},
                "geo": {"category": {"index": {"FR": 0}}},
                "time": {"category": {"index": {"2021": 2, "2019": 0, "2020": 1}}},
            },
            "value": {"0": 90.0, "2": 102.5},
            "status": {"2": "p"},
        }
        self.assertEqual(parse_jsonstat_series(document), [("2019", 90.0, ""), ("2021", 102.5, "p")])


class ResidenceTitleTests(unittest.TestCase):
    def test_reads_tab_and_semicolon_tables_and_marks_provisional_year(self):
        with tempfile.TemporaryDirectory() as temporary:
            raw_root = Path(temporary) / "raw"
            first_id = "interior_first_titles_2023"
            stock_id = "interior_valid_titles_2023"
            (raw_root / first_id).mkdir(parents=True)
            (raw_root / stock_id).mkdir(parents=True)
            first_path = raw_root / first_id / "first.csv"
            stock_path = raw_root / stock_id / "stock.csv"
            first_path.write_bytes((PROJECT_ROOT / "tests/fixtures/admission_motif_minimal.csv").read_bytes())
            stock_path.write_bytes((PROJECT_ROOT / "tests/fixtures/stock_valid_titles_minimal.csv").read_bytes())
            (raw_root / "manifest.json").write_text(
                json.dumps(
                    {
                        "sources": {
                            first_id: {"path": f"{first_id}/first.csv", "source_release": "fixture", "retrieved_at": "2026-01-01"},
                            stock_id: {"path": f"{stock_id}/stock.csv", "source_release": "fixture", "retrieved_at": "2026-01-01"},
                        }
                    }
                ),
                encoding="utf-8",
            )

            first, stock = load_residence_title_series(raw_root, Path(temporary) / "fallback")

            self.assertEqual(first["value"].tolist(), [100, 200, 300, 400, 450])
            self.assertEqual(first.iloc[-1]["status"], "provisoire")
            self.assertEqual(stock["value"].tolist(), [953, 965, 977, 988, 999])
            self.assertEqual(stock.iloc[-1]["period"], "2023")

    def test_reads_2025_workbook_totals_as_a_separate_coverage_vintage(self):
        with tempfile.TemporaryDirectory() as temporary:
            raw_root = Path(temporary) / "raw"
            source_id = "interior_titles_2025"
            source_dir = raw_root / source_id
            source_dir.mkdir(parents=True)
            workbook_path = source_dir / "titles.xlsx"
            with pd.ExcelWriter(workbook_path, engine="openpyxl") as writer:
                pd.DataFrame(
                    [[None, None, "2024 (définitif)", "2025 (provisoire)"], ["Total", None, 10, 12]]
                ).to_excel(writer, sheet_name="Primo-délivrances par motif", header=False, index=False)
                pd.DataFrame(
                    [[None, 2024, 2025], [None, "Total", 100], [None, "France métropolitaine", 90]]
                ).to_excel(writer, sheet_name="Stocks", header=False, index=False)
            (raw_root / "manifest.json").write_text(
                json.dumps(
                    {"sources": {source_id: {"path": f"{source_id}/titles.xlsx", "source_release": "2026-06", "retrieved_at": "2026-09-17"}}}
                ),
                encoding="utf-8",
            )

            first, stock = load_residence_title_series(raw_root, Path(temporary) / "fallback")[-2:]

            self.assertEqual(first.iloc[0]["value"], 12)
            self.assertEqual(stock.iloc[0]["value"], 100)
            self.assertEqual(first.iloc[0]["break_id"], "interior_titles_2025_coverage")
            self.assertEqual(stock.iloc[0]["status"], "provisoire")


class InseePopulationTests(unittest.TestCase):
    def test_reads_population_counts_and_shares_and_flags_2024_break(self):
        with tempfile.TemporaryDirectory() as temporary:
            raw_root = Path(temporary) / "raw"
            source_id = "insee_immigrant_population_2026"
            source_dir = raw_root / source_id
            source_dir.mkdir(parents=True)
            source_path = source_dir / "population.xlsx"
            with pd.ExcelWriter(source_path, engine="openpyxl") as writer:
                pd.DataFrame(
                    [
                        ["Figure 5", None, None, None, None],
                        [None, None, None, None, None],
                        ["Année", "Étrangers (milliers)", "Part (%)", "Immigrés (milliers)", "Part (%)"],
                        ["2024 (p)", 6028, 8.8, 7726, 11.3],
                        ["2023 (p)", 5622, 8.2, 7292, 10.7],
                        ["2022", 5331, 7.8, 7029.1, 10.327769],
                    ]
                ).to_excel(writer, sheet_name="Figure 5", header=False, index=False)
            (raw_root / "manifest.json").write_text(
                json.dumps(
                    {"sources": {source_id: {"path": f"{source_id}/population.xlsx", "source_release": "fixture", "retrieved_at": "2026-01-01"}}}
                ),
                encoding="utf-8",
            )

            immigrant_count, immigrant_share, foreign_count, foreign_share = load_insee_population_series(
                raw_root, Path(temporary) / "fallback"
            )

            self.assertAlmostEqual(immigrant_count.iloc[0]["value"], 7.726)
            self.assertAlmostEqual(immigrant_share.iloc[0]["value"], 11.3)
            self.assertAlmostEqual(foreign_count.iloc[0]["value"], 6.028)
            self.assertAlmostEqual(foreign_share.iloc[0]["value"], 8.8)
            self.assertEqual(immigrant_share.iloc[0]["status"], "provisoire")
            self.assertEqual(immigrant_share.iloc[0]["break_id"], "insee_population_census_2024")
            self.assertEqual(immigrant_share.iloc[-1]["break_id"], "")


class RecordedSafetyTests(unittest.TestCase):
    def test_uses_population_or_housing_denominator_and_aggregates_counts(self):
        with tempfile.TemporaryDirectory() as temporary:
            raw_root = Path(temporary) / "raw"
            source_id = "ssmsi_regional_2025"
            source_dir = raw_root / source_id
            source_dir.mkdir(parents=True)
            source_path = source_dir / "crime.csv"
            rows = []
            for year in (2024, 2025):
                rows.extend(
                    [
                        ["11", year, "Homicides", "Victime", 10, 0.1, 100000, 2023, 50000, 2022],
                        ["24", year, "Homicides", "Victime", 20, 0.1, 200000, 2023, 100000, 2022],
                        ["11", year, "Cambriolages de logement", "Infraction", 50, 5.0, 100000, 2023, 10000, 2022],
                        ["24", year, "Cambriolages de logement", "Infraction", 40, 2.0, 200000, 2023, 20000, 2022],
                    ]
                )
            frame = pd.DataFrame(
                rows,
                columns=[
                    "Code_region", "annee", "indicateur", "unite_de_compte", "nombre", "taux_pour_mille",
                    "insee_pop", "insee_pop_millesime", "insee_log", "insee_log_millesime",
                ],
            )
            frame.to_csv(source_path, sep=";", index=False)
            (raw_root / "manifest.json").write_text(
                json.dumps({"sources": {source_id: {"path": f"{source_id}/crime.csv", "retrieved_at": "2026-01-01"}}}),
                encoding="utf-8",
            )

            result = load_recorded_safety(raw_root, Path(temporary) / "fallback")
            france_homicide = result[(result["geography_id"] == "FR") & (result["category"] == "Homicides")].iloc[0]
            france_burglary = result[(result["geography_id"] == "FR") & (result["category"] == "Cambriolages de logement")].iloc[0]

            self.assertEqual(france_homicide["count"], 30)
            self.assertAlmostEqual(france_homicide["value"], 0.1)
            self.assertEqual(france_homicide["denominator"], "habitants")
            self.assertEqual(france_burglary["count"], 90)
            self.assertAlmostEqual(france_burglary["value"], 3.0)
            self.assertEqual(france_burglary["denominator"], "logements")


class SafetyNationalityTests(unittest.TestCase):
    def test_reads_official_aggregate_rows_without_double_counting(self):
        with tempfile.TemporaryDirectory() as temporary:
            raw_root = Path(temporary) / "raw"
            victims_id = "ssmsi_victims_characteristics_2026"
            suspects_id = "ssmsi_suspects_characteristics_2026"
            victims_dir = raw_root / victims_id
            suspects_dir = raw_root / suspects_id
            victims_dir.mkdir(parents=True)
            suspects_dir.mkdir(parents=True)
            columns = ["indicateur", "annee", "sexe", "age", "majorite", "nationalite", "nombre", "diffusion"]
            pd.DataFrame(
                [
                    ["Homicides", 2024, "Ensemble", "Ensemble", "Ensemble", "Français", 10, "Diffusion"],
                    ["Homicides", 2024, "Ensemble", "Ensemble", "Ensemble", "Etrangers", "secr.", "Secret primaire"],
                    ["Homicides", 2024, "F", "0 à 4 ans", "Mineur", "Français", 99, "Diffusion"],
                ],
                columns=columns,
            ).to_excel(victims_dir / "victims.xlsx", index=False)
            pd.DataFrame(
                [
                    ["Homicides", 2024, "Ensemble", "Ensemble", "Ensemble", "Française", 20, "Diffusion"],
                    ["Homicides", 2024, "Ensemble", "Ensemble", "Ensemble", "Etrangère", 4, "Diffusion"],
                ],
                columns=columns,
            ).to_excel(suspects_dir / "suspects.xlsx", index=False)
            (raw_root / "manifest.json").write_text(
                json.dumps(
                    {
                        "sources": {
                            victims_id: {"path": f"{victims_id}/victims.xlsx", "source_release": "fixture", "retrieved_at": "2026-01-01"},
                            suspects_id: {"path": f"{suspects_id}/suspects.xlsx", "source_release": "fixture", "retrieved_at": "2026-01-01"},
                        }
                    }
                ),
                encoding="utf-8",
            )

            victims, suspects = load_safety_nationality_series(raw_root, Path(temporary) / "fallback")

            self.assertEqual(len(victims), 2)
            self.assertEqual(len(suspects), 2)
            victims_frame = pd.concat([victims, suspects], ignore_index=True)
            french_victim = victims_frame[
                (victims_frame["population_group"] == "Victimes enregistrées")
                & (victims_frame["nationality"] == "Française")
            ].iloc[0]
            secret_victim = victims_frame[
                (victims_frame["population_group"] == "Victimes enregistrées")
                & (victims_frame["nationality"] == "Étrangère")
            ].iloc[0]
            self.assertEqual(french_victim["value"], 10)
            self.assertTrue(pd.isna(secret_victim["value"]))
            self.assertEqual(secret_victim["status"], "secret statistique")
            self.assertEqual(victims_frame["population_group"].nunique(), 2)


class DescriptiveComparisonTests(unittest.TestCase):
    def test_uses_only_exact_common_years_and_indexes_both_series_to_100(self):
        rows = []
        for year, value in (("2019", 100), ("2021", 150)):
            rows.append(
                {
                    "indicator_id": "first_residence_titles", "period": year, "geography_id": "FR",
                    "value": value, "unit": "titles", "source_id": "migration", "source_release": "release",
                    "retrieved_at": "2026-01-01", "status": "published", "notes": "flow measure",
                    "category": "", "count": None, "count_unit": "",
                }
            )
        for year, value in (("2019", 1.0), ("2020", 1.5), ("2021", 2.0)):
            rows.append(
                {
                    "indicator_id": "recorded_safety", "period": year, "geography_id": "FR",
                    "value": value, "unit": "per 1,000 residents", "source_id": "crime", "source_release": "release",
                    "retrieved_at": "2026-01-01", "status": "published", "notes": "recorded series",
                    "category": "Homicides", "count": value * 100,
                    "count_unit": "Victime", "denominator": "residents",
                }
            )
        data = pd.DataFrame(rows)

        comparison, _, _, error = build_comparison_frame(
            data, "first_residence_titles", "recorded_safety", "Homicides", "FR", "rate"
        )

        self.assertEqual(error, "")
        self.assertEqual(comparison["period"].tolist(), ["2019", "2021"])
        self.assertEqual(comparison["series_a_index"].tolist(), [100, 150])
        self.assertEqual(comparison["series_b_index"].tolist(), [100, 200])

    def test_stops_migration_comparison_before_flagged_series_break(self):
        rows = []
        for year, value, break_id in (
            ("2022", 10.0, ""),
            ("2023", 10.7, ""),
            ("2024", 11.3, "insee_population_census_2024"),
        ):
            rows.append(
                {
                    "indicator_id": "immigrant_population_share", "period": year, "geography_id": "FR",
                    "value": value, "unit": "%", "source_id": "insee", "source_release": "release",
                    "retrieved_at": "2026-01-01", "status": "published", "notes": "share",
                    "break_id": break_id, "category": "",
                }
            )
            rows.append(
                {
                    "indicator_id": "unemployment_rate", "period": year, "geography_id": "FR",
                    "value": 8.0 - int(year[-1]) / 10, "unit": "%", "source_id": "eurostat",
                    "source_release": "release", "retrieved_at": "2026-01-01", "status": "published",
                    "notes": "rate", "category": "",
                }
            )

        comparison, _, _, note = build_comparison_frame(
            pd.DataFrame(rows), "immigrant_population_share", "unemployment_rate"
        )

        self.assertEqual(comparison["period"].tolist(), ["2022", "2023"])
        self.assertIn("rupture en 2024", note)


class MedallionPublishTests(unittest.TestCase):
    def test_strict_preparation_keeps_previous_gold_without_camme(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            gold_root = root / "gold"
            gold_root.mkdir()
            previous = gold_root / "indicators.csv"
            previous.write_text("previous gold snapshot\n", encoding="utf-8")

            with self.assertRaisesRegex(FileNotFoundError, "Camme.*insee_camme"):
                prepare_data(
                    raw_root=root / "bronze",
                    fallback_root=root,
                    output_root=gold_root,
                    silver_root=root / "silver",
                    legacy_output_root=root / "processed",
                    require_camme=True,
                )

            self.assertEqual(previous.read_text(encoding="utf-8"), "previous gold snapshot\n")
            self.assertFalse((root / "silver").exists())

    def test_write_failure_keeps_all_previous_publication_snapshots(self):
        source_frame = pd.DataFrame([{
            "indicator_id": "fixture", "period": "2020", "geography_id": "FR",
            "value": 1.0, "source_id": "fixture_source", "source_release": "fixture",
            "retrieved_at": "2026-01-01",
        }])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            previous_files = {
                root / "silver" / "observations.csv": "previous silver\n",
                root / "silver" / "manifest.json": "previous silver manifest\n",
                root / "gold" / "indicators.csv": "previous gold\n",
                root / "gold" / "manifest.json": "previous gold manifest\n",
                root / "gold" / "indicator_catalog.json": "previous gold catalog\n",
                root / "processed" / "indicators.csv": "previous legacy\n",
                root / "processed" / "indicator_catalog.json": "previous legacy catalog\n",
            }
            for path, content in previous_files.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")

            original_write_text = Path.write_text

            def fail_during_gold_staging(path, content, *args, **kwargs):
                if path.name == "manifest.json" and path.parent.name.startswith(".gold.staging-"):
                    raise OSError("simulated gold manifest write failure")
                return original_write_text(path, content, *args, **kwargs)

            with patch("france_dashboard.pipeline.load_residence_title_series", return_value=[source_frame]), \
                    patch("france_dashboard.pipeline.load_insee_population_series", return_value=[]), \
                    patch("france_dashboard.pipeline.load_recorded_safety", return_value=pd.DataFrame()), \
                    patch("france_dashboard.pipeline.load_eurostat_series", return_value=[]), \
                    patch.object(Path, "write_text", autospec=True,
                                 side_effect=fail_during_gold_staging):
                with self.assertRaisesRegex(OSError, "simulated gold manifest write failure"):
                    prepare_data(
                        raw_root=root / "raw",
                        fallback_root=root / "fallback",
                        output_root=root / "gold",
                        silver_root=root / "silver",
                        legacy_output_root=root / "processed",
                    )

            for path, content in previous_files.items():
                self.assertEqual(path.read_text(encoding="utf-8"), content)
            temporary_outputs = [
                path.name for path in root.iterdir()
                if ".staging-" in path.name or ".backup-" in path.name
            ]
            self.assertEqual(temporary_outputs, [])

    def test_snapshot_swap_failure_rolls_back_already_published_layers(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            targets = [root / "silver", root / "gold", root / "processed"]
            for target in targets:
                target.mkdir()
                (target / "snapshot.txt").write_text(
                    f"previous {target.name}\n", encoding="utf-8"
                )
            snapshots = {
                target: {"snapshot.txt": f"new {target.name}\n"}
                for target in targets
            }
            original_replace = Path.replace
            failure_injected = False

            def fail_legacy_swap(path, target):
                nonlocal failure_injected
                if (not failure_injected
                        and path.name.startswith(".processed.staging-")
                        and Path(target) == root / "processed"):
                    failure_injected = True
                    raise OSError("simulated legacy snapshot swap failure")
                return original_replace(path, target)

            with patch.object(Path, "replace", autospec=True, side_effect=fail_legacy_swap):
                with self.assertRaisesRegex(OSError, "simulated legacy snapshot swap failure"):
                    _publish_snapshots(snapshots)

            for target in targets:
                self.assertEqual(
                    (target / "snapshot.txt").read_text(encoding="utf-8"),
                    f"previous {target.name}\n",
                )
            temporary_outputs = [
                path.name for path in root.iterdir()
                if ".staging-" in path.name or ".backup-" in path.name
            ]
            self.assertEqual(temporary_outputs, [])

    def test_publishes_silver_gold_and_legacy_compatibility_outputs(self):
        source_frame = pd.DataFrame(
            [{
                "indicator_id": "fixture", "period": "2020", "geography_id": "FR", "value": 1.0,
                "source_id": "fixture_source", "source_release": "fixture", "retrieved_at": "2026-01-01",
            }]
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch("france_dashboard.pipeline.load_residence_title_series", return_value=[source_frame]), \
                    patch("france_dashboard.pipeline.load_insee_population_series", return_value=[]), \
                    patch("france_dashboard.pipeline.load_recorded_safety", return_value=pd.DataFrame()), \
                    patch("france_dashboard.pipeline.load_eurostat_series", return_value=[]):
                result = prepare_data(
                    raw_root=root / "raw",
                    fallback_root=root / "fallback",
                    output_root=root / "gold",
                    silver_root=root / "silver",
                    legacy_output_root=root / "processed",
                )

            self.assertEqual(len(result), 1)
            self.assertTrue((root / "silver" / "observations.csv").is_file())
            self.assertTrue((root / "gold" / "indicators.csv").is_file())
            self.assertTrue((root / "processed" / "indicators.csv").is_file())
            silver_manifest = json.loads((root / "silver" / "manifest.json").read_text())
            gold_manifest = json.loads((root / "gold" / "manifest.json").read_text())
            self.assertEqual(silver_manifest["dataset_version"], gold_manifest["dataset_version"])


class ObservationQualityTests(unittest.TestCase):
    def test_allows_missing_measure_values_but_rejects_duplicate_keys(self):
        frame = pd.DataFrame(
            [
                {
                    "indicator_id": "fixture",
                    "period": "2020",
                    "geography_id": "FR",
                    "geography_name": "France",
                    "value": None,
                    "unit": "count",
                    "source_id": "source",
                    "source_release": "release",
                    "retrieved_at": "2026-01-01",
                    "status": "suppressed",
                    "break_id": "",
                    "notes": "not published",
                    "category": "",
                    "count": None,
                    "denominator_value": None,
                }
            ]
        )
        validate_observations(frame)
        with self.assertRaisesRegex(ValueError, "duplicate key"):
            validate_observations(pd.concat([frame, frame], ignore_index=True))

    def test_rejects_negative_counts(self):
        frame = pd.DataFrame(
            [{
                "indicator_id": "fixture", "period": "2020", "geography_id": "FR",
                "geography_name": "France", "value": 1, "unit": "count", "source_id": "source",
                "source_release": "release", "retrieved_at": "2026-01-01", "status": "published",
                "break_id": "", "notes": "", "category": "", "count": -1, "denominator_value": 1,
            }]
        )
        with self.assertRaisesRegex(ValueError, "negative count"):
            validate_observations(frame)


if __name__ == "__main__":
    unittest.main()
