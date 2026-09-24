import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from france_dashboard.refresh import RefreshError, run_refresh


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

            with patch("france_dashboard.refresh.fetch_all", return_value=(3, 0)) as fetch_mock,                     patch("france_dashboard.refresh.prepare_data", return_value=frame) as prepare_mock:
                result = run_refresh(data_root, refresh=True)

            fetch_mock.assert_called_once_with(raw_root=data_root / "bronze", refresh=True)
            prepare_mock.assert_called_once()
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

    def test_publication_failure_is_logged_and_propagated(self):
        with tempfile.TemporaryDirectory() as temporary:
            data_root = Path(temporary)
            with patch("france_dashboard.refresh.fetch_all", return_value=(0, 0)),                     patch("france_dashboard.refresh.prepare_data", side_effect=ValueError("schema changed")):
                with self.assertRaisesRegex(ValueError, "schema changed"):
                    run_refresh(data_root)

            events = self._events(data_root / "logs" / "refresh.jsonl")
            self.assertEqual(events[-2]["event"], "publication_failed")
            self.assertEqual(events[-1]["event"], "refresh_failed")
