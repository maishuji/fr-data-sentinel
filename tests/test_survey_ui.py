import unittest

import pandas as pd

from app import COLORS, DATASET_METADATA, INDICATORS, app
from france_dashboard.survey_page import build_survey_figure, survey_source_note


class SurveyUITests(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame(
            [
                {"indicator_id": "survey_consumer_confidence", "period": "2025-01", "value": 91,
                 "survey_id": "insee_camme", "question_wording": "Confiance CVS", "break_id": "",
                 "population_group": "Ménages de France métropolitaine", "collection_mode": "telephone",
                 "survey_institute": "Insee", "commissioner": "European Commission"},
                {"indicator_id": "survey_consumer_confidence", "period": "2025-02", "value": 92,
                 "survey_id": "insee_camme", "question_wording": "Confiance CVS", "break_id": "",
                 "population_group": "Ménages de France métropolitaine", "collection_mode": "telephone",
                 "survey_institute": "Insee", "commissioner": "European Commission"},
                {"indicator_id": "survey_consumer_confidence", "period": "2025-04", "value": 89,
                 "survey_id": "insee_camme", "question_wording": "Confiance CVS", "break_id": "",
                 "population_group": "Ménages de France métropolitaine", "collection_mode": "telephone",
                 "survey_institute": "Insee", "commissioner": "European Commission"},
            ]
        )

    def test_monthly_chart_uses_dates_and_breaks_at_missing_months(self):
        figure = build_survey_figure(self.frame, "survey_consumer_confidence", INDICATORS, COLORS)
        self.assertEqual(len(figure.data), 2)
        self.assertEqual(str(figure.data[0].x[0])[:10], "2025-01-01")
        self.assertEqual(str(figure.data[1].x[0])[:10], "2025-04-01")
        self.assertEqual(figure.layout.yaxis.title.text, "solde d’opinion (points)")

    def test_empty_chart_and_note_do_not_expose_operator_commands(self):
        unavailable = self.frame.assign(survey_id="another_survey")
        figure = build_survey_figure(unavailable, "survey_consumer_confidence", INDICATORS, COLORS)
        note = str(survey_source_note(unavailable, "survey_consumer_confidence", INDICATORS))

        self.assertIn("enquête Camme", figure.layout.annotations[0].text)
        self.assertFalse(figure.layout.xaxis.visible)
        self.assertFalse(figure.layout.yaxis.visible)
        self.assertIn("pas encore disponibles", note)
        self.assertNotIn("--source", note)
        self.assertNotIn("make ", note)

    def test_source_note_explains_population_method_and_lack_of_per_wave_sample(self):
        note = str(survey_source_note(self.frame, "survey_consumer_confidence", INDICATORS))
        self.assertIn("Ménages de France métropolitaine", note)
        self.assertIn("téléphone", note)
        self.assertIn("taille d’échantillon", note)
        self.assertIn(INDICATORS["survey_consumer_confidence"]["source_url"], note)

    def test_drees_chart_and_note_keep_annual_percentages_separate_from_camme(self):
        rows = pd.DataFrame([
            {"indicator_id": "survey_drees_poverty_past", "survey_id": "drees_barometer",
             "period": year, "value": value, "sample_size": 4002, "category": "Ont augmenté",
             "question_wording": "PE01. Selon vous, depuis 5 ans, la pauvreté et l’exclusion en France..."}
            for year, value in (("2024", 89.51), ("2025", 92.08))
        ])
        figure = build_survey_figure(rows, "survey_drees_poverty_past", INDICATORS, COLORS)
        self.assertEqual(list(figure.data[0].x), ["2024", "2025"])
        self.assertEqual(list(figure.data[0].y), [89.51, 92.08])
        self.assertEqual(figure.layout.yaxis.title.text, "% de réponses pondérées")
        note = str(survey_source_note(rows, "survey_drees_poverty_past", INDICATORS))
        self.assertIn("2024–2025", note)
        self.assertIn("Pour 2025 seulement", note)
        self.assertIn("Source : Baromètre d'opinion Drees", note)
        empty = build_survey_figure(self.frame, "survey_drees_poverty_past", INDICATORS, COLORS)
        self.assertIn("baromètre DREES", empty.layout.annotations[0].text)

    def test_layout_has_survey_tab_controls_and_csv_download(self):
        client = app.server.test_client()
        layout = client.get("/_dash-layout").get_json()
        layout_text = str(layout)
        self.assertEqual(client.get("/").status_code, 200)
        self.assertIn("Opinions et confiance", layout_text)
        for component_id in ("survey-indicator", "survey-chart", "survey-source-note",
                             "survey-download-button", "survey-download"):
            self.assertIn(component_id, layout_text)
        self.assertIn(DATASET_METADATA["dataset_version"], layout_text)


if __name__ == "__main__":
    unittest.main()
