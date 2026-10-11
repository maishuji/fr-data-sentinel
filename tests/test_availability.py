import unittest

from france_dashboard.availability import (
    AVAILABILITY_COUNTRIES,
    AVAILABILITY_DIMENSIONS,
    AVAILABILITY_PROFILES,
    AVAILABILITY_SOURCES,
    AVAILABILITY_STATUSES,
    availability_area_options,
    availability_country_options,
    availability_dimension_options,
    availability_rows,
    availability_status_counts,
    default_availability_country_codes,
)


class AvailabilityContractTests(unittest.TestCase):
    def test_every_country_profile_has_every_dimension_and_valid_sources(self):
        expected = set(AVAILABILITY_DIMENSIONS)
        for country_code, profile in AVAILABILITY_PROFILES.items():
            with self.subTest(country_code=country_code):
                self.assertEqual(set(profile), expected)
                for entry in profile.values():
                    self.assertIn(entry["status"], AVAILABILITY_STATUSES)
                    self.assertTrue(entry["detail"])
                    if entry["status"] == "not_reviewed":
                        self.assertFalse(entry["source_ids"])
                    else:
                        self.assertTrue(entry["source_ids"])
                    for source_id in entry["source_ids"]:
                        self.assertIn(source_id, AVAILABILITY_SOURCES)

    def test_france_makes_second_generation_crime_gap_visible(self):
        rows = availability_rows(["FR"], "crime_migration_background")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows.iloc[0]["status"], "not_identified")
        self.assertIn("parents", rows.iloc[0]["detail"])

    def test_netherlands_and_denmark_have_public_background_crime_outputs(self):

        rows = availability_rows(["NL", "DK"], "crime_migration_background")
        self.assertEqual(set(rows["status"]), {"public"})

    def test_europe_and_asia_filters_select_their_own_countries(self):
        europe = [option["value"] for option in availability_country_options("Europe")]
        asia = [option["value"] for option in availability_country_options("Asia")]
        self.assertIn("DK", europe)
        self.assertEqual(asia, ["TW", "JP", "KR", "CN"])
        self.assertEqual(default_availability_country_codes("Asia"), asia)
        self.assertFalse(set(europe) & set(asia))
        self.assertEqual(set(AVAILABILITY_COUNTRIES), set(europe) | set(asia))

    def test_asian_profiles_only_promote_documented_partial_findings(self):
        expected = {
            "TW": {
                "first_generation": "proxy_only",
                "second_generation": "proxy_only",
                "first_generation_unemployment": "proxy_only",
                "crime_nationality": "public_limited",
                "crime_migration_background": "proxy_only",
                "public_private_employment": "public_limited",
                "government_expenditure": "proxy_only",
                "state_owned_enterprise_footprint": "public_limited",
                "public_private_enterprise_share": "public_limited",
            },
            "JP": {
                "first_generation": "proxy_only",
                "crime_nationality": "public_limited",
                "crime_migration_background": "proxy_only",
                "general_government_employment": "public",
                "public_private_employment": "proxy_only",
                "civil_servant_share": "proxy_only",
                "public_employee_remuneration": "public_limited",
                "public_private_wage_gap": "proxy_only",
                "government_expenditure": "public_limited",
                "government_compensation": "public_limited",
                "government_intermediate_consumption": "proxy_only",
                "state_owned_enterprise_footprint": "public_limited",
            },
            "KR": {
                "first_generation": "proxy_only",
                "second_generation": "proxy_only",
                "first_generation_unemployment": "proxy_only",
                "crime_nationality": "public_limited",
                "state_owned_enterprise_footprint": "public_limited",
            },
            "CN": {
                "first_generation": "proxy_only",
                "government_expenditure": "public_limited",
            },
        }
        rows = availability_rows(list(expected))
        self.assertEqual(len(rows), len(expected) * len(AVAILABILITY_DIMENSIONS))
        for country, findings in expected.items():
            with self.subTest(country=country):
                actual = rows[rows["country_code"].eq(country)].set_index("dimension_id")
                self.assertEqual(
                    {dimension: row["status"] for dimension, row in actual.iterrows() if row["status"] != "not_reviewed"},
                    findings,
                )
                self.assertTrue(actual.loc[list(findings), "source_urls"].str.startswith("https://").all())
                unreviewed = actual[actual["status"].eq("not_reviewed")]
                self.assertTrue(unreviewed["source_ids"].eq("").all())
                self.assertFalse(actual["status"].eq("not_identified").any())

    def test_asian_sources_keep_denominators_and_population_limits_visible(self):
        cases = (
            ("TW", "state_owned_enterprise_footprint", "68"),
            ("TW", "second_generation", "enfants"),
            ("TW", "first_generation_unemployment", "1,4 %"),
            ("TW", "crime_nationality", "suspects étrangers"),
            ("TW", "government_expenditure", "sécurité sociale"),
            ("TW", "public_private_employment", "administrations"),
            ("TW", "public_private_enterprise_share", "2021"),
            ("JP", "crime_nationality", "résidents permanents"),
            ("JP", "crime_migration_background", "nationalité"),
            ("JP", "general_government_employment", "2024"),
            ("JP", "public_private_employment", "sociétés publiques"),
            ("JP", "civil_servant_share", "nationaux"),
            ("JP", "public_private_wage_gap", "2,76 %"),
            ("JP", "government_expenditure", "PIB"),
            ("JP", "government_compensation", "2024"),
            ("JP", "government_intermediate_consumption", "FISIM"),
            ("KR", "second_generation", "2,715 millions"),
            ("KR", "first_generation_unemployment", "naturalisation"),
            ("KR", "state_owned_enterprise_footprint", "143 850"),
            ("KR", "crime_nationality", "36 609"),
            ("KR", "crime_nationality", "1 405 185"),
            ("KR", "crime_nationality", "pas sur la population résidente"),
            ("CN", "first_generation", "naissance"),
            ("CN", "first_generation", "pas été vérifiés indépendamment"),
            ("CN", "government_expenditure", "37 835,8"),
            ("CN", "government_expenditure", "120 472,4"),
            ("CN", "government_expenditure", "121 020,7"),
            ("CN", "government_expenditure", "31,4 %"),
        )
        for country, dimension, limitation in cases:
            with self.subTest(country=country, dimension=dimension):
                row = availability_rows([country], dimension).iloc[0]
                self.assertIn(limitation, row["detail"])

    def test_china_expenditure_uses_same_year_official_gdp_without_promoting_other_finance_rows(self):
        rows = availability_rows(["CN"]).set_index("dimension_id")
        expenditure = rows.loc["government_expenditure"]
        self.assertEqual(expenditure["status"], "public_limited")
        self.assertIn("https://www.mof.gov.cn/en/data/", expenditure["source_urls"])
        self.assertIn("https://www.stats.gov.cn/english/PressRelease/202302/", expenditure["source_urls"])
        self.assertIn("https://www.stats.gov.cn/sj/zxfb/202312/", expenditure["source_urls"])
        self.assertIn("non publié", expenditure["detail"])
        self.assertIn("pas été vérifiés indépendamment", expenditure["detail"])
        for dimension in ("government_compensation", "government_intermediate_consumption"):
            self.assertEqual(rows.loc[dimension, "status"], "not_reviewed")

    def test_korea_second_generation_remains_proxy_without_birthplace_definition(self):
        rows = availability_rows(["KR"]).set_index("dimension_id")
        self.assertEqual(rows.loc["second_generation", "status"], "proxy_only")
        self.assertIn("lieu de naissance des parents", rows.loc["second_generation", "detail"])
        for dimension in ("second_generation_unemployment", "second_generation_public_service",
                          "general_government_employment", "crime_migration_background", "government_expenditure"):
            self.assertEqual(rows.loc[dimension, "status"], "not_reviewed")

    def test_korea_crime_nationality_is_sourced_but_not_a_population_rate(self):
        rows = availability_rows(["KR"]).set_index("dimension_id")
        crime = rows.loc["crime_nationality"]
        self.assertEqual(crime["status"], "public_limited")
        self.assertIn("https://www.spo.go.kr/common/files/Download.do", crime["source_urls"])
        self.assertIn("fiches", crime["detail"])
        self.assertIn("ni des personnes distinctes", crime["detail"])
        self.assertEqual(rows.loc["crime_migration_background", "status"], "not_reviewed")

    def test_taiwan_does_not_present_inactivity_as_unemployment_or_statutory_headcount_as_share(self):
        rows = availability_rows(["TW"]).set_index("dimension_id")
        for dimension in ("second_generation_unemployment", "second_generation_public_service",
                          "civil_servant_share", "general_government_employment", "government_compensation",
                          "government_intermediate_consumption", "public_private_wage_gap", "individual_linkage"):
            with self.subTest(dimension=dimension):
                self.assertEqual(rows.loc[dimension, "status"], "not_reviewed")
                self.assertEqual(rows.loc[dimension, "source_urls"], "")

    def test_japan_does_not_confuse_nationality_with_birth_or_market_with_private(self):
        rows = availability_rows(["JP"]).set_index("dimension_id")
        for dimension in ("second_generation", "first_generation_unemployment", "second_generation_unemployment",
                          "second_generation_public_service", "individual_linkage", "public_private_enterprise_share"):
            with self.subTest(dimension=dimension):
                self.assertEqual(rows.loc[dimension, "status"], "not_reviewed")
                self.assertEqual(rows.loc[dimension, "source_urls"], "")
        self.assertEqual(rows.loc["first_generation", "status"], "proxy_only")
        self.assertEqual(rows.loc["public_private_employment", "status"], "proxy_only")

    def test_status_counts_keep_all_dimensions_without_creating_a_score(self):
        counts = availability_status_counts(["FR"])
        self.assertEqual(int(counts["count"].sum()), len(AVAILABILITY_DIMENSIONS))
        self.assertNotIn("score", counts.columns)

    def test_kpi_families_are_filterable(self):
        area_ids = [option["value"] for option in availability_area_options()]
        self.assertEqual(len(area_ids), 5)
        finance_rows = availability_rows(["FR"], area_id="public_finance")
        self.assertEqual(
            set(finance_rows["dimension_id"]),
            {"government_expenditure", "government_compensation", "government_intermediate_consumption"},
        )
        labour_ids = {option["value"] for option in availability_dimension_options("migration_and_labour")}
        self.assertIn("second_generation_unemployment", labour_ids)
        self.assertNotIn("government_expenditure", labour_ids)

    def test_civil_servant_definition_gap_is_explicit(self):
        rows = availability_rows(["FR", "SE", "DK"], "civil_servant_share")
        statuses = dict(zip(rows["country_code"], rows["status"]))
        self.assertEqual(statuses["FR"], "public")
        self.assertEqual(statuses["SE"], "not_comparable")
        self.assertEqual(statuses["DK"], "not_comparable")

    def test_status_counts_can_be_scoped_to_a_kpi_family(self):
        counts = availability_status_counts(["FR"], area_id="public_finance")
        self.assertEqual(int(counts["count"].sum()), 3)


if __name__ == "__main__":
    unittest.main()
