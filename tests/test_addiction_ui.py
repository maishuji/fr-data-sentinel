"""Addiction UI regressions against small gold snapshots, without ingestion."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pandas as pd

import app as dashboard
from france_dashboard.countries import COUNTRIES
from france_dashboard.international import ADDICTION_INDICATORS, INTERNATIONAL_SOURCES
from france_dashboard import international_page as page
from france_dashboard.international_view import (
    build_international_figure, international_rows, latest_comparison_rows, latest_period,
)

SMOKING = "addiction_current_smoking_share"
ALCOHOL = "addiction_recorded_alcohol_per_adult"
TAIWAN = "addiction_taiwan_current_cigarette_smoking_share"
MORTALITY = "addiction_drug_dependence_mortality_rate"
GHE_ALCOHOL = "addiction_alcohol_use_disorder_crude_mortality_rate"
GHE_DRUG = "addiction_drug_use_disorder_crude_mortality_rate"



def snapshot():
    """Unequal coverage, uncertainty, a gap, and a break; no WHO Taiwan data."""
    records = []
    for indicator, code, years in (
        (SMOKING, "FR", [2015, 2020, 2022]), (SMOKING, "DE", [2015, 2020]),
        (ALCOHOL, "FR", [2020, 2021, 2023, 2024]), (ALCOHOL, "DE", [2020, 2021]),
        (TAIWAN, "TW", [2020, 2022]), (MORTALITY, "FR", [2022, 2023]),
        (GHE_ALCOHOL, "FR", [2019, 2023]), (GHE_DRUG, "FR", [2019, 2023]),
    ):
        contract = ADDICTION_INDICATORS[indicator]
        for year in years:
            records.append({
                "indicator_id": indicator, "geography_id": code,
                "geography_name": COUNTRIES[code]["display_name"], "source_entity": code,
                "comparison_group": "international", "period": str(year),
                "value": 9.876 if indicator == ALCOHOL else 0.53 if indicator == MORTALITY else 5.2 if indicator == GHE_ALCOHOL else 2.6 if indicator == GHE_DRUG else 21.3,
                "value_lower": 19.1 if indicator == SMOKING else None,
                "value_upper": 23.8 if indicator == SMOKING else None,
                "source_id": contract["source_id"], "unit": contract["unit"],
                "status": "published" if indicator != SMOKING else "modelled",
                "reference_type": contract["reference_type"], "measure_type": contract["measure_type"],
                "population_group": contract["population_group"], "denominator": contract["denominator"],
                "comparability": contract["comparability"],
                "break_id": "source break" if indicator == ALCOHOL and year == 2024 else "",
                "notes": "Source comment: definition retained", "source_release": "2026",
            })
    return pd.DataFrame(records)


def components(component):
    """Traverse actual Dash components without depending on layout positions."""
    if isinstance(component, (list, tuple)):
        for child in component:
            yield from components(child)
    elif hasattr(component, "to_plotly_json"):
        yield component
        yield from components(getattr(component, "children", []))


class AddictionUITests(unittest.TestCase):
    def _country_callback(self, client, region, section, selected, selection_state):
        key = next(key for key in dashboard.app.callback_map if "international-countries.options" in key)
        outputs = dashboard.app.callback_map[key]["output"]
        response = client.post("/_dash-update-component", json={
            "output": key,
            "outputs": [{"id": output.component_id, "property": output.component_property} for output in outputs],
            "inputs": [{"id": "international-region", "property": "value", "value": region},
                       {"id": "international-section", "property": "value", "value": section}],
            "state": [{"id": "international-countries", "property": "value", "value": selected},
                      {"id": "international-country-selection", "property": "data", "value": selection_state}],
            "changedPropIds": ["international-section.value", "international-region.value"],
        })
        self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
        result = response.get_json()["response"]
        return result["international-countries"], result["international-country-selection"]["data"]

    def test_layout_callback_first_entry_uses_addiction_defaults_not_gdp_state(self):
        for with_gdp in (False, True):
            with self.subTest(with_gdp=with_gdp):
                data = snapshot()
                if with_gdp:
                    gdp = data.loc[data.indicator_id.eq(SMOKING) & data.period.eq("2020")].copy()
                    gdp["indicator_id"] = "international_gdp_per_capita_ppp"
                    data = pd.concat([data, gdp], ignore_index=True)
                layout = page.international_layout(data, dashboard._panel, {}, dashboard.COLORS)  # pylint: disable=protected-access
                controls = {component.id: component for component in components(layout) if hasattr(component, "id")}
                self.assertIn("international-country-selection", controls)
                selected = controls["international-countries"].value
                self.assertEqual(selected, ["FR", "DE"] if with_gdp else [])
                selection_state = controls["international-country-selection"].data
                with patch.object(dashboard, "DATA", data):
                    client = dashboard.app.server.test_client()
                    initial, selection_state = self._country_callback(client, "all", "existing", selected, selection_state)
                    self.assertEqual(initial["value"], selected)
                    addiction, selection_state = self._country_callback(client, "all", "addiction", initial["value"], selection_state)
                    for code in ("FR", "JP", "TW", "KR", "DE"):
                        self.assertIn(code, addiction["value"])
                    self.assertEqual(len(addiction["options"]), 15)
                    _, selection_state = self._country_callback(client, "all", "existing", ["JP", "TW"], selection_state)
                    restored, selection_state = self._country_callback(client, "all", "addiction", [], selection_state)
                    self.assertEqual(restored["value"], ["JP", "TW"])
                    regional, selection_state = self._country_callback(client, "Asia", "addiction", restored["value"], selection_state)
                    self.assertEqual(regional["value"], ["JP", "TW"])
                    _, selection_state = self._country_callback(client, "all", "demography", [], selection_state)
                    empty, selection_state = self._country_callback(client, "all", "addiction", ["FR"], selection_state)
                    self.assertEqual(empty["value"], [])
                    empty, _ = self._country_callback(client, "Europe", "addiction", [], selection_state)
                    self.assertEqual(empty["value"], [])

    def test_non_addiction_callback_keeps_previous_section_behavior(self):
        layout = page.international_layout(snapshot(), dashboard._panel, {}, dashboard.COLORS)  # pylint: disable=protected-access
        controls = {component.id: component for component in components(layout) if hasattr(component, "id")}
        self.assertIn("international-country-selection", controls)
        selection_state = controls["international-country-selection"].data
        with patch.object(dashboard, "DATA", snapshot()):
            client = dashboard.app.server.test_client()
            for section, region, selected in (("demography", "all", ["DE"]), ("existing", "Europe", ["DE"]),
                                               ("demography", "Asia", []), ("existing", "all", [])):
                expected_options, expected_selected = dashboard.update_international_country_options(region, section, selected)
                result, selection_state = self._country_callback(client, region, section, selected, selection_state)
                self.assertEqual(result, {"options": expected_options, "value": expected_selected})

    def test_provenance_is_bounded_latest_country_table_and_csv_is_lossless(self):
        base = snapshot().iloc[0].to_dict()
        records = []
        for code, country in COUNTRIES.items():
            if code == "TW":
                continue
            for year in range(2000, 2025):
                records.append({**base, "geography_id": code, "geography_name": country["display_name"],
                                "period": str(year), "source_release": "WHO snapshot release 2026",
                                "retrieved_at": "2026-10-08T12:00:00Z",
                                "notes": "Source-specific qualifier: includes imputation. " + json.dumps({
                                    "Comments": f"comment-{code}-{year}", "Date": "2026-09-01T00:00:00Z", "Id": year,
                                }) + " " + json.dumps({"source_manifest": "MANIFEST_ONLY_" * 1000})})
        data = pd.DataFrame(records)
        self.assertEqual(len(data), 350)
        note = page.international_source_note(data, SMOKING, list(COUNTRIES), dashboard.COLORS)
        details = [component for component in components(note) if component.__class__.__name__ == "Details"]
        self.assertEqual(len(details), 1)
        tables = [component for component in components(details[0]) if component.__class__.__name__ == "Table"]
        self.assertEqual(len(tables), 1)
        self.assertEqual(len(tables[0].children[1].children), 14)
        text = str(note)
        self.assertLess(len(text), 50000)
        for label in ("WHO snapshot release 2026", "2026-10-08T12:00:00Z", "includes imputation", "comment-FR-2024", "CSV", "2026-09-01"):
            self.assertIn(label, text)
        self.assertNotIn("comment-FR-2000", text)
        self.assertNotIn("MANIFEST_ONLY_", text)
        figure = build_international_figure(data, SMOKING, ["FR"], [2024, 2024])
        self.assertFalse(any("MANIFEST_ONLY_" in str(trace.customdata) for trace in figure.data))
        with patch.object(dashboard, "DATA", data):
            exported = dashboard.download_international(1, SMOKING, ["FR"], [2000, 2024])
        csv = pd.read_csv(io.StringIO(exported["content"]))
        self.assertEqual(csv.notes.tolist(), data.loc[data.geography_id.eq("FR"), "notes"].tolist())

    def test_provenance_keeps_plain_source_notes_and_bounds_long_comments(self):
        data = snapshot()
        data["notes"] = "Source comment: " + "long detail " * 1000
        data["retrieved_at"] = "2026-10-08T12:00:00Z"
        text = str(page.international_source_note(data, TAIWAN, ["TW"], dashboard.COLORS))
        self.assertIn("Source comment", text)
        self.assertIn("2026-10-08T12:00:00Z", text)
        self.assertIn("CSV", text)
        self.assertLess(len(text), 30000)
        missing = data.drop(columns=["notes", "source_release", "retrieved_at"])
        text = str(page.international_source_note(missing, SMOKING, ["FR"], dashboard.COLORS))
        self.assertIn("Non fourni", text)


    def test_layout_and_routing_separate_addiction_from_existing_and_demography(self):
        layout = str(page.international_layout(snapshot(), dashboard._panel, {}, dashboard.COLORS))  # pylint: disable=protected-access
        self.assertIn("Addictions — usages et conséquences", layout)
        options, default = page.section_indicator_options("addiction")
        self.assertEqual({option["value"] for option in options}, {SMOKING, ALCOHOL, TAIWAN, MORTALITY, GHE_ALCOHOL, GHE_DRUG})
        self.assertEqual(default, SMOKING)
        for section in ("existing", "demography"):
            options, _ = page.section_indicator_options(section)
            self.assertFalse({SMOKING, ALCOHOL, TAIWAN, MORTALITY, GHE_ALCOHOL, GHE_DRUG} & {option["value"] for option in options})

    def test_all_fifteen_options_and_defaults_do_not_require_gdp(self):
        with patch.object(dashboard, "DATA", pd.DataFrame()):
            options, selected = dashboard.update_international_country_options("all", "addiction")
        self.assertEqual({option["value"] for option in options}, set(COUNTRIES))
        self.assertEqual(len(options), 15)
        for code in ("FR", "JP", "KR", "TW", "DE"):
            self.assertIn(code, selected)
        for label in ("Japan", "Taiwan (ROC)", "South Korea"):
            self.assertIn(label, str(options))

    def test_selection_state_preserves_deselection_and_region_intersection(self):
        with patch.object(dashboard, "DATA", snapshot()):
            _, selected = dashboard.update_international_country_options("all", "addiction", ["JP", "TW"])
            self.assertEqual(selected, ["JP", "TW"])
            _, selected = dashboard.update_international_country_options("Europe", "addiction", ["JP", "DE"])
            self.assertEqual(selected, ["DE"])
            _, selected = dashboard.update_international_country_options("all", "addiction", [])
            self.assertEqual(selected, [])
            _, selected = dashboard.update_international_country_options("Europe", "addiction", ["JP"])
            self.assertEqual(selected, [])

    def test_common_year_and_no_fallback_with_explicit_period_options(self):
        data = snapshot()
        self.assertEqual(latest_period(data, SMOKING, ["FR", "DE"]), "2020")
        self.assertEqual(latest_period(data, SMOKING, ["FR", "DE"], [2015, 2019]), "2015")
        self.assertIsNone(latest_period(data, SMOKING, ["FR", "JP"]))
        self.assertIsNone(latest_period(data, SMOKING, []))
        self.assertTrue(latest_comparison_rows(data, SMOKING, ["FR", "JP"], None).empty)
        with patch.object(dashboard, "DATA", data):
            options, selected = dashboard.update_international_period_options(SMOKING, ["FR", "JP"], [2020, 2022])
        self.assertEqual({option["value"] for option in options}, {"2020", "2022"})
        self.assertIsNone(selected)

    def test_missing_countries_are_table_rows_even_without_common_year(self):
        table = page.international_table(snapshot(), SMOKING, ["FR", "JP", "TW"], None,
                                         dashboard._format_number, dashboard.COLORS)  # pylint: disable=protected-access
        text = str(table)
        self.assertIn("Aucune année commune", text)
        self.assertIn("Table(", text)
        for country in ("France", "Japan", "Taiwan (ROC)"):
            self.assertIn(country, text)
        self.assertNotIn("21,3", text)
        explicit = str(page.international_table(snapshot(), SMOKING, ["FR", "JP"], "2022",
                                               dashboard._format_number, dashboard.COLORS))  # pylint: disable=protected-access
        self.assertIn("21,3", explicit)
        self.assertIn("Indisponible", explicit)
        self.assertIn("Focus France", explicit)
        without_france = str(page.international_table(snapshot(), SMOKING, ["DE"], "2020",
                                                     dashboard._format_number, dashboard.COLORS))  # pylint: disable=protected-access
        self.assertNotIn("Focus France", without_france)

    def test_smoking_is_unconnected_scatter_with_asymmetric_uncertainty(self):
        figure = build_international_figure(snapshot(), SMOKING, ["FR", "DE"], [2020, 2022])
        self.assertEqual(len(figure.data), 2)
        self.assertTrue(all(trace.mode == "markers" for trace in figure.data))
        france = next(trace for trace in figure.data if trace.name == "France")
        self.assertEqual(list(france.x), [2020, 2022])
        self.assertAlmostEqual(france.error_y.array[0], 2.5)
        self.assertAlmostEqual(france.error_y.arrayminus[0], 2.2)
        self.assertFalse(france.error_y.symmetric)

    def test_smoking_without_bounds_still_uses_points(self):
        data = snapshot().drop(columns=["value_lower", "value_upper"])
        figure = build_international_figure(data, SMOKING, ["FR"])
        self.assertEqual(figure.data[0].mode, "markers")
        self.assertIsNone(figure.data[0].error_y.array)

    def test_annual_alcohol_splits_gaps_and_breaks_and_keeps_three_decimals(self):
        figure = build_international_figure(snapshot(), ALCOHOL, ["FR"])
        self.assertEqual([list(trace.x) for trace in figure.data], [[2020, 2021], [2023], [2024]])
        self.assertTrue(all(not trace.connectgaps for trace in figure.data))
        table = str(page.international_table(snapshot(), ALCOHOL, ["FR"], "2024",
                                            dashboard._format_number, dashboard.COLORS))  # pylint: disable=protected-access
        self.assertIn("9,876", table)

    def test_intervals_are_visible_in_table(self):
        text = str(page.international_table(snapshot(), SMOKING, ["FR"], "2022",
                                           dashboard._format_number, dashboard.COLORS))  # pylint: disable=protected-access
        self.assertIn("19,1", text)
        self.assertIn("23,8", text)
        self.assertIn("Intervalle", text)

    def test_national_context_never_overlays_other_countries_or_who_taiwan(self):
        data = snapshot()
        foreign = data.loc[data.indicator_id.eq(TAIWAN)].iloc[[0]].copy()
        foreign["geography_id"] = "FR"
        foreign["geography_name"] = "France"
        invalid_who = foreign.copy()
        invalid_who["indicator_id"] = SMOKING
        invalid_tw = invalid_who.copy()
        invalid_tw["geography_id"] = "TW"
        invalid_tw["comparability"] = "limited"
        data = pd.concat([data, foreign, invalid_who, invalid_tw], ignore_index=True)
        self.assertEqual(set(international_rows(data, TAIWAN, ["FR", "TW"]).geography_id), {"TW"})
        self.assertEqual(set(international_rows(data, SMOKING).geography_id), {"FR", "DE"})
        figure = build_international_figure(data, TAIWAN, ["FR", "TW"])
        self.assertEqual({trace.name for trace in figure.data}, {"Taiwan (ROC)"})
        self.assertIn("non comparable", str(figure.layout).lower())
        with patch.object(dashboard, "DATA", data):
            exported = dashboard.download_international(1, TAIWAN, ["FR", "TW"])
        self.assertEqual(set(pd.read_csv(io.StringIO(exported["content"])).geography_id), {"TW"})
        text = str(page.international_table(data, TAIWAN, ["FR", "TW"], "2020",
                                           dashboard._format_number, dashboard.COLORS))  # pylint: disable=protected-access
        self.assertIn("Indisponible", text)
        self.assertIn("not_comparable", text)

    def test_unusable_and_projection_rows_are_excluded_everywhere(self):
        data = snapshot()
        data.loc[data.indicator_id.eq(SMOKING) & data.period.eq("2022"), "status"] = "projection"
        data.loc[data.indicator_id.eq(ALCOHOL) & data.period.eq("2024"), "value"] = float("inf")
        self.assertEqual(latest_period(data, SMOKING, ["FR"]), "2020")
        self.assertNotIn("2022", set(international_rows(data, SMOKING).period))
        self.assertNotIn("2024", set(international_rows(data, ALCOHOL).period))
        data.loc[data.indicator_id.eq(TAIWAN), "reference_type"] = "projected"
        self.assertTrue(international_rows(data, TAIWAN).empty)

    def test_year_range_is_identical_in_chart_table_notes_and_csv(self):
        with patch.object(dashboard, "DATA", snapshot()):
            figure, table, note = dashboard.update_international_view(SMOKING, ["FR"], "2022", [2020, 2020])
            result = dashboard.download_international(1, SMOKING, ["FR"], [2020, 2020])
        self.assertEqual(list(figure.data[0].x), [2020])
        self.assertNotIn("21,3", str(table))
        self.assertIn("Indisponible", str(table))
        exported = pd.read_csv(io.StringIO(result["content"]))
        self.assertEqual(set(exported.period), {2020})
        self.assertIn("value_lower", exported)
        self.assertIn("value_upper", exported)
        self.assertIn("Source comment", str(note))
        self.assertIn("definition retained", exported.notes.iloc[0])

    def test_availability_matrix_uses_actual_usable_gold_rows_for_all_fifteen(self):
        matrix = page.addiction_availability_matrix(snapshot(), dashboard.COLORS)
        text = str(matrix)
        self.assertIn("Disponibilité", text)
        self.assertIn("2015–2022", text)
        self.assertIn("Indisponible", text)
        self.assertIn("hors WHO", text)
        self.assertIn("18+", text)
        table = matrix.children[-1]
        country_rows = table.children[1].children
        self.assertEqual(len(country_rows), 15)
        self.assertTrue(all(len(row.children) == 7 for row in country_rows))
        by_country = {row.children[0].children: row for row in country_rows}
        japan_cells = str(by_country["Japan"])
        self.assertNotIn("Disponible :", japan_cells)
        taiwan_cells = str(by_country["Taiwan (ROC)"])
        self.assertEqual(taiwan_cells.count("hors WHO"), 2)
        self.assertIn("Disponible : 2020–2022", taiwan_cells)
        unusable = snapshot()
        unusable.loc[unusable.geography_id.eq("FR"), "value"] = None
        missing = str(page.addiction_availability_matrix(unusable, dashboard.COLORS).children[-1].children[1].children[0])
        self.assertNotIn("Disponible :", missing)
        for country in COUNTRIES.values():
            self.assertIn(country["display_name"], text)
        empty = str(page.addiction_availability_matrix(pd.DataFrame(), dashboard.COLORS))
        self.assertNotIn("2015", empty)
        self.assertIn("Indisponible", empty)


    def test_notes_explain_population_frequency_modelled_values_and_dependence(self):
        text = str(page.international_source_note(snapshot(), SMOKING, ["FR", "TW"], dashboard.COLORS))
        for label in ("15+", "18+", "irréguli", "modélis", "dépendance", "projections", "WHO", "Source comment"):
            self.assertIn(label, text)
        self.assertNotIn("cycle d’évaluation", text)
        self.assertIn(ADDICTION_INDICATORS[SMOKING]["source_id"], text)
        self.assertIn(INTERNATIONAL_SOURCES[ADDICTION_INDICATORS[SMOKING]["source_id"]]["dataset_url"], text)
        national = str(page.international_source_note(snapshot(), TAIWAN, ["FR", "TW"], dashboard.COLORS))
        self.assertIn("non comparable", national.lower())
        self.assertIn(INTERNATIONAL_SOURCES[ADDICTION_INDICATORS[TAIWAN]["source_id"]]["dataset_url"], national)
        self.assertIn("Fréquence : annuelle", national)
        mortality_table = str(page.addiction_availability_matrix(snapshot(), dashboard.COLORS))
        self.assertIn("11-country European cohort", mortality_table)
        self.assertIn("Indisponible — outside Eurostat cohort", mortality_table)
        mortality = str(page.international_source_note(snapshot(), MORTALITY, ["FR", "JP"], dashboard.COLORS))
        for term in ("not a measure of all drug-induced deaths", "F11–F16", "Eurostat"):
            self.assertIn(term, mortality)
        ghe_note = str(page.international_source_note(snapshot(), GHE_DRUG, ["FR", "TW"], dashboard.COLORS))
        for term in ("cause 870", "crude", "not drug-use-disorder prevalence", "Taiwan (ROC)"):
            self.assertIn(term, ghe_note)
        self.assertIn("14-country WHO GHE cohort", str(page.addiction_availability_matrix(snapshot(), dashboard.COLORS)))

    def test_empty_gold_with_year_range_and_empty_selection_is_safe(self):
        with patch.object(dashboard, "DATA", pd.DataFrame()):
            figure, table, note = dashboard.update_international_view(SMOKING, [], None, [2020, 2024])
            result = dashboard.download_international(1, SMOKING, [], [2020, 2024])
        self.assertEqual(len(figure.data), 0)
        self.assertIn("Aucune", str(table))
        self.assertIn("Disponibilité", str(note))
        self.assertNotIn("France", result["content"])

    def test_numeric_load_retains_uncertainty_and_csv_metadata(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "gold.csv"
            snapshot().to_csv(path, index=False)
            with patch.object(dashboard, "GOLD_DATA_PATH", path):
                data = dashboard.load_indicators()
        self.assertTrue(pd.api.types.is_numeric_dtype(data.value_lower))
        self.assertTrue(pd.api.types.is_numeric_dtype(data.value_upper))
        self.assertIn("notes", dashboard.COMMON_DOWNLOAD_COLUMNS)


if __name__ == "__main__":
    unittest.main()
