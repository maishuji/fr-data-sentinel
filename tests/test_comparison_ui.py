"""Regression tests for the symmetric comparison page."""

import unittest
from io import StringIO
from unittest.mock import patch

import pandas as pd
from dash import no_update

import app as dashboard
from app import _comparison_page, _latest_card
from france_dashboard.analysis import SAME_SERIES_MESSAGE, build_comparison_frame

GDP, EMPLOYMENT, TITLES, SAFETY = "real_gdp_per_capita", "employment_rate", "first_residence_titles", "recorded_safety"


def _rows(indicator_id, values, **extra):
    return [
        {"indicator_id": indicator_id, "period": year, "geography_id": "FR", "geography_name": "France",
         "value": value, "unit": "u", "source_id": "s", "source_release": "r", "retrieved_at": "2026-01-01",
         "status": "published", "break_id": "", "notes": "", "category": "", "count": None, "count_unit": "", **extra}
        for year, value in values.items()
    ]


def _data():
    frame = pd.DataFrame(
        _rows(GDP, {"2022": 100, "2023": 110, "2024": 120})
        + _rows(EMPLOYMENT, {"2022": 50, "2023": 60, "2024": 55})
        + _rows(TITLES, {"2022": 10, "2023": 20, "2024": 30})
        + _rows(SAFETY, {"2022": 2, "2023": 3, "2024": 4}, category="Homicides", count=8, count_unit="Victime")
    )
    frame.loc[frame["indicator_id"].eq(TITLES) & frame["period"].eq("2024"), "break_id"] = "coverage"
    frame.loc[frame["indicator_id"].eq(GDP) & frame["period"].eq("2023"), "status"] = "provisoire"
    return frame


