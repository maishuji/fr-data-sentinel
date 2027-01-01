"""Sections « Secteurs d’activité » and « Industrie automobile » (PRD economy-sectors, M3)."""

import json
import math
import tempfile
import unittest
from pathlib import Path

import pandas as pd
from dash import html

from france_dashboard import economy_sectors_page as page
from france_dashboard import routing
from france_dashboard.figures import figure_summary
from france_dashboard.sector_pipeline import load_sector_series
from france_dashboard.sources import SECTOR_EUROSTAT_SERIES

FIXTURES = Path(__file__).parent / "fixtures" / "eurostat_sectors"
COLORS = {"blue": "#135c8c", "muted": "#586b7c", "line": "#d9e1e7"}


def fixture_data() -> pd.DataFrame:
    """Gold-like rows built from the frozen Eurostat responses."""
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        sources = {}
        for source_id in SECTOR_EUROSTAT_SERIES:
            (root / f"{source_id}.json").write_text((FIXTURES / f"{source_id}.json").read_text(encoding="utf-8"),
                                                    encoding="utf-8")
            sources[source_id] = {"path": f"{source_id}.json"}
        (root / "manifest.json").write_text(json.dumps({"sources": sources}), encoding="utf-8")
        frame = load_sector_series(root)[0]
    # The app reads Gold as text, like the CSV.
    return frame.astype({"period": str})


def texts(component) -> str:
    """All the text of a Dash component tree."""
    if isinstance(component, (str, int, float)):
        return str(component)
    children = getattr(component, "children", None)
    if children is None:
        return ""
    items = children if isinstance(children, (list, tuple)) else [children]
    return " ".join(texts(child) for child in items)


class SectorSectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = fixture_data()

    def test_the_bars_compare_the_latest_year_with_1995(self):
        figure = page.build_sector_bars(self.data)
        base, latest = figure.data
        self.assertEqual((base.name, latest.name), ("1995", "2025"))
        self.assertEqual(len(latest.y), 10)  # the ten sectors; manufacturing stays inside industry
        self.assertNotIn(page.SHORT_LABELS["C"], latest.y)
        self.assertIn("Immobilier", latest.y)  # short enough for a phone
        self.assertIn(page.SECTOR_LABELS["L"], [row[1] for row in latest.customdata])  # full name on hover
        self.assertEqual(list(latest.x), sorted(latest.x))
        self.assertTrue(base.marker.pattern.shape)  # told apart by a hatch, not by colour alone
        self.assertIn("valeur ajoutée", figure.layout.meta["title"])
        self.assertNotIn("PIB", figure.layout.meta["title"])

    def test_the_trend_shows_france_and_the_eu(self):
        figure = page.build_sector_trend(self.data, "B-E")
        self.assertEqual({trace.name for trace in figure.data}, {"France", "Union européenne (27 pays)"})
        self.assertIn("1995–2025", figure.layout.meta["subtitle"])

    def test_an_unknown_sector_falls_back_to_industry(self):
        self.assertIn("Industrie", page.build_sector_trend(self.data, "ZZ").layout.meta["title"])

    def test_the_table_lists_every_sector_with_both_years(self):
        table = texts(page.sector_table(self.data))
        for label in page.SECTOR_LABELS.values():
            self.assertIn(label, table)
        self.assertIn("France 1995", table)
        self.assertIn("UE 27 2025", table)

    def test_a_flagged_value_without_number_reads_non_publie(self):
        data = self.data.copy()
        mask = data["indicator_id"].eq(page.SECTOR_SHARE) & data["geography_id"].eq("FR") & data["category"].eq("C") \
            & data["period"].eq("1995")
        data.loc[mask, ["value", "status"]] = [math.nan, "confidentiel"]
        self.assertIn("non publié (confidentiel)", texts(page.sector_table(data)))


class CarSectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = fixture_data()

    def test_the_value_added_share_compares_four_countries(self):
        figure = page.build_car_share_figure(self.data, page.CAR_VALUE_ADDED_SHARE, "voisins")
        self.assertEqual({trace.name for trace in figure.data}, {"France", "Allemagne", "Espagne", "Italie"})
        self.assertEqual(figure.layout.meta["title"], "Part de la fabrication automobile dans la valeur ajoutée")
        summary = figure_summary(figure)
        self.assertIn("France\u202f: 1,17 (1995), 0,57 (2024)", summary)

    def test_a_break_splits_the_line(self):
        figure = page.build_car_share_figure(self.data, page.CAR_VALUE_ADDED_SHARE, "voisins")
        self.assertEqual(len([trace for trace in figure.data if trace.name == "Italie"]), 2)

    def test_france_alone(self):
        figure = page.build_car_share_figure(self.data, page.CAR_EMPLOYMENT_SHARE, "france")
        self.assertEqual({trace.name for trace in figure.data}, {"France"})
        self.assertIn("l’emploi", figure.layout.meta["title"])

    def test_the_index_shows_36_months_and_full_year_averages_only(self):
        rows = page.index_window(self.data)
        self.assertEqual(len(rows), 36)
        self.assertEqual((rows["period"].iloc[0], rows["period"].iloc[-1]), ("2023-11", "2026-10"))
        averages = page.full_year_averages(rows)
        self.assertEqual(sorted(averages), [2024, 2025])  # 2023 (two months) and 2026 (ten) are part-years
        figure = page.build_car_index_figure(self.data)
        self.assertEqual(len([trace for trace in figure.data if trace.legendgroup == "average"]), 2)

    def test_the_index_note_gives_the_last_month_and_a_year_before(self):
        note = texts(page.index_note(self.data))
        self.assertIn("octobre 2026", note)
        self.assertIn("98,7", note)
        self.assertIn("octobre 2025 : 101,8", note)

    def test_the_table_gives_the_latest_year_of_each_country(self):
        table = texts(page.car_table(self.data, "voisins"))
        for country in ("France", "Allemagne", "Espagne", "Italie"):
            self.assertIn(country, table)
        self.assertIn("provisoire", table)

    def test_the_layout_states_the_scope(self):
        text = texts(page.car_layout(self.data, COLORS))
        for phrase in ("division C29", "intérimaires", "Insee Première n° 2083", "licence ouverte",
                       "confidentielle depuis 2015"):
            self.assertIn(phrase, text)


class EmptyDataTests(unittest.TestCase):
    def test_every_builder_survives_without_data(self):
        empty = pd.DataFrame()
        for figure in (page.build_sector_bars(empty), page.build_sector_trend(empty, "B-E"),
                       page.build_car_share_figure(empty, page.CAR_VALUE_ADDED_SHARE, "voisins"),
                       page.build_car_index_figure(empty)):
            self.assertFalse(figure.data)
        for component in (page.sector_table(empty), page.car_table(empty, "voisins"), page.index_note(empty)):
            self.assertIsInstance(component, html.P)


class RoutingTests(unittest.TestCase):
    def test_the_economy_page_has_the_two_sections_after_indicators(self):
        economy = next(candidate for candidate in routing.PAGES if candidate.slug == "economie")
        self.assertEqual([section.slug for section in economy.sections], ["indicateurs", "secteurs", "automobile"])
        self.assertEqual([section.control for section in economy.sections][1:], ["sector-code", "car-comparison"])


if __name__ == "__main__":
    unittest.main()
