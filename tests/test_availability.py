import unittest

from france_dashboard.availability import (
    AVAILABILITY_DIMENSIONS,
    AVAILABILITY_PROFILES,
    AVAILABILITY_SOURCES,
    AVAILABILITY_STATUSES,
    availability_country_options,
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


if __name__ == "__main__":
    unittest.main()
