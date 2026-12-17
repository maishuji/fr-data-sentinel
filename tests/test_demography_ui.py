"""UI regressions for the demographic multisource profile (no ingestion)."""
import unittest
from unittest.mock import patch

import pandas as pd

import app as dashboard
from france_dashboard.figures import format_number
from france_dashboard.international_page import international_source_note, international_table, section_indicator_options
from france_dashboard.international_view import (
    DEMOGRAPHY_COUNTRIES, build_international_figure, international_rows,
    latest_comparison_rows, latest_period,
)


RATE = "international_birth_rate"
COLORS = dashboard.COLORS


def snapshot():
    """Deliberately unequal coverage with one gap and one source break."""
    records = []
    for code, years, source in (
        ("FR", [2020, 2021, 2023, 2024], "world_bank_wdi"),
        ("DE", [2020, 2021, 2023], "world_bank_wdi"),
        ("TW", [2020, 2021, 2023, 2024, 2025], "taiwan_moi"),
    ):
        for year in years:
            records.append({"indicator_id": RATE, "geography_id": code,
                            "geography_name": "obsolete TW label" if code == "TW" else code,
                            "source_entity": "obsolete TW source" if code == "TW" else code,
                            "comparison_group": "international", "period": str(year),
                            "value": 9.892 if year != 2020 else 0.0,
                            "source_id": source, "status": "published", "source_release": "2026",
                            "break_id": "break" if year == 2024 else "", "comparability": "limited"})
    return pd.DataFrame(records)


class DemographyUITests(unittest.TestCase):
    def test_section_defaults_to_rate_and_keeps_nine_countries_without_data(self):
        options, indicator = section_indicator_options("demography")
        self.assertEqual(indicator, RATE)
        self.assertEqual(len(options), 6)
        self.assertTrue(all(option["title"] == option["label"] for option in options))
        with patch.object(dashboard, "DATA", pd.DataFrame()):
            countries, selected = dashboard.update_international_country_options("all", "demography")
        self.assertEqual(set(selected), set(DEMOGRAPHY_COUNTRIES))
        self.assertIn({"label": "Taiwan (ROC)", "value": "TW", "title": "Taiwan (ROC)"}, countries)

    def test_international_indicator_labels_use_french_terminology(self):
        options, _ = section_indicator_options("existing")
        labels = {option["label"] for option in options}
        self.assertIn("PIB par habitant (PPA)", labels)
        self.assertIn("Croissance du PIB", labels)
        self.assertNotIn("GDP per capita (PPP)", labels)

    def test_latest_common_year_depends_on_selected_countries_and_range(self):
        data = snapshot()
        self.assertEqual(latest_period(data, RATE, ["FR", "DE", "TW"]), "2023")
        self.assertEqual(latest_period(data, RATE, ["FR", "TW"]), "2024")
        self.assertEqual(latest_period(data, RATE, ["FR", "TW"], [2000, 2021]), "2021")
        self.assertIsNone(latest_period(data, RATE, ["FR", "JP"]))
        self.assertIsNone(latest_period(data, RATE, []))
        self.assertEqual(latest_period(data, RATE, ["FR", "DE"], [2020, 2020]), "2020")

    def test_no_fallback_to_each_countrys_latest_year(self):
        rows = latest_comparison_rows(snapshot(), RATE, ["FR", "DE"], None)
        self.assertEqual(set(rows.period), {"2023"})
        rows = latest_comparison_rows(snapshot(), RATE, ["FR", "DE"], "2024")
        self.assertEqual(list(rows.geography_id), ["FR"])
        self.assertTrue(latest_comparison_rows(snapshot(), RATE, ["FR", "JP"], None).empty)

    def test_table_reports_missing_and_preserves_rate_precision(self):
        table = international_table(snapshot(), RATE, ["FR", "DE", "TW"], "2024", format_number, COLORS)
        text = str(table)
        self.assertIn("Allemagne", text)
        self.assertIn("Indisponible", text)
        self.assertIn("9,892", text)
        self.assertIn("Taiwan (ROC)", text)
        self.assertNotIn("obsolete TW", text)
        self.assertIn("taiwan_moi", text)

    def test_curves_split_at_gaps_and_breaks_and_filter_range(self):
        figure = build_international_figure(snapshot(), RATE, ["FR"], [2020, 2024])
        self.assertEqual([list(trace.x) for trace in figure.data], [[2020, 2021], [2023], [2024]])
        self.assertTrue(all(not trace.connectgaps for trace in figure.data))
        self.assertIn("World Bank", str(figure.data[0].customdata))
        self.assertIn("rupture de série", str(figure.data[2].customdata))
        figure = build_international_figure(snapshot(), RATE, ["TW"], [2024, 2025])
        self.assertEqual(list(figure.data[0].x), [2024, 2025])
        self.assertEqual(figure.data[0].name, "Taiwan (ROC)")

    def test_multisource_notes_use_actual_row_sources(self):
        note = str(international_source_note(snapshot(), RATE, ["FR", "TW"], COLORS))
        self.assertIn("world_bank_wdi", note)
        self.assertIn("taiwan_moi", note)
        self.assertIn("https://www.moi.gov.tw", note)
        tw_only = str(international_source_note(snapshot(), RATE, ["TW"], COLORS))
        self.assertNotIn("world_bank_wdi", tw_only)

    def test_missing_volumes_are_explicit_even_when_snapshot_has_only_rates(self):
        table = international_table(snapshot(), "international_births", list(DEMOGRAPHY_COUNTRIES), None,
                                    lambda value, digits: str(value), COLORS)
        text = str(table)
        self.assertIn("Aucune année commune", text)
        self.assertIn("Japon", text)
        self.assertIn("Corée du Sud", text)
        self.assertIn("Taiwan (ROC)", text)

    def test_null_observation_is_missing_not_zero_or_common_year(self):
        data = snapshot()
        data.loc[data.geography_id.eq("DE") & data.period.eq("2023"), "value"] = None
        self.assertEqual(latest_period(data, RATE, ["FR", "DE"]), "2021")
        rows = latest_comparison_rows(data, RATE, ["FR", "DE"], "2023")
        self.assertEqual(list(rows.geography_id), ["FR"])

    def test_natural_change_marks_zero_and_keeps_negative_values(self):
        data = snapshot()
        data["indicator_id"] = "international_natural_change_rate"
        data["value"] = -2.87
        figure = build_international_figure(data, "international_natural_change_rate", ["TW"])
        self.assertTrue(all(value < 0 for trace in figure.data for value in trace.y))
        self.assertEqual(figure.layout.shapes[0].y0, 0)

    def test_export_normalizes_tw_entity_and_filters_years(self):
        data = snapshot()
        with patch.object(dashboard, "DATA", data):
            result = dashboard.download_international(1, RATE, ["TW"], [2024, 2024])
        self.assertIn("Taiwan (ROC)", result["content"])
        self.assertNotIn("obsolete TW", result["content"])
        self.assertNotIn("2025", result["content"])
        self.assertTrue(international_rows(data, RATE, []).empty)


if __name__ == "__main__":
    unittest.main()
