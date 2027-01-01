"""Offline fetch validation: valid releases are archived; errors keep prior data."""
import csv
import io
import json
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlparse

import requests
from test_addiction_pipeline import ALCOHOL, HPA_CSV, SMOKING, TAIWAN, gho_document, gho_row

from france_dashboard.fetch import fetch_all
from france_dashboard.sources import INTERNATIONAL_DOWNLOADS


class AddictionFetchTests(unittest.TestCase):
    def _fetch(self, root, source_id, content, refresh=True, failures=0):
        spec = INTERNATIONAL_DOWNLOADS[source_id]
        response = Mock(content=content, status_code=200, headers={"content-type": "application/json"}, url=spec["url"])
        session = Mock(headers={})
        session.get.side_effect = [requests.ConnectionError("transient")] * failures + [response]
        with ExitStack() as stack:
            for name in (
                "RAW_DOWNLOADS", "EUROSTAT_SERIES", "DEMOGRAPHY_EUROSTAT_SERIES", "SECTOR_EUROSTAT_SERIES",
                "SURVEY_DOWNLOADS", "DREES_SURVEY_DOWNLOAD", "DREES_RSA_DOWNLOADS",
                "INSEE_RSA_POPULATION_DOWNLOADS", "INSEE_ANNUAL_POPULATION_DOWNLOADS", "FILOSOFI_DOWNLOADS",
            ):
                stack.enter_context(patch("france_dashboard.fetch." + name, {}))
            stack.enter_context(patch("france_dashboard.fetch.INTERNATIONAL_DOWNLOADS", {source_id: spec}))
            stack.enter_context(patch("france_dashboard.fetch.requests.Session", return_value=session))
            result = fetch_all(root, refresh=refresh)
        return result, session

    def test_registry_filtered_urls_secure_proxy_and_licenses(self):
        for source_id, code, dimension, dimension_type in (
            (SMOKING, "M_Est_smk_curr_std", "SEX_BTSX", "SEX"),
            (ALCOHOL, "SA_0000001400", "ALCOHOLTYPE_SA_TOTAL", "ALCOHOLTYPE"),
        ):
            spec = INTERNATIONAL_DOWNLOADS[source_id]
            url = urlparse(spec["url"])
            query = parse_qs(url.query)
            self.assertEqual(url.scheme, "https")
            self.assertTrue(url.path.endswith("/" + code))
            self.assertEqual(query["$filter"], [spec["filters"]])
            self.assertIn("TimeDim ge 2000", spec["filters"])
            self.assertIn("Dim1 eq '" + dimension + "'", spec["filters"])
            self.assertIn("Dim1Type eq '" + dimension_type + "'", spec["filters"])
            for iso in ("FRA", "DEU", "ITA", "ESP", "GBR", "BEL", "NLD", "SWE", "DNK", "CHE", "POL", "TWN", "JPN", "KOR", "CHN"):
                self.assertIn("SpatialDim eq '" + iso + "'", spec["filters"])
            self.assertEqual(query["$top"], ["1000"])
            self.assertEqual(query["$count"], ["true"])
            self.assertEqual(query["$format"], ["json"])
            self.assertEqual(spec["addiction_parser"], "who_gho")
            self.assertIn("attribution", spec["license"])
            self.assertNotIn("CC BY", spec["license"])
            self.assertIn("terms-and-conditions", spec["license_url"])
        hpa = INTERNATIONAL_DOWNLOADS[TAIWAN]
        self.assertEqual(hpa["url"], "https://data.gov.tw/qc_download/dq_download_csv.php?nid=14462&md5_url=df0c81128fe792a3aae39bad57e6a36e")
        self.assertTrue(hpa["original_source_url"].startswith("https://www.hpa.gov.tw/"))
        self.assertEqual(hpa["dataset_url"], "https://data.gov.tw/dataset/14462")
        self.assertEqual(hpa["license"], "Open Government Data License 1.0")

    def test_validated_archive_keeps_projection_bronze_and_actual_extraction(self):
        content = json.dumps(gho_document(gho_row(), gho_row(TimeDim=2030, Comments="projection"))).encode()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result, session = self._fetch(root, SMOKING, content)
            self.assertEqual(result, (1, 0))
            metadata = json.loads((root / "manifest.json").read_text())["sources"][SMOKING]
            self.assertEqual((root / metadata["path"]).read_bytes(), content)
            self.assertIn(metadata["retrieved_at"], metadata["source_release"])
            self.assertIn("extraction", metadata["source_release"])
            self.assertIn("API update", metadata["source_release"])
            self.assertIn(gho_row()["Date"], metadata["api_updated_at"])
            self.assertNotEqual(metadata["source_release"], gho_row()["Date"])
            self.assertEqual(session.get.call_args.kwargs, {"timeout": 120})

    def test_invalid_refresh_keeps_manifest_and_previous_release(self):
        valid = json.dumps(gho_document(gho_row())).encode()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(self._fetch(root, SMOKING, valid)[0], (1, 0))
            previous = (root / "manifest.json").read_bytes()
            invalid = [
                {"error": {"message": "upstream error"}},
                {**gho_document(gho_row()), "@odata.count": 154},
                {**gho_document(gho_row()), "@odata.nextLink": "https://example.test/page2"},
                gho_document(gho_row(Dim1="SEX_FMLE")),
                gho_document(gho_row(NumericValue=float("inf"))),
            ]
            for document in invalid:
                with self.subTest(document=document):
                    self.assertEqual(self._fetch(root, SMOKING, json.dumps(document).encode())[0], (0, 1))
                    self.assertEqual((root / "manifest.json").read_bytes(), previous)
            metadata = json.loads(previous)["sources"][SMOKING]
            self.assertEqual((root / metadata["path"]).read_bytes(), valid)
            self.assertEqual(len(list((root / SMOKING).glob("*.json"))), 1)

    def test_unusable_who_refresh_keeps_previous_manifest_and_bytes(self):
        for source_id in (SMOKING, ALCOHOL):
            with self.subTest(source_id=source_id), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                valid = json.dumps(gho_document(gho_row(source_id))).encode()
                self.assertEqual(self._fetch(root, source_id, valid)[0], (1, 0))
                previous = (root / "manifest.json").read_bytes()
                metadata = json.loads(previous)["sources"][source_id]
                unusable = [
                    gho_document(gho_row(source_id, Comments="PROJECTION")),
                    gho_document(gho_row(source_id, NumericValue=None, Low=None, High=None)),
                    gho_document(gho_row(source_id, NumericValue=None, Low=None, High=None),
                                 gho_row(source_id, TimeDim=2030, Comments="projection")),
                ]
                for document in unusable:
                    with self.subTest(document=document):
                        self.assertEqual(self._fetch(root, source_id, json.dumps(document).encode())[0], (0, 1))
                        self.assertEqual((root / "manifest.json").read_bytes(), previous)
                        self.assertEqual((root / metadata["path"]).read_bytes(), valid)
                        self.assertEqual(len(list((root / source_id).glob("*.json"))), 1)

    def test_usable_who_release_preserves_nulls_and_accepts_zero(self):
        document = gho_document(gho_row(NumericValue=0, Low=0, High=0),
                                gho_row(TimeDim=2013, NumericValue=None, Low=None, High=None))
        content = json.dumps(document).encode()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(self._fetch(root, SMOKING, content)[0], (1, 0))
            metadata = json.loads((root / "manifest.json").read_text())["sources"][SMOKING]
            self.assertEqual((root / metadata["path"]).read_bytes(), content)

    def test_hpa_validation_and_original_link_archived(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(self._fetch(root, TAIWAN, HPA_CSV)[0], (1, 0))
            previous = (root / "manifest.json").read_bytes()
            metadata = json.loads(previous)["sources"][TAIWAN]
            self.assertEqual(metadata["original_source_url"], INTERNATIONAL_DOWNLOADS[TAIWAN]["original_source_url"])
            self.assertIn(metadata["retrieved_at"], metadata["source_release"])
            for invalid in (b"<html>error</html>", b"\n".join(HPA_CSV.splitlines()[:-1]) + b"\n"):
                self.assertEqual(self._fetch(root, TAIWAN, invalid)[0], (0, 1))
                self.assertEqual((root / "manifest.json").read_bytes(), previous)
                self.assertEqual((root / metadata["path"]).read_bytes(), HPA_CSV)

    def test_unusable_hpa_refresh_keeps_previous_manifest_and_accepts_zero(self):
        rows = list(csv.reader(io.StringIO(HPA_CSV.decode("utf-8"))))
        for row in rows[1:]:
            row[2] = ""
        buffer = io.StringIO()
        csv.writer(buffer).writerows(rows)
        unusable = buffer.getvalue().encode("utf-8")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(self._fetch(root, TAIWAN, HPA_CSV)[0], (1, 0))
            previous = (root / "manifest.json").read_bytes()
            metadata = json.loads(previous)["sources"][TAIWAN]
            self.assertEqual(self._fetch(root, TAIWAN, unusable)[0], (0, 1))
            self.assertEqual((root / "manifest.json").read_bytes(), previous)
            self.assertEqual((root / metadata["path"]).read_bytes(), HPA_CSV)
            rows[1][2] = "0"
            buffer = io.StringIO()
            csv.writer(buffer).writerows(rows)
            self.assertEqual(self._fetch(root, TAIWAN, buffer.getvalue().encode("utf-8"))[0], (1, 0))

    def test_changed_releases_in_same_second_do_not_overwrite_bronze(self):
        updated = HPA_CSV.replace(b"18.0", b"18.1")
        with tempfile.TemporaryDirectory() as directory, patch("france_dashboard.fetch._version_stamp", return_value="20261008T120000Z"):
            root = Path(directory)
            self.assertEqual(self._fetch(root, TAIWAN, HPA_CSV)[0], (1, 0))
            previous = json.loads((root / "manifest.json").read_bytes())["sources"][TAIWAN]
            self.assertEqual(self._fetch(root, TAIWAN, updated)[0], (1, 0))
            current = json.loads((root / "manifest.json").read_bytes())["sources"][TAIWAN]
            self.assertNotEqual(previous["path"], current["path"])
            self.assertEqual((root / previous["path"]).read_bytes(), HPA_CSV)
            self.assertEqual((root / current["path"]).read_bytes(), updated)
            self.assertEqual(len(list((root / TAIWAN).glob("*.csv"))), 2)

    def test_idempotency_retries_and_nonrefresh_reuse(self):
        content = json.dumps(gho_document(gho_row(ALCOHOL))).encode()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result, session = self._fetch(root, ALCOHOL, content, failures=2)
            self.assertEqual(result, (1, 0))
            self.assertEqual(session.get.call_count, 3)
            self.assertEqual(self._fetch(root, ALCOHOL, content)[0], (0, 0))
            result, session = self._fetch(root, ALCOHOL, b"invalid", refresh=False)
            self.assertEqual(result, (0, 0))
            session.get.assert_not_called()
            self.assertEqual(len(list((root / ALCOHOL).glob("*.json"))), 1)

    def test_no_invalid_first_release_is_archived(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(self._fetch(root, ALCOHOL, b'{"value": []}')[0], (0, 1))
            self.assertFalse((root / "manifest.json").exists())
            self.assertFalse((root / ALCOHOL).exists())