def _find(component, component_id):
    if getattr(component, "id", None) == component_id:
        return component
    children = getattr(component, "children", None)
    for child in children if isinstance(children, (list, tuple)) else [children]:
        found = _find(child, component_id) if hasattr(child, "to_plotly_json") else None
        if found is not None:
            return found
    return None


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        patcher = patch.object(dashboard, "DATA", _data())
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_homicide_rates_use_the_safety_page_unit_per_100000(self):
        regional = pd.DataFrame(_rows(SAFETY, {"2022": 0.012, "2023": 0.013}, category="Homicides",
                                      unit="victimes pour 1 000 habitants", geography_id="84",
                                      geography_name="Auvergne-Rhône-Alpes"))
        national = pd.DataFrame(_rows("homicide_victims_rate", {"2022": 1.4, "2023": 1.45},
                                      unit="victimes pour 100 000 habitants"))
        data = pd.concat([_data(), regional, national], ignore_index=True)
        frame, label, _, _ = build_comparison_frame(data, SAFETY, GDP, "Homicides", "84", "rate")
        self.assertEqual(frame["series_a_value"].round(6).tolist(), [1.2, 1.3])
        self.assertTrue(label.endswith("victimes pour 100 000 habitants"))
        frame, label, _, _ = build_comparison_frame(data, SAFETY, GDP, "Homicides", "FR", "rate")
        self.assertEqual(frame["series_a_value"].tolist(), [1.4, 1.45])
        self.assertTrue(label.endswith("victimes pour 100 000 habitants"))
        frame, label, _, _ = build_comparison_frame(data, SAFETY, GDP, "Homicides", "FR", "count")
        self.assertEqual(frame["series_a_value"].tolist(), [8, 8, 8])
        self.assertTrue(label.endswith("Victime"))

    def test_stops_before_a_change_of_definition_on_either_side(self):
        data = _data()
        changed = data["indicator_id"].eq(EMPLOYMENT) & data["period"].eq("2024")
        data.loc[changed, "status"] = "définition différente"
        for pair in ((GDP, EMPLOYMENT), (EMPLOYMENT, GDP)):
            with self.subTest(pair=pair):
                frame, _, _, note = build_comparison_frame(data, *pair)
                self.assertEqual(frame["period"].tolist(), ["2022", "2023"])
                self.assertIn("un changement de définition en 2024", note)
                self.assertFalse(any("definition_change" in column for column in frame))

    def test_selectors_are_symmetric_with_a_neutral_default(self):
        page = _comparison_page()
        side_a, side_b = _find(page, "comparison-series-a"), _find(page, "comparison-series-b")

        self.assertEqual(side_a.options, side_b.options)
        self.assertEqual((side_a.value, side_b.value), (GDP, EMPLOYMENT))
        values = {option["value"] for option in side_a.options}
        self.assertLessEqual({GDP, EMPLOYMENT, TITLES, SAFETY, "foreign_population_share"}, values)
        text = str(page)
        self.assertIn("ne démontre pas un lien de cause à effet", text)
        self.assertNotIn("Mesure migratoire", text)
        self.assertNotIn("Résultat à comparer", text)

    def test_swapping_sides_swaps_the_result(self):
        for other in (TITLES, SAFETY):
            with self.subTest(other=other):
                forward, label_a, label_b, note = build_comparison_frame(_data(), GDP, other)
                backward, swapped_a, swapped_b, swapped_note = build_comparison_frame(_data(), other, GDP)
                self.assertEqual((label_a, label_b, note), (swapped_b, swapped_a, swapped_note))
                self.assertEqual(forward["series_a_index"].tolist(), backward["series_b_index"].tolist())
                self.assertEqual(forward["series_b_index"].tolist(), backward["series_a_index"].tolist())

    def test_break_on_either_side_limits_the_comparison(self):
        for pair in ((GDP, TITLES), (TITLES, GDP)):
            with self.subTest(pair=pair):
                comparison, _, _, note = build_comparison_frame(_data(), *pair)
                self.assertEqual(comparison["period"].tolist(), ["2022", "2023"])
                self.assertIn("rupture en 2024", note)

    def test_same_series_is_explained_and_not_exported(self):
        for indicator_id in (GDP, SAFETY):
            with self.subTest(indicator_id=indicator_id):
                figure, note = dashboard.update_comparison_chart(indicator_id, indicator_id, "Homicides", "FR", "rate")
                title = figure.layout.title.text.replace("<br>", " ").replace("\u00a0", " ")
                self.assertEqual(title, SAME_SERIES_MESSAGE)
                self.assertIn(SAME_SERIES_MESSAGE, str(note))
                self.assertIs(
                    dashboard.download_comparison(1, indicator_id, indicator_id, "Homicides", "FR", "rate"), no_update
                )

    def test_safety_controls_show_for_either_side(self):
        for pair, display in (((GDP, EMPLOYMENT), "none"), ((SAFETY, GDP), "block"), ((GDP, SAFETY), "block")):
            with self.subTest(pair=pair):
                self.assertEqual(dashboard.toggle_crime_controls(*pair), ({"display": display},) * 3)

    def test_export_matches_chart_and_notes_keep_provisional_status(self):
        arguments = (GDP, SAFETY, "Homicides", "FR", "count")
        figure, note = dashboard.update_comparison_chart(*arguments)
        payload = dashboard.download_comparison(1, *arguments)
        exported = pd.read_csv(StringIO(payload["content"]))

        for trace, column in zip(figure.data, ("series_a_index", "series_b_index")):
            self.assertEqual(exported["period"].astype(str).tolist(), list(trace.x))
            for exported_value, shown_value in zip(exported[column], trace.y):
                self.assertAlmostEqual(exported_value, shown_value)
        self.assertEqual(exported["series_b_value"].tolist(), [8, 8, 8])
        self.assertEqual(payload["filename"], f"comparison_{GDP}_{SAFETY}_homicides_FR.csv")
        self.assertIn("provisoire (2023)", str(note))
        self.assertIn("ne démontre pas un lien de cause à effet", str(note))

    def test_overview_card_names_homicides_with_a_plural_unit(self):
        card = str(_latest_card(SAFETY, category="Homicides"))
        self.assertIn("Homicides", card)
        self.assertIn("victimes · 2024", card)


if __name__ == "__main__":
    unittest.main()
