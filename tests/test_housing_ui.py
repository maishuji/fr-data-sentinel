"""The « Logement » page (housing PRD, M4): prices, property tax, comparison, home cards."""

import json
import unittest

import pandas as pd
from dash import Patch

from france_dashboard import housing_page as page
from france_dashboard import routing

def apply_patch(figure: dict, update: Patch) -> dict:
    """Apply the Assign operations of a Dash Patch, as the browser does."""
    for operation in update.to_plotly_json()["operations"]:
        assert operation["operation"] == "Assign", operation
        *path, last = operation["location"]
        target = figure
        for key in path:
            target = target[key]
        target[last] = operation["params"]["value"]
    return figure


def drawn(figure: dict) -> tuple:
    """What the visitor sees: the two traces, the annotations, the title and the summary."""
    keys = ("locations", "z", "text", "showscale", "zmin", "zmax", "name")
    traces = tuple(tuple((key, str(trace.get(key))) for key in keys) for trace in figure["data"])
    layout = figure["layout"]
    annotations = json.dumps(layout.get("annotations"), sort_keys=True)
    return (traces, annotations, layout["title"]["text"], layout["margin"]["t"], layout["meta"]["summary"],
            str(figure["data"][1]["colorbar"]["title"]["text"]))


COLORS = {"blue": "#135c8c", "muted": "#586b7c", "line": "#d9e1e7"}


def price(indicator, geography, value, count=200, period="2024", status="published", name=None):
    return {"indicator_id": indicator, "period": period, "geography_id": geography,
            "geography_name": name or geography, "value": value, "count": count, "value_lower": value * 0.7,
            "value_upper": value * 1.4, "status": status, "unit": "€", "break_id": ""}


def tax(indicator, geography, period, value, name=None):
    return {"indicator_id": indicator, "period": period, "geography_id": geography,
            "geography_name": name or geography, "value": value, "count": 100, "status": "published",
            "unit": "", "break_id": ""}


def data():
    rows = []
    for period, scale in (("2022", 1.0), ("2024", 1.1)):
        rows += [
            price("housing_house_median_price", "FRANCE-DVF", 200_000 * scale, 400_000, period, name="France"),
            price("housing_house_median_price", "DEP-75", 1_300_000 * scale, 95, period, name="Paris"),
            price("housing_house_median_price", "DEP-23", 70_000 * scale, 1_700, period, name="Creuse"),
            price("housing_house_median_price", "DEP-974", 240_000 * scale, 2_600, period, name="La Réunion"),
            price("housing_house_median_price", "REG-11", 400_000 * scale, 30_000, period, name="Île-de-France"),
            price("housing_apartment_median_price", "FRANCE-DVF", 160_000 * scale, 300_000, period, name="France"),
            price("housing_house_mean_price", "FRANCE-DVF", 250_000 * scale, 400_000, period, name="France"),
        ]
    rows.append({**price("housing_house_median_price", "DEP-48", 1.0, 12, "2024", name="Lozère"),
                 "value": None, "value_lower": None, "value_upper": None, "status": "suppressed"})
    for geography in ("FR", "FRANCE-DVF", "DEP-75"):
        shift = 1.0 if geography == "FRANCE-DVF" else 0.0  # the comparison must read the DVF scope
        for period, owner, rate in (("2022", 100.0, 100.0), ("2023", 110.5 + shift, 103.2), ("2024", 115.8 + shift, 104.1)):
            rows += [tax("housing_tfpb_owner_index", geography, period, owner, "Paris" if geography == "DEP-75" else "France"),
                     tax("housing_tfpb_rate_index", geography, period, rate)]
        rows.append(tax("housing_tfpb_average_rate", geography, "2024", 40.3, "Paris" if geography == "DEP-75" else None))
    rows += [tax("housing_revaluation_coefficient", "FR", year, value)
             for year, value in (("2022", 1.034), ("2023", 1.071), ("2024", 1.039))]
    rows += [tax("hicp_inflation_rate", "FR", year, value) for year, value in (("2022", 5.9), ("2023", 5.7), ("2024", 2.3))]
    return pd.DataFrame(rows)


