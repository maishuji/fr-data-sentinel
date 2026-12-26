"""Documentation stays navigable and in step with the code (docs/README.md, "Keeping the documentation current")."""

import re
import unittest
from pathlib import Path

from france_dashboard import routing

ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"^```.*?^```", re.S | re.M)
LINK = re.compile(r"\]\(([^)\s]+)\)")


def pages() -> list[Path]:
    """Every Markdown page in the repository, outside data and environments."""
    def kept(path: Path) -> bool:
        parts = path.relative_to(ROOT).parts
        return not any(part.startswith(".") or part in {"venv", "data", "node_modules"} for part in parts[:-1])
    return sorted(path for path in ROOT.rglob("*.md") if kept(path))


def links(page: Path) -> list[str]:
    """Relative link targets and same-page anchors, ignoring code blocks and web addresses."""
    text = FENCE.sub("", page.read_text(encoding="utf-8"))
    return [target for target in LINK.findall(text) if not re.match(r"[a-z]+:", target)]


def anchors(page: Path) -> set[str]:
    """Heading anchors as GitHub builds them: lower case, punctuation dropped, spaces to hyphens."""
    headings = re.findall(r"^#+ (.+)$", FENCE.sub("", page.read_text(encoding="utf-8")), re.M)
    return {re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-") for heading in headings}


class DocumentationLinkTests(unittest.TestCase):
    def test_relative_links_resolve(self):
        for page in pages():
            for target in links(page):
                with self.subTest(page=str(page.relative_to(ROOT)), target=target):
                    path, _, anchor = target.partition("#")
                    resolved = page.parent / path if path else page
                    self.assertTrue(resolved.exists())
                    if anchor and resolved.suffix == ".md":
                        self.assertIn(anchor, anchors(resolved))

    def test_every_docs_page_is_in_the_index(self):
        index = ROOT / "docs" / "README.md"
        listed = {(index.parent / target.split("#")[0]).resolve() for target in links(index) if not target.startswith("#")}
        for page in (ROOT / "docs").rglob("*.md"):
            if page.parent.name != "adr" or page.name == "README.md":
                with self.subTest(page=str(page.relative_to(ROOT))):
                    self.assertTrue(page == index or page.resolve() in listed)

    def test_every_adr_is_in_the_adr_index(self):
        index = ROOT / "docs" / "adr" / "README.md"
        listed = set(links(index))
        for record in index.parent.glob("[0-9]*.md"):
            with self.subTest(record=record.name):
                self.assertIn(record.name, listed)

    def test_readme_coverage_lists_every_tab(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        coverage = text.split("### Coverage", 1)[1].split("\n#", 1)[0]
        rows = [line.split("|")[1].strip() for line in coverage.splitlines() if line.startswith("| ")]
        rows = [row for row in rows if row not in {"Tab", "---"}]
        self.assertEqual(rows, [page.label for page in routing.PAGES])

    def test_readme_starts_with_getting_started(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        sections = re.findall(r"^## (.+)$", text, re.M)
        self.assertEqual(sections, ["Getting Started", "Overview", "Installation", "Usage",
                                    "Development / Testing", "Contributing", "License"])


if __name__ == "__main__":
    unittest.main()
