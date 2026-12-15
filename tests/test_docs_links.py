"""Relative links in the landing page and its companion pages."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ReadmeLinkTests(unittest.TestCase):
    def test_relative_links_resolve(self):
        pages = [ROOT / "README.md", ROOT / "docs" / "data-coverage.md", ROOT / "docs" / "operations.md",
                 ROOT / "demo" / "README.md"]
        for page in pages:
            for target in re.findall(r"\]\(([^)\s]+)\)", page.read_text(encoding="utf-8")):
                if not re.match(r"[a-z]+:|#", target):
                    path = page.parent / target.split("#")[0]
                    self.assertTrue(path.exists(), f"{page.name}: {target}")


if __name__ == "__main__":
    unittest.main()
