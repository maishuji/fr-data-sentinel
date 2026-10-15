import unittest

import pandas as pd

from france_dashboard.quality import validate_observations


def survey_row(**overrides):
    row = {
        "indicator_id": "survey_consumer_confidence",
        "period": "2025-02",
        "geography_id": "FR",
        "geography_name": "France",
        "value": 92.0,
        "unit": "solde d’opinion (points)",
        "source_id": "insee_camme",
        "source_release": "fixture",
        "retrieved_at": "2026-10-15T00:00:00+00:00",
        "status": "A",
        "break_id": "",
        "notes": "Camme fixture",
        "survey_id": "insee_camme",
        "question_id": "001587668",
        "question_wording": "Confiance — données CVS",
        "collection_mode": "telephone",
        "survey_institute": "Insee",
        "commissioner": "European Commission",
        "response_basis": "balance",
    }
    row.update(overrides)
    return row


class SurveyQualityTests(unittest.TestCase):
    def test_accepts_documented_monthly_opinion_balance(self):
        validate_observations(pd.DataFrame([survey_row()]))

    def test_rejects_non_monthly_period(self):
        with self.assertRaisesRegex(ValueError, "monthly period"):
            validate_observations(pd.DataFrame([survey_row(period="2025")]))

    def test_rejects_missing_survey_lineage(self):
        with self.assertRaisesRegex(ValueError, "empty question_wording"):
            validate_observations(pd.DataFrame([survey_row(question_wording="")]))

    def test_rejects_percent_unit_for_an_opinion_balance(self):
        with self.assertRaisesRegex(ValueError, "incompatible unit"):
            validate_observations(pd.DataFrame([survey_row(unit="%")]))

    def test_rejects_duplicate_survey_question_observation(self):
        with self.assertRaisesRegex(ValueError, "duplicate key"):
            validate_observations(pd.DataFrame([survey_row(), survey_row()]))


if __name__ == "__main__":
    unittest.main()
