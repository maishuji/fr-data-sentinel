"""Validate and archive the audited DREES and Insee RSA sources."""

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from openpyxl import load_workbook
from test_rsa_pipeline import eniacrams_csv_bytes, national_workbook_bytes, profile_workbook_bytes

from france_dashboard.fetch import fetch_all
from france_dashboard.rsa_pipeline import (
    DREES_RSA_ENIACRAMS_SOURCE_ID,
    DREES_RSA_NATIONAL_SOURCE_ID,
    DREES_RSA_PROFILE_SOURCE_ID,
    INSEE_POPULATION_SOURCE_ID,
    load_rsa_population_denominators,
    validate_rsa_workbook,
)
from france_dashboard.sources import DREES_RSA_DOWNLOADS, INSEE_RSA_POPULATION_DOWNLOADS

def population_xml(*, unit_mult="3", missing_period=None):
    observations = "".join(
        f'<Obs TIME_PERIOD="{year}-01" OBS_VALUE="{68_000 + year - 2018}" OBS_STATUS="A" />'
        for year in range(2018, 2026)
        if f"{year}-01" != missing_period
    )
    return (
        '<GenericData><Series IDBANK="001641607" FREQ="M" REF_AREA="FE" '
        f'UNIT_MEASURE="INDIVIDUS" UNIT_MULT="{unit_mult}" '
        'TITLE="Population au début du mois - France y compris Mayotte à partir de 2014" '
        'LAST_UPDATE="2026-01-15">'
        f"{observations}</Series></GenericData>"
    ).encode()


WORKBOOK_BUILDERS = {
    DREES_RSA_NATIONAL_SOURCE_ID: national_workbook_bytes,
    DREES_RSA_PROFILE_SOURCE_ID: profile_workbook_bytes,
}


def workbook_bytes(source_id, title_override=None):
    """Create a semantically valid workbook, optionally with a changed title."""
    content = WORKBOOK_BUILDERS[source_id]()
    if title_override is None:
        return content
    book = load_workbook(io.BytesIO(content))
    book["Sommaire"]["A1"] = title_override
    output = io.BytesIO()
    book.save(output)
    book.close()
    return output.getvalue()


