import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from test_rsa_pipeline import eniacrams_csv_bytes, population_xml, rsa_manifest_record

from france_dashboard.refresh import RefreshError, run_refresh
from france_dashboard.rsa_pipeline import (
    DREES_RSA_ENIACRAMS_SOURCE_ID,
    DREES_RSA_NATIONAL_SOURCE_ID,
    DREES_RSA_PROFILE_SOURCE_ID,
    INSEE_POPULATION_SOURCE_ID,
)


class RefreshRunnerTests(unittest.TestCase):
    def _events(self, path: Path) -> list[dict]:
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def test_successful_refresh_persists_structured_log_and_summary(self):
        with tempfile.TemporaryDirectory() as temporary:
            data_root = Path(temporary)
            gold_root = data_root / "gold"
            gold_root.mkdir()
            (gold_root / "manifest.json").write_text(
                json.dumps({"dataset_version": "abc123", "built_at": "2026-09-24T10:00:00+00:00"}),
                encoding="utf-8",
            )
            frame = pd.DataFrame([
                {"indicator_id": "one", "period": "2025"},
                {"indicator_id": "two", "period": "2025"},
                {"indicator_id": "one", "period": "2024"},
            ])

            with (
                patch("france_dashboard.refresh.fetch_all", return_value=(3, 0)) as fetch_mock,
                patch("france_dashboard.refresh.load_survey_series", return_value=[frame]),
                patch("france_dashboard.refresh.load_drees_series", return_value=[{"period": "2025"}]),
                patch("france_dashboard.refresh.load_rsa_series", return_value=[{"period": "2025"}]),
                patch("france_dashboard.refresh.prepare_data", return_value=frame) as prepare_mock,
            ):
                result = run_refresh(data_root, refresh=True)

            fetch_mock.assert_called_once_with(raw_root=data_root / "bronze", refresh=True)
            prepare_mock.assert_called_once_with(
                raw_root=data_root / "bronze",
                fallback_root=data_root,
                silver_root=data_root / "silver",
                output_root=data_root / "gold",
                legacy_output_root=data_root / "processed",
                require_camme=True,
                require_drees=True,
                require_rsa=True,
            )
            self.assertEqual(result.fetched, 3)
            self.assertEqual(result.rows, 3)
            self.assertEqual(result.indicators, 2)
            self.assertEqual(result.dataset_version, "abc123")
            events = self._events(result.log_path)
            self.assertEqual(events[0]["event"], "refresh_started")
            self.assertEqual(events[-1]["event"], "refresh_completed")
            self.assertEqual(events[-1]["dataset_version"], "abc123")

    def test_fetch_failure_does_not_publish(self):
        with tempfile.TemporaryDirectory() as temporary:
            data_root = Path(temporary)
            with patch("france_dashboard.refresh.fetch_all", return_value=(1, 1)),                     patch("france_dashboard.refresh.prepare_data") as prepare_mock:
                with self.assertRaisesRegex(RefreshError, "failed to download"):
                    run_refresh(data_root)

            prepare_mock.assert_not_called()
            log_path = data_root / "logs" / "refresh.jsonl"
            events = self._events(log_path)
            self.assertEqual(events[-1]["event"], "refresh_failed")
            self.assertIn("failed to download", events[-1]["error"])

    def test_missing_camme_archive_does_not_replace_existing_gold(self):
        with tempfile.TemporaryDirectory() as temporary:
            data_root = Path(temporary)
            gold_root = data_root / "gold"
            gold_root.mkdir()
            previous = gold_root / "indicators.csv"
            previous.write_text("previous gold snapshot\n", encoding="utf-8")

            with (
                patch("france_dashboard.refresh.fetch_all", return_value=(0, 0)),
                patch("france_dashboard.refresh.prepare_data") as prepare_mock,
            ):
                with self.assertRaisesRegex(RefreshError, "Camme.*archive"):
                    run_refresh(data_root)

            prepare_mock.assert_not_called()
            self.assertEqual(previous.read_text(encoding="utf-8"), "previous gold snapshot\n")
            events = self._events(data_root / "logs" / "refresh.jsonl")
            self.assertEqual(events[-2]["event"], "publication_failed")
            self.assertEqual(events[-1]["event"], "refresh_failed")

    def test_missing_drees_archive_does_not_replace_existing_gold(self):
        with tempfile.TemporaryDirectory() as temporary:
            data_root = Path(temporary)
            gold_root = data_root / "gold"
            gold_root.mkdir()
            previous = gold_root / "indicators.csv"
            previous.write_text("previous gold snapshot\n", encoding="utf-8")
            with (
                patch("france_dashboard.refresh.fetch_all", return_value=(0, 0)),
                patch("france_dashboard.refresh.load_survey_series", return_value=[pd.DataFrame()]),
                patch("france_dashboard.refresh.prepare_data") as prepare_mock,
            ):
                with self.assertRaisesRegex(RefreshError, "DREES archive missing"):
                    run_refresh(data_root)
            prepare_mock.assert_not_called()
            self.assertEqual(previous.read_text(encoding="utf-8"), "previous gold snapshot\n")

    def test_missing_rsa_archives_do_not_replace_existing_gold(self):
        with tempfile.TemporaryDirectory() as temporary:
            data_root = Path(temporary)
            gold_root = data_root / "gold"
            gold_root.mkdir()
            previous = gold_root / "indicators.csv"
            previous.write_text("previous gold snapshot\n", encoding="utf-8")
            with (
                patch("france_dashboard.refresh.fetch_all", return_value=(0, 0)),
                patch("france_dashboard.refresh.load_survey_series", return_value=[pd.DataFrame()]),
                patch("france_dashboard.refresh.load_drees_series", return_value=[{"period": "2025"}]),
                patch("france_dashboard.refresh.prepare_data") as prepare_mock,
            ):
                with self.assertRaisesRegex(
                    RefreshError,
                    "drees_rsa_eniacrams_trajectories.*drees_rsa_national.*drees_rsa_profiles",
                ):
                    run_refresh(data_root)
            prepare_mock.assert_not_called()
            self.assertEqual(previous.read_text(encoding="utf-8"), "previous gold snapshot\n")

    def test_invalid_rsa_archive_does_not_replace_existing_gold(self):
        with tempfile.TemporaryDirectory() as temporary:
            data_root = Path(temporary)
            gold_root = data_root / "gold"
            gold_root.mkdir()
            previous = gold_root / "indicators.csv"
            previous.write_text("previous gold snapshot\n", encoding="utf-8")
            bronze_root = data_root / "bronze"
            trajectories_path = (
                bronze_root / DREES_RSA_ENIACRAMS_SOURCE_ID / "trajectories.csv"
            )
            national_path = bronze_root / DREES_RSA_NATIONAL_SOURCE_ID / "invalid.xlsx"
            profile_path = bronze_root / DREES_RSA_PROFILE_SOURCE_ID / "invalid.xlsx"
            trajectories_path.parent.mkdir(parents=True)
            national_path.parent.mkdir(parents=True)
            profile_path.parent.mkdir(parents=True)
            population_path = bronze_root / INSEE_POPULATION_SOURCE_ID / "population.xml"
            population_path.parent.mkdir(parents=True)
            trajectories_content = eniacrams_csv_bytes(delimiter=",")
            invalid_content = b"<html>not XLSX</html>"
            population_content = population_xml()
            trajectories_path.write_bytes(trajectories_content)
            national_path.write_bytes(invalid_content)
            profile_path.write_bytes(invalid_content)
            population_path.write_bytes(population_content)
            (bronze_root / "manifest.json").write_text(json.dumps({"sources": {
                DREES_RSA_ENIACRAMS_SOURCE_ID: rsa_manifest_record(
                    DREES_RSA_ENIACRAMS_SOURCE_ID,
                    trajectories_path,
                    trajectories_content,
                    bronze_root,
                ),
                DREES_RSA_NATIONAL_SOURCE_ID: rsa_manifest_record(
                    DREES_RSA_NATIONAL_SOURCE_ID,
                    national_path,
                    invalid_content,
                    bronze_root,
                ),
                DREES_RSA_PROFILE_SOURCE_ID: rsa_manifest_record(
                    DREES_RSA_PROFILE_SOURCE_ID,
                    profile_path,
                    invalid_content,
                    bronze_root,
                ),
                INSEE_POPULATION_SOURCE_ID: rsa_manifest_record(
                    INSEE_POPULATION_SOURCE_ID,
                    population_path,
                    population_content,
                    bronze_root,
                ),
            }}), encoding="utf-8")
            with (
                patch("france_dashboard.refresh.fetch_all", return_value=(0, 0)),
                patch("france_dashboard.refresh.load_survey_series", return_value=[pd.DataFrame()]),
                patch("france_dashboard.refresh.load_drees_series", return_value=[{"period": "2025"}]),
                patch("france_dashboard.refresh.prepare_data") as prepare_mock,
            ):
                with self.assertRaisesRegex(ValueError, "Invalid DREES RSA XLSX"):
                    run_refresh(data_root)
            prepare_mock.assert_not_called()
            self.assertEqual(previous.read_text(encoding="utf-8"), "previous gold snapshot\n")

    def test_invalid_drees_archive_does_not_replace_existing_gold(self):
        with tempfile.TemporaryDirectory() as temporary:
            data_root = Path(temporary)
            gold_root = data_root / "gold"
            gold_root.mkdir()
            previous = gold_root / "indicators.csv"
            previous.write_text("previous gold snapshot\n", encoding="utf-8")
            bronze_root = data_root / "bronze"
            (bronze_root / "drees_barometer").mkdir(parents=True)
            (bronze_root / "drees_barometer" / "invalid.xlsx").write_bytes(b"<html>not XLSX</html>")
            (bronze_root / "manifest.json").write_text(json.dumps({"sources": {
                "drees_barometer": {"path": "drees_barometer/invalid.xlsx"}
            }}))
            with (
                patch("france_dashboard.refresh.fetch_all", return_value=(0, 0)),
                patch("france_dashboard.refresh.load_survey_series", return_value=[pd.DataFrame()]),
                patch("france_dashboard.refresh.prepare_data") as prepare_mock,
            ):
                with self.assertRaisesRegex(ValueError, "Invalid DREES aggregate XLSX"):
                    run_refresh(data_root)
            prepare_mock.assert_not_called()
            self.assertEqual(previous.read_text(encoding="utf-8"), "previous gold snapshot\n")

    def test_invalid_camme_archive_does_not_replace_existing_gold(self):
        with tempfile.TemporaryDirectory() as temporary:
            data_root = Path(temporary)
            gold_root = data_root / "gold"
            gold_root.mkdir()
            previous = gold_root / "indicators.csv"
            previous.write_text("previous gold snapshot\n", encoding="utf-8")
            bronze_root = data_root / "bronze"
            bronze_root.mkdir()
            (bronze_root / "camme.xml").write_text("not XML", encoding="utf-8")
            (bronze_root / "manifest.json").write_text(
                json.dumps({"sources": {"insee_camme": {"path": "camme.xml"}}}),
                encoding="utf-8",
            )

            with (
                patch("france_dashboard.refresh.fetch_all", return_value=(0, 0)),
                patch("france_dashboard.refresh.prepare_data") as prepare_mock,
            ):
                with self.assertRaisesRegex(ValueError, "not valid SDMX XML"):
                    run_refresh(data_root)

            prepare_mock.assert_not_called()
            self.assertEqual(previous.read_text(encoding="utf-8"), "previous gold snapshot\n")

    def test_publication_failure_is_logged_and_propagated(self):
        with tempfile.TemporaryDirectory() as temporary:
            data_root = Path(temporary)
            with (
                patch("france_dashboard.refresh.fetch_all", return_value=(0, 0)),
                patch("france_dashboard.refresh.load_survey_series", return_value=[pd.DataFrame()]),
                patch("france_dashboard.refresh.load_drees_series", return_value=[{"period": "2025"}]),
                patch("france_dashboard.refresh.load_rsa_series", return_value=[{"period": "2025"}]),
                patch("france_dashboard.refresh.prepare_data", side_effect=ValueError("schema changed")),
            ):
                with self.assertRaisesRegex(ValueError, "schema changed"):
                    run_refresh(data_root)

            events = self._events(data_root / "logs" / "refresh.jsonl")
            self.assertEqual(events[-2]["event"], "publication_failed")
            self.assertEqual(events[-1]["event"], "refresh_failed")
