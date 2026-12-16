"""Regression tests for the safety-by-nationality share and count views."""

import unittest
from io import StringIO
from unittest.mock import patch

import pandas as pd

import app as dashboard
from app import _crime_nationality_page
from france_dashboard.analysis import RESIDENT_POPULATION_LABEL, foreign_share_rows

VICTIMS, SUSPECTS = "Victimes enregistrées", "Mis en cause"


def _row(indicator_id, period, value, **extra):
    return {
        "indicator_id": indicator_id, "period": period, "geography_id": "FR", "geography_name": "France",
        "value": value, "count": value, "unit": "u", "source_id": "s", "source_release": "r",
        "retrieved_at": "2026-01-01", "status": "published", "break_id": "", "notes": "",
        "category": "", "population_group": "", "nationality": "", **extra,
    }


def _data():
    rows = []
    for group, counts in (
        (VICTIMS, {"2022": (90, 10), "2023": (80, 20), "2024": (60, 40), "2025": (75, 25)}),
        (SUSPECTS, {"2022": (70, 30), "2023": (50, None), "2024": (85, 15), "2025": (0, 0)}),
    ):
        for period, values in counts.items():
            for nationality, value in zip(("Française", "Étrangère"), values):
                rows.append(_row(
                    "recorded_safety_nationality", period, value, category="Homicides",
                    population_group=group, nationality=nationality,
                    status="secret statistique" if value is None else "published",
                ))
    for period, value in (("2021", 7.7), ("2022", 7.8), ("2023", 8.2), ("2024", 8.8)):
        rows.append(_row("foreign_population_share", period, value,
                         break_id="census_2024" if period == "2024" else "",
                         status="provisoire" if period == "2024" else "published"))
    return pd.DataFrame(rows)


def _share(rows, group):
    return rows[rows["population_group"].eq(group)].set_index("period")["value"]


class SafetyNationalityTests(unittest.TestCase):
    def setUp(self):
        patcher = patch.object(dashboard, "DATA", _data())
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_share_uses_both_published_counts_of_the_same_cell(self):
        rows = foreign_share_rows(_data(), "Homicides")
        self.assertEqual(_share(rows, VICTIMS).tolist(), [10, 20, 40, 25])
        self.assertEqual(_share(rows, SUSPECTS)["2022"], 30)
        self.assertEqual(_share(rows, SUSPECTS)["2024"], 15)

    def test_missing_suppressed_and_zero_cells_have_no_share(self):
        data = _data()
        # A withheld cell must stay unused even if a number leaks into the row.
        data.loc[data["status"].eq("secret statistique"), "value"] = 3
        absent = data["population_group"].eq(VICTIMS) & data["period"].eq("2023") & data["nationality"].eq("Française")
        rows = foreign_share_rows(data[~absent], "Homicides")

        self.assertTrue(pd.isna(_share(rows, SUSPECTS)["2023"]))
        self.assertTrue(pd.isna(_share(rows, SUSPECTS)["2025"]))
        self.assertTrue(pd.isna(_share(rows, VICTIMS)["2023"]))
        withheld = rows[rows["population_group"].eq(SUSPECTS) & rows["period"].eq("2023")].iloc[0]
        self.assertTrue(pd.isna(withheld["foreign_count"]))
        self.assertEqual(withheld["french_count"], 50)

    def test_context_matches_years_without_extrapolation(self):
        context = _share(foreign_share_rows(_data(), "Homicides"), RESIDENT_POPULATION_LABEL)
        self.assertEqual(context.to_dict(), {"2022": 7.8, "2023": 8.2, "2024": 8.8})

    def test_default_view_shows_both_groups_and_context(self):
        self.assertRegex(str(_crime_nationality_page()), r"value='share'.*id='crime-nationality-view'")
        figure, note = dashboard.update_crime_nationality_chart("share", "all", "Homicides")
        self.assertEqual({trace.name for trace in figure.data}, {VICTIMS, SUSPECTS, RESIDENT_POPULATION_LABEL})
        # The flagged 2024 break splits the context line.
        context = [list(trace.x) for trace in figure.data if trace.name == RESIDENT_POPULATION_LABEL]
        self.assertEqual(context, [[2022, 2023], [2024]])
        text = str(note)
        for expected in ("ni un rapport de risque ni un taux", "ne signifie pas condamné", "Mis en cause 2023",
                         "aucune valeur pour 2025", "valeur provisoire pour 2024", "nationalité inconnue"):
            self.assertIn(expected, text)

    def test_exports_match_the_displayed_view(self):
        for view, group in (("share", "all"), ("share", VICTIMS), ("count", "all"), ("count", SUSPECTS)):
            with self.subTest(view=view, group=group):
                figure, _ = dashboard.update_crime_nationality_chart(view, group, "Homicides")
                payload = dashboard.download_crime_nationality(1, view, group, "Homicides")
                exported = pd.read_csv(StringIO(payload["content"]))
                shown = sorted((int(x), float(y)) for trace in figure.data for x, y in zip(trace.x, trace.y) if pd.notna(y))
                published = exported.dropna(subset=["value"])
                self.assertEqual(shown, sorted(zip(published["period"], published["value"])))
                if view == "count":
                    self.assertEqual(set(exported["nationality"]), {"Française", "Étrangère"})

    def test_unavailable_selection_returns_a_message(self):
        figure, _ = dashboard.update_crime_nationality_chart("share", "all", "Inconnue")
        self.assertIn("Aucune donnée", figure.layout.title.text)


if __name__ == "__main__":
    unittest.main()
