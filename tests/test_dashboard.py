import os
import runpy
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from app import (
    COLORS,
    DATASET_METADATA,
    _series_figure,
    app,
    download_religion_ons,
    download_religion_pew,
    download_religion_teo2,
)
from france_dashboard.availability_page import build_availability_figure, render_availability_details, render_availability_matrix
from france_dashboard.education_page import build_education_figure, education_national_summary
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

    def test_education_tab_discloses_age_proxy_and_shows_regional_shares(self):
        layout = app.server.test_client().get("/_dash-layout").get_json()
        layout_text = str(layout)
        self.assertIn("education", layout_text)
        self.assertIn("11–14 ans", layout_text)
        self.assertIn("part exacte d'élèves étrangers", layout_text)

        frame = pd.DataFrame([
            {"indicator_id": "education_primary_age_foreign_share", "geography_id": "FR", "geography_name": "France", "value": 4.0, "period": "2021", "count": 400, "denominator_value": 10000, "population_group": "Âge du primaire"},
            {"indicator_id": "education_primary_age_foreign_share", "geography_id": "REG-11", "geography_name": "Île-de-France", "value": 6.0, "period": "2021", "count": 60, "denominator_value": 1000, "population_group": "Âge du primaire"},
        ])
        figure = build_education_figure(frame, "education_primary_age_foreign_share", COLORS)
        self.assertEqual(list(figure.data[0].y), ["Île-de-France"])
        self.assertEqual(list(figure.data[0].x), [6.0])
        self.assertEqual(figure.layout.shapes[0].x0, 4.0)
        self.assertIn("France hors Mayotte : 4,0", figure.layout.annotations[0].text)
        self.assertIn("Incertitude d’échantillonnage non affichée", figure.layout.title.text.replace("<br>", " "))
        summary = str(education_national_summary(frame, "education_primary_age_foreign_share", COLORS))
        self.assertIn("4,0 %", summary)
        self.assertIn("Numérateur pondéré", summary)

    def test_religion_snapshot_download_callbacks_export_expected_csvs(self):
        client = app.server.test_client()
        layout = client.get("/_dash-layout").get_json()
        layout_text = str(layout)
        exports = (
            ("teo2", download_religion_teo2, "religion-teo2-france-2019-2020.csv", 4),
            ("ons", download_religion_ons, "religion-ons-england-wales-2021.csv", 4),
            ("pew", download_religion_pew, "religion-pew-east-asia-2023-no-religion.csv", 3),
        )

        for source, callback, filename, expected_rows in exports:
            with self.subTest(source=source):
                button_id = f"religion-{source}-download-button"
                download_id = f"religion-{source}-download"
                self.assertIn(button_id, layout_text)
                self.assertIn(download_id, layout_text)
                self.assertTrue(any(
                    output.component_id == download_id and output.component_property == "data"
                    for callback_entry in app.callback_map.values()
                    for output in ([callback_entry["output"]]
                                   if not isinstance(callback_entry["output"], list)
                                   else callback_entry["output"])
                ))

                payload = callback(1)
                self.assertEqual(payload["filename"], filename)

                response = client.post("/_dash-update-component", json={
                    "output": f"{download_id}.data",
                    "outputs": {"id": download_id, "property": "data"},
                    "inputs": [{"id": button_id, "property": "n_clicks", "value": 1}],
                    "state": [],
                    "changedPropIds": [f"{button_id}.n_clicks"],
                })
                self.assertEqual(response.status_code, 200)
                download_data = response.get_json()["response"][download_id]["data"]
                self.assertEqual(download_data["filename"], filename)
                self.assertEqual(download_data["content"], payload["content"])
                rows = pd.read_csv(StringIO(download_data["content"]))
                self.assertEqual(len(rows), expected_rows)
                self.assertIn("category", rows.columns)
                self.assertIn("value", rows.columns)

                if source == "ons":
                    self.assertEqual(
                        list(zip(rows["category"], rows["value"])),
                        [("Christian", 46.2), ("Sans religion", 37.2), ("Muslim", 6.5), ("Hindu", 1.7)],
                    )

    def test_filosofi_tab_exposes_vintage_caveat_and_geography_controls(self):
        layout = app.server.test_client().get("/_dash-layout").get_json()
        layout_text = str(layout)
        self.assertIn("filosofi", layout_text)
        self.assertIn("2023", layout_text)
        self.assertIn("rupture méthodologique", layout_text)
        self.assertIn("Départements", layout_text)

    def test_dash_layout_and_dependencies_are_served(self):
        client = app.server.test_client()

        self.assertEqual(client.get("/").status_code, 200)
        self.assertEqual(client.get("/_dash-layout").status_code, 200)
        self.assertEqual(client.get("/_dash-dependencies").status_code, 200)

    def test_layout_exposes_dataset_provenance(self):
        layout = app.server.test_client().get("/_dash-layout").get_json()
        layout_text = str(layout)
        self.assertIn(DATASET_METADATA["dataset_version"], layout_text)

    def test_availability_view_lists_asian_countries_and_partial_review_scope(self):
        layout = app.server.test_client().get("/_dash-layout").get_json()
        layout_text = str(layout)
        for label in ("availability-region", "availability-countries", "Asie — revue partielle",
                      "Taiwan (ROC)", "Japon", "Corée du Sud", "Chine (RPC)", "Non examiné",
                      "11 octobre 2026"):
            self.assertIn(label, layout_text)

    def test_asian_availability_chart_matrix_and_details_render_sourced_findings(self):
        countries = ["TW", "JP", "KR", "CN"]
        figure = build_availability_figure(countries, COLORS, area_id="state_owned_enterprises")
        self.assertIn("Publié, limité", {trace.name for trace in figure.data})
        matrix = str(render_availability_matrix(countries, COLORS, area_id="state_owned_enterprises"))
        self.assertIn("Publié, limité", matrix)
        details = str(render_availability_details(countries, "crime_nationality", COLORS))
        self.assertIn("visiting foreigners", details)
        self.assertIn("https://www.npa.go.jp/", details)
        self.assertIn("Non examiné", details)

    def test_taiwan_availability_renders_partial_crime_and_finance_evidence(self):
        crime_chart = build_availability_figure(["TW"], COLORS, area_id="crime_and_linkage")
        self.assertIn("Publié, limité", {trace.name for trace in crime_chart.data})
        crime_details = str(render_availability_details(["TW"], "crime_nationality", COLORS))
        self.assertIn("11 186", crime_details)
        self.assertIn("https://www.npa.gov.tw/", crime_details)
        finance_details = str(render_availability_details(["TW"], "government_expenditure", COLORS))
        self.assertIn("Indicateur approché seulement", finance_details)
        self.assertIn("fonds de sécurité sociale", finance_details)
        self.assertIn("https://www.mof.gov.tw/", finance_details)

    def test_japan_availability_renders_employment_and_fiscal_sources(self):
        employment_chart = build_availability_figure(["JP"], COLORS, area_id="public_employment")
        self.assertIn("Publié", {trace.name for trace in employment_chart.data})
        employment_details = str(render_availability_details(["JP"], "general_government_employment", COLORS))
        self.assertIn("4,23 millions", employment_details)
        self.assertIn("https://www.esri.cao.go.jp/", employment_details)
        finance_details = str(render_availability_details(["JP"], "government_compensation", COLORS))
        self.assertIn("Publié, limité", finance_details)
        self.assertIn("30 877,8", finance_details)
        self.assertIn("https://www.esri.cao.go.jp/", finance_details)

    def test_layout_exposes_international_comparison_view(self):
        layout = app.server.test_client().get("/_dash-layout").get_json()
        layout_text = str(layout)
        self.assertIn("Comparaisons internationales", layout_text)
        self.assertIn("Taiwan (ROC)", layout_text)
        self.assertIn("international-chart", layout_text)
        for control in ("international-region", "international-countries", "international-indicator", "international-period"):
            self.assertIn(control, layout_text)
        for label in ("Allemagne", "Corée du Sud", "Chine (RPC)"):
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

        self.assertEqual({trace.name for trace in figure.data}, {"France", "Taiwan (ROC)"})
        shown = str(figure.data)
        self.assertNotIn("Taiwan, Republic of China", shown)
        self.assertNotIn("Province of China", shown)
        for trace in figure.data:
            self.assertIn(trace.name, trace.hovertemplate)
            self.assertIn("Valeur : %{y:,.0f}", trace.hovertemplate)
            self.assertNotIn("source_", trace.hovertemplate)
            self.assertNotIn("status", trace.hovertemplate)
            self.assertTrue(trace.hovertemplate.endswith("<extra></extra>"))

    def test_pisa_chart_uses_cycle_ranking_bars(self):
        frame = pd.DataFrame(
            [
                {"indicator_id": "pisa_mathematics_score", "period": "2022",
                 "geography_id": code, "geography_name": name, "value": value,
                 "comparison_group": "international", "source_entity": name}
                for code, name, value in (
                    ("FR", "France", 474), ("TW", "Taiwan (ROC)", 547), ("JP", "Japon", 536)
                )
            ]
        )
        figure = build_international_figure(frame, "pisa_mathematics_score", ["FR", "TW", "JP"])

        self.assertEqual(figure.data[0].type, "bar")
        self.assertEqual(figure.data[0].orientation, "h")
        self.assertEqual(figure.layout.xaxis.title.text, "points au PISA")
        self.assertEqual(figure.layout.yaxis.title.text, "Pays")

    def test_health_endpoint_returns_ok(self):
        response = app.server.test_client().get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})

    def test_metrics_endpoint_exposes_service_metrics(self):
        response = app.server.test_client().get("/metrics")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"france_dashboard_http_requests_total", response.data)

    def test_metrics_endpoint_can_be_switched_off(self):
        with patch.dict(os.environ, {"FRANCE_DASHBOARD_METRICS": "off"}):
            response = app.server.test_client().get("/metrics")
        self.assertEqual(response.status_code, 404)
        self.assertNotIn(b"france_dashboard", response.data)

    def test_gunicorn_entry_point_is_the_flask_server(self):
        import app as dashboard  # pylint: disable=import-outside-toplevel
        self.assertIs(dashboard.server, app.server)

    def test_gunicorn_keeps_idle_connections_longer_than_the_tunnel(self):
        tunnel_idle_seconds = 90  # cloudflared's default keepAliveTimeout
        config = runpy.run_path(str(Path(__file__).parents[1] / "gunicorn.conf.py"))
        self.assertGreater(config["keepalive"], tunnel_idle_seconds)


if __name__ == "__main__":
    unittest.main()
