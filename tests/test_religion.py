import unittest
from io import StringIO

import pandas as pd

from france_dashboard.religion import build_religion_availability
from france_dashboard.religion_page import build_religion_figure, filtered_religion_rows, ons_figure, pew_figure, religion_export_rows, teo2_figure
from france_dashboard.religion_snapshot import (
    RELIGION_SNAPSHOT_COLUMNS,
    ons_religion_rows,
    pew_no_religion_rows,
    religion_snapshot_observations,
    teo2_affiliation_rows,
    validate_religion_snapshot_observations,
)


COLORS = {"blue": "#296b8c", "teal": "#4b9b8e", "gold": "#d79a36", "muted": "#586b7c", "line": "#d9e1e7"}


class ReligionContractTests(unittest.TestCase):
    def test_matrix_keeps_individual_and_institutional_constructs_separate(self):
        rows = build_religion_availability()
        self.assertIn("Affiliation déclarée", set(rows["construct"]))
        self.assertIn("Infrastructures enregistrées", set(rows["construct"]))
        self.assertNotEqual(
            set(rows.loc[rows["construct"].eq("Affiliation déclarée"), "source_id"]),
            set(rows.loc[rows["construct"].eq("Infrastructures enregistrées"), "source_id"]),
        )

    def test_all_rows_have_explicit_availability_and_limitations(self):
        rows = build_religion_availability()
        self.assertGreaterEqual(len(rows), 14)
        self.assertTrue(rows["availability_status"].isin({"publié", "indisponible", "contexte"}).all())
        published = rows[rows["availability_status"].eq("publié")]
        self.assertEqual(
            set(zip(published["source_id"], published["country_code"])),
            {
                ("ined_insee_teo2", "FR"),
                ("ons_census_2021", "GB-EW"),
                ("pew_east_asia_2023", "TW"),
                ("pew_east_asia_2023", "JP"),
                ("pew_east_asia_2023", "KR"),
            },
        )
        self.assertNotIn("GB-EW", set(rows["country_code"].loc[rows["source_id"].eq("ess9_round9")]))
        self.assertTrue(rows["limitation"].astype(str).str.len().gt(20).all())
        self.assertIn("FR", set(rows["country_code"]))
        self.assertIn("TW", set(rows["country_code"]))
        self.assertIn("JP", set(rows["country_code"]))
        self.assertIn("KR", set(rows["country_code"]))

    def test_filter_and_export_preserve_unavailable_states(self):
        rows = filtered_religion_rows("Affiliation déclarée", "indisponible")
        self.assertFalse(rows.empty)
        self.assertTrue(rows["availability_status"].eq("indisponible").all())
        exported = religion_export_rows("Affiliation déclarée", "indisponible")
        self.assertEqual(list(exported.columns), list(rows.columns))

    def test_published_filter_includes_existing_snapshot_geographies(self):
        rows = filtered_religion_rows(status="publié")
        self.assertEqual(
            set(zip(rows["source_id"], rows["country_code"])),
            {
                ("ined_insee_teo2", "FR"),
                ("ons_census_2021", "GB-EW"),
                ("pew_east_asia_2023", "TW"),
                ("pew_east_asia_2023", "JP"),
                ("pew_east_asia_2023", "KR"),
            },
        )
        self.assertIn("Angleterre et pays de Galles", set(rows["country_name"]))
        affiliation = filtered_religion_rows("Affiliation déclarée", "publié")
        self.assertEqual(
            set(affiliation["source_id"]),
            {"ons_census_2021", "pew_east_asia_2023"},
        )

    def test_teo2_curated_snapshot_is_bounded_and_exportable(self):
        rows = teo2_affiliation_rows()
        self.assertEqual(list(rows["category"]), ["Sans religion", "Catholiques", "Autres chrétiens", "Musulmans"])
        self.assertEqual(list(rows["value"]), [51, 29, 9, 10])
        self.assertEqual(set(rows["reference_period"]), {"2019–2020"})
        self.assertTrue(rows["universe"].str.contains("18–59 ans").all())
        self.assertTrue(rows["uncertainty"].str.contains("Non publiée").all())
        self.assertTrue(rows["source_url"].str.startswith("https://www.insee.fr/").all())
        figure = teo2_figure(COLORS)
        self.assertEqual(list(zip(figure.data[0].x, figure.data[0].y)), [
            ("Sans religion", 51), ("Catholiques", 29), ("Musulmans", 10), ("Autres chrétiens", 9)])
        self.assertNotIn("Taïwan", rows.to_csv(index=False))

    def test_ons_snapshot_preserves_all_resident_denominator_and_licence(self):
        rows = ons_religion_rows()
        self.assertEqual(list(rows["category"]), ["Christian", "Sans religion", "Muslim", "Hindu"])
        self.assertEqual(list(rows["value"]), [46.2, 37.2, 6.5, 1.7])
        self.assertIn("Population totale", rows.iloc[0]["denominator"])
        self.assertIn("résidents habituels", rows.iloc[0]["universe"].lower())
        self.assertIn("94,0 %", rows.iloc[0]["missingness"])
        self.assertEqual(rows.iloc[0]["license"], "Open Government Licence v3.0, sauf mention contraire")
        self.assertIn("TS030", rows.iloc[0]["dataset_url"])
        self.assertTrue(rows["source"].str.contains("main points").all())
        figure = ons_figure(COLORS)
        self.assertEqual(list(figure.data[0].y), list(rows["value"]))
        self.assertEqual(list(figure.data[0].x), ["Chrétiens", "Sans religion", "Musulmans", "Hindous"])

    def test_pew_excerpt_keeps_sample_limits_and_separates_affiliation(self):
        rows = pew_no_religion_rows()
        self.assertEqual(list(rows["geography"]), ["Taïwan", "Japon", "Corée du Sud"])
        self.assertEqual(list(rows["value"]), [27, 42, 52])
        self.assertTrue(rows["sample_size"].str.contains("non indiqué").all())
        self.assertTrue(rows["uncertainty"].str.contains("non fournie").all())
        self.assertTrue(rows["translation_disclaimer"].str.contains("has not reviewed or approved").all())
        self.assertTrue(rows["source_url"].str.startswith("https://www.pewresearch.org/").all())
        figure = pew_figure(COLORS)
        self.assertEqual(list(figure.data[0].y), list(rows["value"]))
        self.assertEqual(figure.layout.xaxis.title.text, "Pays étudié")

    def test_curated_snapshots_share_a_complete_static_observation_contract(self):
        rows = religion_snapshot_observations()
        self.assertEqual(tuple(rows.columns), RELIGION_SNAPSHOT_COLUMNS)
        self.assertEqual(len(rows), 11)
        self.assertEqual(
            set(rows["source_id"]),
            {"ined_insee_teo2", "ons_census_2021", "pew_east_asia_2023"},
        )
        self.assertEqual(set(rows["source_maturity"]), {"curated_published_snapshot"})
        self.assertTrue(rows["weighting"].str.strip().ne("").all())
        self.assertTrue(rows["sample_size"].str.strip().ne("").all())
        self.assertTrue(rows["uncertainty"].str.strip().ne("").all())
        self.assertTrue(rows["license"].str.strip().ne("").all())
        self.assertEqual(
            list(rows.loc[rows["source_id"].eq("pew_east_asia_2023"), "value"]),
            [27, 42, 52],
        )

    def test_all_snapshot_csv_round_trips_preserve_provenance_and_values(self):
        for rows in (teo2_affiliation_rows(), ons_religion_rows(), pew_no_religion_rows()):
            with self.subTest(source=rows.iloc[0]["source"]):
                exported = pd.read_csv(StringIO(rows.to_csv(index=False)))
                self.assertEqual(list(exported.columns), list(rows.columns))
                self.assertEqual(list(exported["category"]), list(rows["category"]))
                self.assertEqual(list(exported["value"]), list(rows["value"]))
                self.assertEqual(list(exported["source_url"]), list(rows["source_url"]))
                self.assertEqual(list(exported["license"]), list(rows["license"]))
                self.assertEqual(list(exported["universe"]), list(rows["universe"]))

    def test_curated_snapshot_contract_rejects_duplicates_unknown_sources_and_bad_values(self):
        observations = religion_snapshot_observations()
        duplicate = pd.concat([observations, observations.iloc[[0]]], ignore_index=True)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate_religion_snapshot_observations(duplicate)

        unknown_source = observations.copy()
        unknown_source.loc[0, "source_id"] = "unreviewed_source"
        with self.assertRaisesRegex(ValueError, "unapproved source"):
            validate_religion_snapshot_observations(unknown_source)

        invalid_scope = observations.copy()
        pew_row = invalid_scope["source_id"].eq("pew_east_asia_2023").idxmax()
        invalid_scope.loc[pew_row, "geography"] = "France métropolitaine"
        with self.assertRaisesRegex(ValueError, "source/geography/category"):
            validate_religion_snapshot_observations(invalid_scope)

        invalid_value = observations.copy()
        invalid_value.loc[0, "value"] = 101
        with self.assertRaisesRegex(ValueError, "between 0 and 100"):
            validate_religion_snapshot_observations(invalid_value)

        live_data = observations.copy()
        live_data.loc[0, "source_maturity"] = "automatically_refreshed"
        with self.assertRaisesRegex(ValueError, "curated and static"):
            validate_religion_snapshot_observations(live_data)

    def test_chart_is_a_source_state_chart_not_a_prevalence_chart(self):
        figure = build_religion_figure("all", "all", COLORS)
        self.assertIn("aucun taux religieux", figure.layout.title.text)
        self.assertTrue(len(figure.data) > 0)


if __name__ == "__main__":
    unittest.main()
