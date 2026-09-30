import unittest

from france_dashboard.availability import (
    AVAILABILITY_DIMENSIONS,
    AVAILABILITY_PROFILES,
    AVAILABILITY_SOURCES,
    AVAILABILITY_STATUSES,
    availability_area_options,
    availability_country_options,
    availability_dimension_options,
    availability_rows,
    availability_status_counts,
)


class AvailabilityContractTests(unittest.TestCase):
    def test_every_reviewed_country_has_every_dimension(self):
        expected = set(AVAILABILITY_DIMENSIONS)
        for country_code, profile in AVAILABILITY_PROFILES.items():
            with self.subTest(country_code=country_code):
                self.assertEqual(set(profile), expected)
                for entry in profile.values():
                    self.assertIn(entry["status"], AVAILABILITY_STATUSES)
                    self.assertTrue(entry["detail"])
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

    def test_europe_filter_keeps_denmark_in_the_reviewed_set(self):

        self.assertIn("DK", [option["value"] for option in availability_country_options("Europe")])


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
