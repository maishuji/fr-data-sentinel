"""Validate and archive the two audited DREES RSA workbooks."""

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from openpyxl import load_workbook
from test_rsa_pipeline import national_workbook_bytes, profile_workbook_bytes

from france_dashboard.fetch import fetch_all
from france_dashboard.rsa_pipeline import (
    DREES_RSA_NATIONAL_SOURCE_ID,
    DREES_RSA_PROFILE_SOURCE_ID,
    validate_rsa_workbook,
)
from france_dashboard.sources import DREES_RSA_DOWNLOADS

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
