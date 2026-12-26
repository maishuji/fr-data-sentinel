"""Documentation stays navigable and in step with the code (docs/README.md, "Keeping the documentation current")."""

import re
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote

from france_dashboard import routing

ROOT = Path(__file__).resolve().parents[1]
# Fenced code blocks, with backticks or tildes, indented by up to three spaces.
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,}).*?^ {0,3}\1", re.S | re.M)
# Inline links, with an optional title or angle brackets, and reference definitions.
LINK = re.compile(r"\]\(<?([^)\s>]+)>?(?:\s+[\"'(][^)]*)?\)|^ {0,3}\[[^\]]+\]:\s*<?([^\s>]+)>?", re.M)


def pages() -> list[Path]:
    """Every Markdown page in the repository, outside data and environments."""
    def kept(path: Path) -> bool:
        parts = path.relative_to(ROOT).parts
        return not any(part.startswith(".") or part in {"venv", "data", "node_modules"} for part in parts[:-1])
    return sorted(path for path in ROOT.rglob("*.md") if kept(path))


def links(page: Path) -> list[str]:
    """Relative link targets and same-page anchors, ignoring code blocks and web addresses."""
    text = FENCE.sub("", page.read_text(encoding="utf-8"))
    targets = [inline or reference for inline, reference in LINK.findall(text)]
    return [target for target in targets if not re.match(r"[a-z]+:", target)]


def anchors(page: Path) -> set[str]:
    """Heading anchors as GitHub builds them: lower case, punctuation dropped, spaces to hyphens,
    and "-1", "-2"… after a repeated heading."""
    headings = re.findall(r"^ {0,3}#+ (.+?)#*$", FENCE.sub("", page.read_text(encoding="utf-8")), re.M)
    found, seen = set(), {}
    for heading in headings:
        slug = re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")
        found.add(slug if slug not in seen else f"{slug}-{seen[slug]}")
        seen[slug] = seen.get(slug, 0) + 1
    return found


class HelperTests(unittest.TestCase):
    def test_link_forms_and_fences(self):
        with tempfile.TemporaryDirectory() as folder:
            self._check(Path(folder) / "page.md")

    def _check(self, page: Path):
        page.write_text("[a](one.md \"title\") [b](<two.md>)\n[c]: three.md\n  ~~~\n[d](four.md)\n  ~~~\n"
                        "# Same\n# Same\n", encoding="utf-8")
        self.assertEqual(links(page), ["one.md", "two.md", "three.md"])
        self.assertEqual(anchors(page), {"same", "same-1"})


class DocumentationLinkTests(unittest.TestCase):
    def test_relative_links_resolve(self):
        for page in pages():
            for target in links(page):
                with self.subTest(page=str(page.relative_to(ROOT)), target=target):
                    path, _, anchor = target.partition("#")
                    resolved = page.parent / path if path else page
                    self.assertTrue(resolved.exists())
                    if anchor and resolved.suffix == ".md":
                        self.assertIn(unquote(anchor), anchors(resolved))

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

    def test_readme_sections_start_with_getting_started(self):
        text = FENCE.sub("", (ROOT / "README.md").read_text(encoding="utf-8"))
        sections = re.findall(r"^## (.+)$", text, re.M)
        self.assertEqual(sections, ["Getting Started", "Overview", "Installation", "Usage",
                                    "Development / Testing", "Contributing", "License"])


if __name__ == "__main__":
    unittest.main()
