import unittest

from france_dashboard.countries import (
    COUNTRIES,
    COUNTRY_GROUPS,
    country_code_from_source_label,
    display_country_name,
    display_source_entity,
)
from france_dashboard.international import (
    INTERNATIONAL_INDICATORS,
    INTERNATIONAL_SOURCES,
    REQUIRED_INTERNATIONAL_INDICATOR_FIELDS,
)


class CountryRegistryTests(unittest.TestCase):
    def test_requested_country_groups_and_display_names_are_present(self):
        self.assertIn("FR", COUNTRY_GROUPS["Europe"])
        self.assertIn("TW", COUNTRY_GROUPS["Asia"])
        self.assertIn("JP", COUNTRY_GROUPS["Asia"])
        self.assertIn("KR", COUNTRY_GROUPS["Asia"])
        self.assertIn("CN", COUNTRY_GROUPS["Asia"])
        self.assertEqual(COUNTRIES["TW"]["display_name"], "Taiwan (ROC)")
        self.assertEqual(COUNTRIES["CN"]["display_name"], "Chine (RPC)")
        self.assertEqual(COUNTRIES["KR"]["display_name"], "Corée du Sud")
        self.assertEqual(display_source_entity("TW", "Taiwan Province of China"), "Taiwan (ROC)")

    def test_source_aliases_resolve_to_stable_codes(self):
        self.assertEqual(country_code_from_source_label("Chinese Taipei"), "TW")
        self.assertEqual(country_code_from_source_label("Taiwan Province of China"), "TW")
        self.assertEqual(country_code_from_source_label("Korea, Republic of"), "KR")
        self.assertEqual(country_code_from_source_label("People’s Republic of China"), "CN")
        self.assertIsNone(country_code_from_source_label("B-S-J-Z (China)"))

    def test_pisa_scope_does_not_turn_selected_chinese_jurisdictions_into_a_national_score(self):
        self.assertEqual(display_country_name("TW", "Chinese Taipei"), "Taiwan (ROC)")
        self.assertEqual(
            display_country_name("CN", "B-S-J-Z (China)"),
            "Chine (RPC) — B-S-J-Z (juridictions sélectionnées)",
        )


class InternationalContractTests(unittest.TestCase):
    def test_every_international_indicator_has_a_contract(self):
        self.assertGreaterEqual(len(INTERNATIONAL_INDICATORS), 9)
        for indicator_id, indicator in INTERNATIONAL_INDICATORS.items():
            with self.subTest(indicator_id=indicator_id):
                self.assertTrue(REQUIRED_INTERNATIONAL_INDICATOR_FIELDS.issubset(indicator))
                self.assertIn(indicator["source_id"], INTERNATIONAL_SOURCES)
                self.assertIn(indicator["frequency"], {"annual", "assessment_cycle", "irregular"})
                self.assertIn(indicator["comparability"], {"comparable", "limited", "not_comparable"})
                for field in REQUIRED_INTERNATIONAL_INDICATOR_FIELDS:
                    self.assertTrue(str(indicator[field]).strip())

    def test_pisa_contracts_are_assessment_cycles(self):
        pisa_indicators = {
            indicator_id: indicator
            for indicator_id, indicator in INTERNATIONAL_INDICATORS.items()
            if indicator["source_id"] == "oecd_pisa"
        }
        self.assertEqual(set(pisa_indicators), {
            "pisa_baseline_proficiency_share",
            "pisa_mathematics_score",
            "pisa_reading_score",
            "pisa_science_score",
        })
        self.assertTrue(all(indicator["frequency"] == "assessment_cycle" for indicator in pisa_indicators.values()))
