"""CLI coverage for strict and explicitly partial local data preparation."""

import unittest
from unittest.mock import patch

import pandas as pd

from scripts.prepare_data import main


class PrepareCliTests(unittest.TestCase):
    def test_requires_complete_publication_sources_by_default(self):
        with (
            patch("sys.argv", ["prepare_data.py"]),
            patch("scripts.prepare_data.prepare_data", return_value=pd.DataFrame({"indicator_id": ["fixture"]})) as prepare,
        ):
            self.assertEqual(main(), 0)
        prepare.assert_called_once_with(require_camme=True, require_drees=True, require_rsa=True)

    def test_missing_camme_archive_fails_the_command(self):
        with (
            patch("sys.argv", ["prepare_data.py"]),
            patch("scripts.prepare_data.prepare_data", side_effect=FileNotFoundError("Camme archive missing")),
        ):
            self.assertEqual(main(), 1)

    def test_partial_mode_is_explicit(self):
        with (
            patch("sys.argv", ["prepare_data.py", "--allow-partial"]),
            patch("scripts.prepare_data.prepare_data", return_value=pd.DataFrame({"indicator_id": ["fixture"]})) as prepare,
        ):
            self.assertEqual(main(), 0)
        prepare.assert_called_once_with(require_camme=False, require_drees=False, require_rsa=False)


if __name__ == "__main__":
    unittest.main()