class PricePageTests(unittest.TestCase):
    def setUp(self):
        self.data = data()

    def test_ranking_table_and_export_share_the_selection(self):
        rows = page.price_rows(self.data, "house", "median", "2024", "DEP")
        self.assertEqual(rows["geography_name"].tolist()[:3], ["Paris", "La Réunion", "Creuse"])
        table = str(page.price_table(self.data, "house", "median", "2024", "DEP"))
        self.assertIn("Moins de 100 ventes", table)  # Paris, 95 sales
        self.assertIn("Moins de 30 ventes : non publié", table)  # Lozère
        self.assertIn("Non couvert par DVF", table)
        figure = page.build_price_ranking(self.data, "house", "median", "2024", "DEP")
        self.assertNotIn("Lozère", list(figure.data[0].y))  # no value, no bar
        regions = page.price_rows(self.data, "house", "median", "2024", "REG")
        self.assertEqual(regions["geography_id"].tolist(), ["REG-11"])
        export = page.price_download_rows(self.data, "house", "median", "2024")
        self.assertIn("FRANCE-DVF", set(export["geography_id"]))

    def test_map_greys_every_department_without_a_value(self):
        figure = page.build_price_map(self.data, "house", "median", "2024")
        grey, values = figure.data
        self.assertEqual(sorted(values.locations), ["23", "75"])  # overseas departments are in the table
        self.assertNotIn(0, list(values.z))
        self.assertEqual(len(grey.locations) + len(values.locations), 96)  # no department left undrawn
        reasons = dict(zip(grey.locations, grey.text))
        self.assertIn("Moselle (57)", reasons["57"])
        self.assertIn(page.UNCOVERED_TEXT, reasons["67"])
        self.assertIn(page.SUPPRESSED_TEXT, reasons["48"])  # Lozère, under 30 sales
        self.assertIn("Aucune donnée", reasons["01"])
        self.assertNotEqual(page.GREY, values.colorscale[0][1])
        self.assertIn("ODbL", str(figure.layout.annotations))
        self.assertIn("€", figure.layout.meta["summary"])

    def test_patch_gives_the_same_map_as_a_fresh_build(self):
        empty = pd.DataFrame()
        selections = ((self.data, "apartment", "median", "2024"), (self.data, "house", "median", "2022"),
                      (empty, "house", "median", ""), (self.data, "house", "median", "2024"))
        current = page.build_price_map(empty, "house", "median", "").to_plotly_json()  # demo Gold: no housing rows
        for frame, kind, measure, year in selections:
            with self.subTest(kind=kind, year=year, empty=frame.empty):
                update = page.patch_price_map(frame, kind, measure, year)
                self.assertNotIn("geojson", str(update.to_plotly_json()))
                current = apply_patch(current, update)
                self.assertEqual(drawn(current), drawn(page.build_price_map(frame, kind, measure, year).to_plotly_json()))
        self.assertEqual(len(current["data"]), 2)

    def test_boundaries_stay_light(self):
        boundaries = page.metropolitan_boundaries()
        self.assertEqual(len(boundaries["features"]), 96)
        self.assertLess(len(str(boundaries)), 400_000)

    def test_headline_names_the_scope_count_and_spread(self):
        headline = str(page.price_headline(self.data, "house", "median", "2024"))
        self.assertIn("France hors Alsace, Moselle et Mayotte", headline)
        self.assertIn(r"400\u202f000 ventes", headline)  # str() escapes the narrow space
        self.assertIn("moyenne", headline)

    def test_empty_data_explains_itself(self):
        empty = pd.DataFrame()
        self.assertEqual(page.price_years(empty), [])
        figure = page.build_price_map(empty, "house", "median", "")
        self.assertIn("Prix médian", figure.layout.title.text)
        self.assertEqual(len(figure.data), 2)  # so a later selection can be patched in
        self.assertIn("disponibles", figure.layout.annotations[0].text)
        self.assertIn("disponibles", str(page.price_headline(empty, "house", "median", "")))


