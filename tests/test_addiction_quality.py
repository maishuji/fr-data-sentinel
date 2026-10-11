"""Quality gates for health definitions and non-interchangeable country profiles."""
import unittest

import pandas as pd

from france_dashboard.catalog import INDICATORS
from france_dashboard.countries import display_country_name
from france_dashboard.international import ADDICTION_INDICATORS
from france_dashboard.quality import validate_international_observations

SMOKING = "addiction_current_smoking_share"
ALCOHOL = "addiction_recorded_alcohol_per_adult"
TAIWAN = "addiction_taiwan_current_cigarette_smoking_share"
MORTALITY = "addiction_drug_dependence_mortality_rate"
GHE_ALCOHOL = "addiction_alcohol_use_disorder_crude_mortality_rate"
GHE_DRUG = "addiction_drug_use_disorder_crude_mortality_rate"


def observation(indicator_id=SMOKING, country="FR", **overrides):
    """Construct one correctly defined gold observation from its contract."""
    contract = ADDICTION_INDICATORS[indicator_id]
    row = {
        "indicator_id": indicator_id, "period": "2018" if country == "TW" else "2022",
        "geography_id": country, "geography_name": display_country_name(country),
        "source_entity": display_country_name(country), "comparison_group": "international",
        "value": 13.0 if country == "TW" else 18.5,
        "value_lower": None, "value_upper": None,
        "status": contract["reference_type"], "notes": "Source metadata",
        **{field: contract[field] for field in (
            "unit", "source_id", "denominator", "population_group", "reference_type", "comparability", "measure_type",
        )},
    }
    row.update(overrides)
    return row


class AddictionQualityTests(unittest.TestCase):
    """Reject misleading health observations before publication."""

    def test_valid_profiles_and_missing_values(self):
        for row in (observation(), observation(ALCOHOL, "JP", value=5.981913),
                    observation(TAIWAN, "TW"), observation(MORTALITY, "FR"),
                    observation(GHE_ALCOHOL, "JP"), observation(GHE_DRUG, "CN"),
                    observation(value=0), observation(value=None)):
            with self.subTest(row=row):
                validate_international_observations(pd.DataFrame([row]))

    def test_percentages_and_intervals_must_be_bounded(self):
        for overrides in ({"value": 100.1}, {"value_upper": 101}, {"value_lower": -1}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                validate_international_observations(pd.DataFrame([observation(**overrides)]))

    def test_rejects_nonfinite_or_malformed_numbers_not_missing(self):
        for value in (float("inf"), "invalid", True):
            for field in ("value", "value_lower", "value_upper"):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    validate_international_observations(pd.DataFrame([observation(**{field: value})]))

    def test_bounds_must_enclose_estimate_and_be_ordered_even_without_value(self):
        for overrides in ({"value_lower": 20}, {"value_upper": 17},
                          {"value": None, "value_lower": 20, "value_upper": 17}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                validate_international_observations(pd.DataFrame([observation(**overrides)]))
        validate_international_observations(pd.DataFrame([
            observation(value_lower=15, value_upper=22),
        ]))

    def test_contract_dimensions_are_not_interchangeable(self):
        for field, value in (("denominator", "drinkers only"), ("population_group", "population aged 18+"),
                             ("reference_type", "observed survey"), ("source_id", "taiwan_hpa_smoking"),
                             ("comparability", "comparable"), ("measure_type", "dependence")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_international_observations(pd.DataFrame([observation(**{field: value})]))

    def test_rejects_hpa_outside_tw_and_who_substitution_for_tw(self):
        for row in (observation(TAIWAN, "FR"), observation(SMOKING, "TW"), observation(ALCOHOL, "TW"),
                    observation(MORTALITY, "JP"), observation(MORTALITY, "TW"),
                    observation(GHE_ALCOHOL, "TW"), observation(GHE_DRUG, "TW")):
            with self.subTest(row=row), self.assertRaises(ValueError):
                validate_international_observations(pd.DataFrame([row]))

    def test_projections_are_not_historical_health_data(self):
        for status in ("projection", "modelled estimate; Projection", "forecast"):
            with self.subTest(status=status), self.assertRaises(ValueError):
                validate_international_observations(pd.DataFrame([observation(status=status)]))

    def test_annual_reference_must_be_a_year_since_2000(self):
        for period in ("2020–2022", "1999", "2022.0", "unknown"):
            with self.subTest(period=period), self.assertRaises(ValueError):
                validate_international_observations(pd.DataFrame([observation(period=period)]))

    def test_addiction_contracts_are_in_the_published_catalogue(self):
        for key, contract in ADDICTION_INDICATORS.items():
            with self.subTest(key=key):
                self.assertIn(key, INDICATORS)
                for field in ("scope", "measure_type", "calculation", "denominator", "geography",
                              "time_coverage", "limitations", "description", "note", "source_url"):
                    self.assertTrue(INDICATORS[key][field])
                self.assertEqual(INDICATORS[key]["unit"], contract["unit"])


if __name__ == "__main__":
    unittest.main()