class RsaFetchTests(unittest.TestCase):
    def test_fetches_only_strictly_valid_insee_population_series(self):
        source_id = INSEE_POPULATION_SOURCE_ID
        spec = INSEE_RSA_POPULATION_DOWNLOADS[source_id]
        with tempfile.TemporaryDirectory() as directory, patch("requests.Session.get") as get:
            root = Path(directory)
            get.return_value.status_code = 200
            get.return_value.raise_for_status.return_value = None
            get.return_value.headers = {"content-type": "application/xml"}
            get.return_value.url = spec["url"]
            get.return_value.content = population_xml()

            self.assertEqual(fetch_all(root, source_ids=[source_id]), (1, 0))
            record = json.loads((root / "manifest.json").read_text(encoding="utf-8"))["sources"][source_id]
            self.assertEqual(record["source_id"], source_id)
            self.assertEqual(record["source_url"], spec["url"])
            self.assertEqual(record["dataset_url"], spec["dataset_url"])
            self.assertEqual(record["source_release"], "2026-01-15")
            self.assertEqual(record["sha256"], __import__("hashlib").sha256(population_xml()).hexdigest())
            self.assertEqual(record["size_bytes"], len(population_xml()))

            first = record.copy()
            for invalid in (population_xml(unit_mult="0"), population_xml(missing_period="2025-01")):
                get.return_value.content = invalid
                self.assertEqual(fetch_all(root, refresh=True, source_ids=[source_id]), (0, 1))
                current = json.loads((root / "manifest.json").read_text(encoding="utf-8"))["sources"][source_id]
                self.assertEqual(current, first)

    def test_unchanged_refresh_updates_an_outdated_landing_page_link(self):
        source_id = INSEE_POPULATION_SOURCE_ID
        spec = INSEE_RSA_POPULATION_DOWNLOADS[source_id]
        with tempfile.TemporaryDirectory() as directory, patch("requests.Session.get") as get:
            root = Path(directory)
            get.return_value.status_code = 200
            get.return_value.headers = {"content-type": "application/xml"}
            get.return_value.url = spec["url"]
            get.return_value.content = population_xml()
            self.assertEqual(fetch_all(root, source_ids=[source_id]), (1, 0))
            manifest_path = root / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["sources"][source_id]["dataset_url"] = "https://www.insee.fr/fr/statistiques/series/001641607"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            before = manifest["sources"][source_id]
            with self.assertRaisesRegex(ValueError, "provenance changed"):
                load_rsa_population_denominators(root)

            self.assertEqual(fetch_all(root, refresh=True, source_ids=[source_id]), (0, 0))
            after = json.loads(manifest_path.read_text(encoding="utf-8"))["sources"][source_id]
            self.assertEqual(after["dataset_url"], spec["dataset_url"])
            for field in ("path", "sha256", "retrieved_at", "source_release"):
                self.assertEqual(after[field], before[field])
            self.assertTrue(load_rsa_population_denominators(root))

    def test_fetch_archives_valid_eniacrams_csv_with_provenance(self):
        source_id = DREES_RSA_ENIACRAMS_SOURCE_ID
        spec = DREES_RSA_DOWNLOADS[source_id]
        content = eniacrams_csv_bytes(delimiter=",")
        with tempfile.TemporaryDirectory() as directory, patch("requests.Session.get") as get:
            root = Path(directory)
            get.return_value.status_code = 200
            get.return_value.raise_for_status.return_value = None
            get.return_value.headers = {"content-type": "text/csv; charset=utf-8"}
            get.return_value.url = spec["url"]
            get.return_value.content = content

            self.assertEqual(fetch_all(root, source_ids=[source_id]), (1, 0))
            record = json.loads((root / "manifest.json").read_text(encoding="utf-8"))["sources"][source_id]
            self.assertEqual(record["source_id"], source_id)
            self.assertEqual(record["source_url"], spec["url"])
            self.assertEqual(record["dataset_url"], spec["dataset_url"])
            self.assertEqual(record["source_release"], "2024")
            self.assertEqual(record["content_type"], "text/csv; charset=utf-8")
            self.assertTrue((root / record["path"]).is_file())

    def test_validators_distinguish_national_and_profile_workbooks(self):
        for source_id in WORKBOOK_BUILDERS:
            with self.subTest(source_id=source_id):
                validate_rsa_workbook(workbook_bytes(source_id), source_id)

        with self.assertRaises(ValueError):
            validate_rsa_workbook(
                workbook_bytes(DREES_RSA_PROFILE_SOURCE_ID),
                DREES_RSA_NATIONAL_SOURCE_ID,
            )
        with self.assertRaises(ValueError):
            validate_rsa_workbook(b"<html>not a workbook</html>", DREES_RSA_PROFILE_SOURCE_ID)

    def test_fetch_archives_each_valid_workbook_with_provenance(self):
        for source_id in WORKBOOK_BUILDERS:
            with self.subTest(source_id=source_id), tempfile.TemporaryDirectory() as directory, patch(
                "requests.Session.get"
            ) as get:
                root = Path(directory)
                get.return_value.status_code = 200
                get.return_value.raise_for_status.return_value = None
                get.return_value.headers = {
                    "content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                }
                get.return_value.url = DREES_RSA_DOWNLOADS[source_id]["url"]
                get.return_value.content = workbook_bytes(source_id)

                self.assertEqual(fetch_all(root, source_ids=[source_id]), (1, 0))
                record = json.loads((root / "manifest.json").read_text(encoding="utf-8"))["sources"][source_id]
                self.assertTrue(record["sha256"])
                self.assertTrue((root / record["path"]).is_file())
                self.assertEqual(record["license"], "Licence Ouverte v2.0 (Etalab)")
                self.assertEqual(record["source_release"], "2024")

    def test_invalid_refresh_preserves_previous_valid_manifest_record(self):
        source_id = DREES_RSA_NATIONAL_SOURCE_ID
        with tempfile.TemporaryDirectory() as directory, patch("requests.Session.get") as get:
            root = Path(directory)
            get.return_value.status_code = 200
            get.return_value.raise_for_status.return_value = None
            get.return_value.headers = {
                "content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            }
            get.return_value.url = DREES_RSA_DOWNLOADS[source_id]["url"]
            get.return_value.content = workbook_bytes(source_id)
            self.assertEqual(fetch_all(root, source_ids=[source_id]), (1, 0))
            first = json.loads((root / "manifest.json").read_text(encoding="utf-8"))["sources"][source_id]

            for invalid in (
                b"<html>bad response</html>",
                workbook_bytes(DREES_RSA_PROFILE_SOURCE_ID),
                workbook_bytes(source_id, title_override="Changed workbook"),
                national_workbook_bytes(inconsistent_total=True),
            ):
                get.return_value.content = invalid
                self.assertEqual(fetch_all(root, refresh=True, source_ids=[source_id]), (0, 1))
                current = json.loads((root / "manifest.json").read_text(encoding="utf-8"))["sources"][source_id]
                self.assertEqual(current, first)


if __name__ == "__main__":
    unittest.main()
