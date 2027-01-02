"""Sections « Secteurs d’activité » and « Industrie automobile » (PRD economy-sectors, M3)."""

import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from dash import html

import app as dashboard

from france_dashboard import economy_sectors_page as page
from france_dashboard import routing
from france_dashboard.figures import figure_summary
from france_dashboard.sector_pipeline import SECTOR_INDICATORS, load_sector_series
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


def hrefs(component) -> list[str]:
    """Every link target of a Dash component tree."""
    found = [component.href] if getattr(component, "href", None) else []
    children = getattr(component, "children", None)
    items = children if isinstance(children, (list, tuple)) else [children] if children is not None else []
    return found + [href for child in items for href in hrefs(child)]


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

    def test_a_skipped_year_is_not_joined(self):
        # The demo keeps 1995 and the years from 2015 only.
        period = pd.to_numeric(self.data["period"], errors="coerce")
        data = self.data[~period.between(1996, 2014)]
        figure = page.build_car_share_figure(data, page.CAR_VALUE_ADDED_SHARE, "france")
        self.assertEqual([list(trace.x) for trace in figure.data][0], [1995])
        self.assertEqual(len(figure.data), 2)
        trend = page.build_sector_trend(data, "B-E")
        self.assertEqual(len([trace for trace in trend.data if trace.name == "France"]), 2)
        self.assertIn("périodes absentes non reliées", trend.layout.meta["subtitle"])
        self.assertNotIn("absentes", page.build_sector_trend(self.data, "B-E").layout.meta["subtitle"])

    def test_a_skipped_month_is_not_joined(self):
        data = self.data[~(self.data["indicator_id"].eq(page.CAR_PRODUCTION_INDEX) & self.data["period"].eq("2025-05"))]
        figure = page.build_car_index_figure(data)
        self.assertEqual(len([trace for trace in figure.data if trace.legendgroup != "average"]), 2)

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


def flag(data: pd.DataFrame, indicator_id: str, geography_id: str, period: str) -> pd.DataFrame:
    """Copy of the rows with one value replaced by a confidential flag, as Eurostat publishes it."""
    data = data.copy()
    mask = data["indicator_id"].eq(indicator_id) & data["geography_id"].eq(geography_id) & data["period"].eq(period)
    if indicator_id != page.CAR_PRODUCTION_INDEX:
        mask &= data["category"].eq(page.CAR_INDUSTRY)
    data.loc[mask, ["value", "status"]] = [math.nan, "confidentiel"]
    return data


class FlaggedCarValueTests(unittest.TestCase):
    """A value the source does not publish is a gap, never a line drawn across it (PRD D5)."""

    @classmethod
    def setUpClass(cls):
        cls.data = fixture_data()

    def test_a_confidential_year_leaves_a_gap_in_the_line(self):
        data = flag(self.data, page.CAR_VALUE_ADDED_SHARE, "FR", "2010")
        figure = page.build_car_share_figure(data, page.CAR_VALUE_ADDED_SHARE, "france")
        (france,) = figure.data
        points = dict(zip(france.x, france.y))
        self.assertIn(2010, points)
        self.assertTrue(math.isnan(points[2010]))
        self.assertFalse(france.connectgaps)
        self.assertIn("non publiées", figure.layout.meta["subtitle"])

    def test_a_confidential_latest_year_reads_non_publie_in_the_table(self):
        data = flag(self.data, page.CAR_VALUE_ADDED_SHARE, "FR", "2024")
        table = texts(page.car_table(data, "france"))
        self.assertIn("2024", table)
        self.assertIn("non publié (confidentiel)", table)
        self.assertNotIn("2023", table)

    def test_a_confidential_month_keeps_36_calendar_months(self):
        data = flag(self.data, page.CAR_PRODUCTION_INDEX, "FR", "2025-05")
        rows = page.index_window(data)
        self.assertEqual((rows["period"].iloc[0], rows["period"].iloc[-1]), ("2023-11", "2026-10"))
        self.assertEqual(sorted(page.full_year_averages(rows)), [2024])  # 2025 lacks a month

    def test_the_share_keeps_two_decimals_and_the_total_in_the_table(self):
        table = texts(page.car_table(self.data, "france"))
        self.assertIn("0,57", table)
        self.assertIn("Valeur ajoutée totale", table)
        self.assertIn("Emploi total", table)

    def test_each_car_dataset_gives_its_own_update_date(self):
        text = page.car_releases(self.data)
        for label in ("valeur ajoutée", "emploi", "indice mensuel"):
            self.assertIn(label, text)
        self.assertIn(page.car_releases(self.data), texts(page.car_layout(self.data, COLORS)))


class EmptyDataTests(unittest.TestCase):
    def test_no_row_for_the_chosen_countries(self):
        data = fixture_data()
        data = data[~data["geography_id"].eq("FR")]
        self.assertFalse(page.build_car_share_figure(data, page.CAR_VALUE_ADDED_SHARE, "france").data)
        self.assertFalse(page.build_sector_trend(data[data["geography_id"].eq("XX")], "B-E").data)

    def test_rows_without_optional_columns(self):
        data = fixture_data().drop(columns=["break_id"])
        self.assertTrue(page.build_car_share_figure(data, page.CAR_VALUE_ADDED_SHARE, "voisins").data)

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


class AppWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = fixture_data()

    def test_the_callbacks_follow_the_controls(self):
        with patch.object(dashboard, "DATA", self.data):
            self.assertIn("Construction", dashboard.update_sector_chart("F").layout.meta["title"])
            value_added, employment, table = dashboard.update_car_charts("france")
        self.assertEqual({trace.name for trace in value_added.data}, {"France"})
        self.assertEqual({trace.name for trace in employment.data}, {"France"})
        self.assertNotIn("Allemagne", texts(table))

    def test_the_downloads_keep_status_break_and_release(self):
        with patch.object(dashboard, "DATA", self.data):
            for indicator_id in SECTOR_INDICATORS:
                frame = dashboard._download_indicator(indicator_id)  # pylint: disable=protected-access
                self.assertFalse(frame.empty, indicator_id)
                for column in ("status", "break_id", "source_release"):
                    self.assertIn(column, frame, indicator_id)

    def test_see_also_links_both_ways(self):
        sectors = texts(dashboard.BLOCK_BUILDERS[("economie", "secteurs")]())
        self.assertIn("page International", sectors)
        self.assertIn("construction", sectors)
        self.assertIn(routing.page_path("international", "economie"), hrefs(dashboard.BLOCK_BUILDERS[("economie", "secteurs")]()))
        _, _, note = dashboard.update_international_view("international_industry_value_added_gdp", ["FR"], None)
        self.assertIn("page Économie", texts(note))
        self.assertIn(routing.page_path("economie", "secteurs"), hrefs(note))


if __name__ == "__main__":
    unittest.main()
