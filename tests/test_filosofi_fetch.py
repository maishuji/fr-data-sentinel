import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from france_dashboard.fetch import _melodi_page, fetch_all
from france_dashboard.filosofi_pipeline import parse_filosofi_documents


class Response:  # pylint: disable=too-few-public-methods
    def __init__(self, document, url):
        self._document = document
        self.content = json.dumps(document).encode("utf-8")
        self.status_code = 200
        self.headers = {"content-type": "application/json"}
        self.url = url

    def json(self):
        return self._document

    def raise_for_status(self):
        return None


class Session:  # pylint: disable=too-few-public-methods
    def __init__(self, responses):
        self.headers = {}
        self.responses = iter(responses)
        self.urls = []

    def get(self, url, **kwargs):
        self.urls.append((url, kwargs))
        return next(self.responses)


class FilosofiFetchTests(unittest.TestCase):
    def test_archives_configured_queries_and_follows_insee_pagination(self):
        first = {"observations": [], "paging": {"next": "https://api.insee.fr/melodi/data/DS_FILOSOFI_CC?page=2"}}
        second = {"observations": [], "paging": {}}
        session = Session([Response(first, "https://api.insee.fr/melodi/data/DS_FILOSOFI_CC"), Response(second, "https://api.insee.fr/melodi/data/DS_FILOSOFI_CC?page=2")])
        spec = {
            "url": "https://api.insee.fr/melodi/data/DS_FILOSOFI_CC?TIME_PERIOD=2023",
            "dataset_url": "https://example.test/filosofi",
            "publisher": "Insee", "license": "fixture", "license_url": "https://example.test/license",
            "attribution": "Source : Insee", "release": "fixture",
            "measures": ("MED_SL",), "levels": ("FRANCE-FM",),
        }
        with (
            tempfile.TemporaryDirectory() as temporary,
            patch("france_dashboard.fetch.FILOSOFI_DOWNLOADS", {"insee_filosofi_2023": spec}),
            patch("france_dashboard.fetch.requests.Session", return_value=session),
            patch("france_dashboard.fetch.parse_filosofi_documents", return_value=pd.DataFrame({"value": [1]})),
        ):
            fetched, failed = fetch_all(Path(temporary), source_ids=["insee_filosofi_2023"])
            self.assertEqual((fetched, failed), (1, 0))
            manifest = json.loads((Path(temporary) / "manifest.json").read_text(encoding="utf-8"))
            record = manifest["sources"]["insee_filosofi_2023"]
            self.assertEqual(record["queries"], [{"TIME_PERIOD": "2023", "GEO": "FRANCE-FM", "FILOSOFI_MEASURE": "MED_SL"}])
            self.assertEqual(record["attribution"], "Source : Insee")
            self.assertEqual(record["license_url"], "https://example.test/license")

        self.assertEqual(len(session.urls), 2)

    def test_malformed_pages_raise_the_error_handled_per_source(self):
        for document in ([], {"paging": ["next"]}):
            with self.subTest(document=document), self.assertRaisesRegex(ValueError, "Melodi page"):
                _melodi_page(Response(document, "https://api.insee.fr/"))
        with self.assertRaisesRegex(ValueError, "observations must be a list"):
            parse_filosofi_documents([{}])

    def test_rejects_pagination_outside_insee_host(self):
        response = Response({"observations": [], "paging": {"next": "https://evil.example/page"}}, "https://api.insee.fr/melodi/data/DS_FILOSOFI_CC")
        session = Session([response])
        spec = {
            "url": "https://api.insee.fr/melodi/data/DS_FILOSOFI_CC",
            "dataset_url": "https://example.test/filosofi", "publisher": "Insee",
            "license": "fixture", "license_url": "https://example.test/license",
            "attribution": "Source : Insee", "release": "fixture",
            "measures": ("MED_SL",), "levels": ("FRANCE-FM",),
        }
        with (
            tempfile.TemporaryDirectory() as temporary,
            patch("france_dashboard.fetch.FILOSOFI_DOWNLOADS", {"insee_filosofi_2023": spec}),
            patch("france_dashboard.fetch.requests.Session", return_value=session),
        ):
            self.assertEqual(fetch_all(Path(temporary), source_ids=["insee_filosofi_2023"]), (0, 1))
            self.assertFalse((Path(temporary) / "manifest.json").exists())


if __name__ == "__main__":
    unittest.main()