class TaxPageTests(unittest.TestCase):
    def setUp(self):
        self.data = data()

    def test_index_chart_and_decomposition(self):
        figure = page.build_tax_figure(self.data, "DEP-75")
        names = {trace.name for trace in figure.data}
        self.assertEqual(names, {"Montant payé (revalorisation et taux)", "Taux votés seuls", "France, montant payé"})
        note = str(page.tax_note(self.data, "FR"))
        self.assertIn("1,158", note)
        self.assertIn("1,113", note)  # 1.071 × 1.039, the 2022 coefficient is the base
        self.assertIn("1,041", note)

    def test_geographies_list_france_first(self):
        self.assertEqual(page.tax_geographies(self.data)[0], ("FR", "France"))


class PartialDataTests(unittest.TestCase):
    def test_gaps_never_produce_a_figure(self):
        frame = data()
        no_rate = frame[~(frame["indicator_id"].eq("housing_tfpb_rate_index") & frame["period"].eq("2024"))]
        self.assertIn("disponibles", str(page.tax_note(no_rate, "FR")))
        gap = frame[~(frame["indicator_id"].eq("hicp_inflation_rate") & frame["period"].eq("2023"))]
        hicp = page.comparison_series(gap)["Prix à la consommation (IPCH)"]
        self.assertEqual(hicp["period"].tolist(), ["2022"])  # 2024 is not chained across the gap
        missing = frame.assign(value=frame["value"].where(
            ~(frame["indicator_id"].eq("hicp_inflation_rate") & frame["period"].eq("2023"))))
        hicp = page.comparison_series(missing)["Prix à la consommation (IPCH)"]
        self.assertEqual(hicp["period"].tolist(), ["2022"])  # nor across a missing value
        no_mean = frame.assign(value=frame["value"].where(~frame["indicator_id"].eq("housing_house_mean_price")))
        self.assertNotIn("moyenne", str(page.price_headline(no_mean, "house", "median", "2024")))

    def test_region_table_names_what_dvf_does_not_cover(self):
        self.assertIn("Grand Est, Mayotte", str(page.price_table(data(), "house", "median", "2024", "REG")))


class ComparisonTests(unittest.TestCase):
    def test_series_start_at_100_in_2022(self):
        series = page.comparison_series(data())
        self.assertEqual(set(series), {"Prix médian des maisons", "Prix médian des appartements",
                                       "Taxe foncière, bien inchangé", "Prix à la consommation (IPCH)"})
        for rows in series.values():
            self.assertAlmostEqual(rows.loc[rows["period"].eq("2022"), "value"].iloc[0], 100.0)
        hicp = series["Prix à la consommation (IPCH)"].set_index("period")["value"]
        self.assertAlmostEqual(hicp["2024"], 100 * 1.057 * 1.023)
        tax_line = series["Taxe foncière, bien inchangé"].set_index("period")["value"]
        self.assertAlmostEqual(tax_line["2024"], 116.8)  # FRANCE-DVF, not FR
        figure = page.build_comparison_figure(data())
        self.assertEqual({trace.yaxis or "y" for trace in figure.data}, {"y"})  # one axis only (PRD P4)


class NavigationTests(unittest.TestCase):
    def test_logement_follows_niveau_de_vie(self):
        slugs = [entry.slug for entry in routing.PAGES]
        self.assertEqual(slugs.index("logement"), slugs.index("niveau-de-vie") + 1)
        sections = [section.slug for section in routing.PAGE_BY_SLUG["logement"].sections]
        self.assertEqual(sections, ["prix", "taxe-fonciere", "prix-et-taxe"])


if __name__ == "__main__":
    unittest.main()
