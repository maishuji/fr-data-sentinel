import unittest

import pandas as pd

from france_dashboard.quality import validate_international_observations


def _row(**overrides):
    row = {
        "indicator_id": "pisa_mathematics_score",
        "period": "2025",
        "geography_id": "TW",
        "geography_name": "Taiwan (ROC)",
        "comparison_group": "international",
        "source_entity": "Chinese Taipei",
        "comparability": "comparable",
        "reference_type": "assessment_cycle",
        "value": 546.0,
        "unit": "PISA score points",
    }
    row.update(overrides)
    return row


class InternationalQualityTests(unittest.TestCase):
    def test_rejects_duplicate_country_indicator_period_keys(self):
        frame = pd.DataFrame([_row(), _row()])
        with self.assertRaisesRegex(ValueError, "duplicate key"):
            validate_international_observations(frame)

    def test_rejects_wrong_country_label_or_unit(self):
        with self.assertRaisesRegex(ValueError, "country label"):
            validate_international_observations(pd.DataFrame([_row(geography_name="Taiwan")]))
        with self.assertRaisesRegex(ValueError, "wrong unit"):
            validate_international_observations(pd.DataFrame([_row(unit="%")]))

    def test_rejects_negative_values_for_non_growth_indicators(self):
        with self.assertRaisesRegex(ValueError, "negative value"):
            validate_international_observations(pd.DataFrame([_row(value=-1)]))


if __name__ == "__main__":
    unittest.main()
