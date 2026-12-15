import unittest

import pandas as pd

from france_dashboard.filosofi_page import build_filosofi_figure, filosofi_national_summary, filosofi_rows, filosofi_source_note


COLORS = {"blue": "#296b8c", "muted": "#586b7c", "line": "#d9e1e7"}


class FilosofiUITests(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame([
            {"indicator_id": "filosofi_poverty_rate", "period": "2023", "geography_id": "FRANCE-FM", "geography_name": "France métropolitaine", "value": 15.9, "unit": "%"},
            {"indicator_id": "filosofi_poverty_rate", "period": "2023", "geography_id": "REG-76", "geography_name": "Occitanie", "value": 18.6, "unit": "%"},
            {"indicator_id": "filosofi_poverty_rate", "period": "2023", "geography_id": "DEP-31", "geography_name": "Département 31", "value": 15.9, "unit": "%"},
        ])

    def test_chart_and_export_rows_share_the_selected_geography_level(self):
        rows = filosofi_rows(self.data, "filosofi_poverty_rate", "REG")
        figure = build_filosofi_figure(self.data, "filosofi_poverty_rate", "REG", COLORS)
        self.assertEqual(list(figure.data[0].y), rows["geography_name"].tolist())
        self.assertEqual(rows["geography_id"].tolist(), ["REG-76"])
        self.assertTrue(filosofi_rows(self.data, "filosofi_poverty_rate", "COM").empty)

    def test_national_summary_and_source_note_surface_vintage_and_break(self):
        summary = filosofi_national_summary(self.data, "filosofi_poverty_rate", COLORS)
        self.assertIn("15,9 %", str(summary))
        self.assertIn("Filosofi 2", str(filosofi_source_note()))
        note = str(filosofi_source_note())
        self.assertIn("rupture méthodologique", note)
        self.assertIn("Licence Ouverte", note)
        self.assertIn("Source : Insee", note)

    def test_empty_input_returns_explanatory_figure(self):
        figure = build_filosofi_figure(pd.DataFrame(), "filosofi_poverty_rate", "REG", COLORS)
        self.assertIn("Données Filosofi", figure.layout.title.text)


if __name__ == "__main__":
    unittest.main()
