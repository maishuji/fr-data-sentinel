import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from france_dashboard.fetch import fetch_all
from france_dashboard.sources import SURVEY_DOWNLOADS


SDMX_FIXTURE = b'''<?xml version="1.0"?>
<StructureSpecificData><DataSet>
<Series IDBANK="001587668" TITLE_FR="Confiance" INDICATEUR="IND_SYNT_CONF" />
<Series IDBANK="000857192" TITLE_FR="Prix" INDICATEUR="CAMME_PF" />
<Series IDBANK="000857190" TITLE_FR="Chomage" INDICATEUR="CAMME_EF" />
</DataSet></StructureSpecificData>'''


class SurveyFetchTests(unittest.TestCase):
    def test_cammes_release_is_registered_with_verified_series_ids(self):
        spec = SURVEY_DOWNLOADS["insee_camme"]
        self.assertIn("001587668", spec["url"])
        self.assertIn("000857192", spec["url"])
        self.assertIn("000857190", spec["url"])

    def test_selected_fetch_archives_sdmx_and_lineage(self):
        with tempfile.TemporaryDirectory() as directory, patch("requests.Session.get") as get:
            get.return_value.status_code = 200
            get.return_value.headers = {"content-type": "application/xml;charset=UTF-8"}
            get.return_value.url = "https://bdm.insee.fr/series/sdmx/data/SERIES_BDM"
            get.return_value.content = SDMX_FIXTURE

            fetched, failed = fetch_all(Path(directory), source_ids=["insee_camme"])

            self.assertEqual((fetched, failed), (1, 0))
            manifest = json.loads((Path(directory) / "manifest.json").read_text())
            record = manifest["sources"]["insee_camme"]
            self.assertEqual(record["publisher"], "Insee")
            self.assertTrue(record["sha256"])
            self.assertTrue((Path(directory) / record["path"]).is_file())

    def test_fetch_rejects_html_and_incomplete_sdmx_before_archiving(self):
        for content in (b"<html>error</html>", SDMX_FIXTURE.replace(b"000857190", b"999999999")):
            with self.subTest(content=content[:30]), tempfile.TemporaryDirectory() as directory, patch("requests.Session.get") as get:
                get.return_value.status_code = 200
                get.return_value.headers = {"content-type": "text/html"}
                get.return_value.url = "https://example.test/"
                get.return_value.content = content
                fetched, failed = fetch_all(Path(directory), source_ids=["insee_camme"])
                self.assertEqual((fetched, failed), (0, 1))
                self.assertFalse((Path(directory) / "manifest.json").exists())


if __name__ == "__main__":
    unittest.main()
