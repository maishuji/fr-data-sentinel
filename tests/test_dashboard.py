import unittest

import pandas as pd

from app import DATASET_METADATA, _series_figure, app
from france_dashboard.international_view import build_international_figure


class DashboardTests(unittest.TestCase):
    def test_series_chart_uses_numeric_years_and_splits_at_source_break(self):
        frame = pd.DataFrame(
            [
                {"indicator_id": "immigrant_population_share", "period": "2022", "geography_id": "FR", "value": 10.3, "break_id": ""},
                {"indicator_id": "immigrant_population_share", "period": "2023", "geography_id": "FR", "value": 10.7, "break_id": ""},
                {
                    "indicator_id": "immigrant_population_share",
                    "period": "2024",
                    "geography_id": "FR",
                    "value": 9.8,
                    "break_id": "insee_population_census_2024",
                },
            ]
        )

        figure = _series_figure("immigrant_population_share", frame)

        self.assertEqual(len(figure.data), 2)
        self.assertEqual(list(figure.data[0].x), [2022, 2023])
        self.assertEqual(list(figure.data[1].x), [2024])
        self.assertEqual(figure.layout.xaxis.tickformat, ".0f")
        self.assertEqual(len(figure.layout.shapes), 1)
        self.assertEqual(figure.layout.shapes[0].x0, 2024)
        self.assertIn("rupture de série", figure.layout.annotations[0].text)

    def test_series_chart_explains_missing_year_and_source_break(self):
        frame = pd.DataFrame(
            [
                {"indicator_id": "first_residence_titles", "period": "2023", "geography_id": "FR", "value": 326954, "break_id": ""},
                {
                    "indicator_id": "first_residence_titles",
                    "period": "2025",
                    "geography_id": "FR",
                    "value": 377462,
                    "break_id": "interior_titles_2025_coverage",
                },
            ]
        )

        figure = _series_figure("first_residence_titles", frame)

        self.assertEqual(len(figure.layout.shapes), 1)
        self.assertIn("année manquante", figure.layout.annotations[0].text)
        self.assertIn("rupture de série", figure.layout.annotations[0].text)

    def test_dash_layout_and_dependencies_are_served(self):
        client = app.server.test_client()

        self.assertEqual(client.get("/").status_code, 200)
        self.assertEqual(client.get("/_dash-layout").status_code, 200)
        self.assertEqual(client.get("/_dash-dependencies").status_code, 200)

    def test_layout_exposes_dataset_provenance(self):
        layout = app.server.test_client().get("/_dash-layout").get_json()
        layout_text = str(layout)
        self.assertIn(DATASET_METADATA["dataset_version"], layout_text)

    def test_layout_exposes_international_comparison_view(self):
        layout = app.server.test_client().get("/_dash-layout").get_json()
        layout_text = str(layout)
        self.assertIn("Comparaisons internationales", layout_text)
        self.assertIn("Taiwan (ROC)", layout_text)
        self.assertIn("international-chart", layout_text)
        for control in ("international-region", "international-countries", "international-indicator", "international-period"):
            self.assertIn(control, layout_text)
        for label in ("Germany", "South Korea", "China (PRC)"):
            self.assertIn(label, layout_text)
        self.assertIn("repeat(auto-fit", layout_text)

    def test_international_chart_uses_country_as_legend_label(self):
        frame = pd.DataFrame(
            [
                {"indicator_id": "international_gdp_per_capita_ppp", "period": "2024",
                 "geography_id": "FR", "geography_name": "France", "value": 60000,
                 "comparison_group": "international", "source_entity": "France"},
                {"indicator_id": "international_gdp_per_capita_ppp", "period": "2024",
                 "geography_id": "TW", "geography_name": "Taiwan (ROC)", "value": 75000,
                 "comparison_group": "international", "source_entity": "Taiwan, Province of China"},
            ]
        )
        figure = build_international_figure(frame, "international_gdp_per_capita_ppp", ["FR", "TW"])

        self.assertEqual(figure.layout.legend.title.text, "Country")
        custom_data = str([trace.customdata for trace in figure.data])
        self.assertIn("Taiwan (ROC)", custom_data)
        self.assertNotIn("Taiwan, Republic of China", custom_data)
        self.assertNotIn("Province of China", custom_data)

    def test_pisa_chart_uses_cycle_ranking_bars(self):
        frame = pd.DataFrame(
            [
                {"indicator_id": "pisa_mathematics_score", "period": "2022",
                 "geography_id": code, "geography_name": name, "value": value,
                 "comparison_group": "international", "source_entity": name}
                for code, name, value in (
                    ("FR", "France", 474), ("TW", "Taiwan (ROC)", 547), ("JP", "Japan", 536)
                )
            ]
        )
        figure = build_international_figure(frame, "pisa_mathematics_score", ["FR", "TW", "JP"])

        self.assertEqual(figure.data[0].type, "bar")
        self.assertEqual(figure.data[0].orientation, "h")
        self.assertEqual(figure.layout.xaxis.title.text, "PISA score points")
        self.assertEqual(figure.layout.yaxis.title.text, "Country")

    def test_health_endpoint_returns_ok(self):
        response = app.server.test_client().get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})

    def test_metrics_endpoint_exposes_service_metrics(self):
        response = app.server.test_client().get("/metrics")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"france_dashboard_http_requests_total", response.data)


if __name__ == "__main__":
    unittest.main()
