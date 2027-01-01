# pylint: disable=too-few-public-methods
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from france_dashboard.fetch import fetch_all


class FakeResponse:
    def __init__(self, content: bytes):
        self.content = content
        self.status_code = 200
        self.headers = {"content-type": "text/csv"}
        self.url = "https://example.test/release.csv"

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self, content: bytes):
        self.content = content
        self.headers = {}

    def get(self, *_args, **_kwargs):
        return FakeResponse(self.content)


class FetchSelectionTests(unittest.TestCase):
    def test_selected_sources_do_not_fetch_unrelated_releases(self):
        spec = {
            "url": "https://example.test/release.csv", "dataset_url": "https://example.test",
            "publisher": "Fixture publisher", "license": "Fixture license",
            "filename": "release.csv", "release": "fixture",
        }
        with (
            tempfile.TemporaryDirectory() as temporary,
            patch("france_dashboard.fetch.RAW_DOWNLOADS", {"wanted": spec, "unrelated": spec}),
            patch("france_dashboard.fetch.INTERNATIONAL_DOWNLOADS", {}),
            patch("france_dashboard.fetch.EUROSTAT_SERIES", {}),
            patch("france_dashboard.fetch.DEMOGRAPHY_EUROSTAT_SERIES", {}),
            patch("france_dashboard.fetch.SECTOR_EUROSTAT_SERIES", {}),
            patch("france_dashboard.fetch.requests.Session", return_value=FakeSession(b"a,b\n1,2\n")),
        ):
            raw_root = Path(temporary) / "bronze"
            self.assertEqual(fetch_all(raw_root, source_ids=["wanted"]), (1, 0))
            manifest = json.loads((raw_root / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(set(manifest["sources"]), {"wanted"})
            self.assertFalse((raw_root / "unrelated").exists())

    def test_unknown_source_fails_before_network_or_directory_changes(self):
        with tempfile.TemporaryDirectory() as temporary, patch("france_dashboard.fetch.requests.Session") as session:
            raw_root = Path(temporary) / "bronze"
            with self.assertRaisesRegex(ValueError, "Unknown source"):
                fetch_all(raw_root, source_ids=["not_a_registered_source"])
            session.assert_not_called()
            self.assertFalse(raw_root.exists())


class FetchIdempotencyTests(unittest.TestCase):
    def test_refresh_does_not_archive_an_unchanged_release_twice(self):
        source_id = "fixture_source"
        spec = {
            "url": "https://example.test/release.csv",
            "dataset_url": "https://example.test",
            "publisher": "Fixture publisher",
            "license": "Fixture license",
            "filename": "release.csv",
            "fallback": "release.csv",
            "release": "fixture",
        }
        content = b"a,b\n1,2\n"
        with tempfile.TemporaryDirectory() as temporary:
            raw_root = Path(temporary) / "bronze"
            with (
                patch("france_dashboard.fetch.RAW_DOWNLOADS", {source_id: spec}),
                patch("france_dashboard.fetch.EUROSTAT_SERIES", {}),
                patch("france_dashboard.fetch.DEMOGRAPHY_EUROSTAT_SERIES", {}),
                patch("france_dashboard.fetch.SECTOR_EUROSTAT_SERIES", {}),
                patch("france_dashboard.fetch.INTERNATIONAL_DOWNLOADS", {}),
                patch("france_dashboard.fetch.SURVEY_DOWNLOADS", {}),
                patch("france_dashboard.fetch.DREES_SURVEY_DOWNLOAD", {}),
                patch("france_dashboard.fetch.DREES_RSA_DOWNLOADS", {}),
                patch("france_dashboard.fetch.INSEE_RSA_POPULATION_DOWNLOADS", {}),
                patch("france_dashboard.fetch.INSEE_ANNUAL_POPULATION_DOWNLOADS", {}),
                patch("france_dashboard.fetch.FILOSOFI_DOWNLOADS", {}),
                patch("france_dashboard.fetch.requests.Session", return_value=FakeSession(content)),
            ):
                first = fetch_all(raw_root=raw_root, refresh=True)
                second = fetch_all(raw_root=raw_root, refresh=True)

            self.assertEqual(first, (1, 0))
            self.assertEqual(second, (0, 0))
            manifest = json.loads((raw_root / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(len(list((raw_root / source_id).glob("*.csv"))), 1)
            expected_hash = hashlib.sha256(content).hexdigest()
            self.assertEqual(manifest["sources"][source_id]["sha256"], expected_hash)
