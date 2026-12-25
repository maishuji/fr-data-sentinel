"""Addresses, navigation, overview cards, labels and the sections added with them."""

import json
import os
import subprocess
import sys
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import pandas as pd

import app as dashboard
from france_dashboard import routing
from france_dashboard.analysis import recorded_safety_rows
from france_dashboard.international_page import section_indicator_options
from france_dashboard.international_view import (
    build_international_figure, country_selection_for_section, default_country_codes, international_rows,
    latest_comparison_rows,
)
from france_dashboard.methods_page import provenance_rows
from france_dashboard.series_page import change_text, latest_change, series_rows

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo" / "gold"
CHOICES = dashboard.ROUTE_CHOICES


def demo_data():
    frame = pd.read_csv(DEMO / "indicators.csv", dtype=str, keep_default_na=False)
    for column in ("value", "value_lower", "value_upper", "count", "denominator_value"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame


def components(component):
    if isinstance(component, (list, tuple)):
        for child in component:
            yield from components(child)
    elif hasattr(component, "to_plotly_json"):
        yield component
        yield from components(getattr(component, "children", None))


def text_of(component):
    if isinstance(component, (list, tuple)):
        return " ".join(text_of(child) for child in component)
    if hasattr(component, "to_plotly_json"):
        return text_of(getattr(component, "children", None))
    return "" if component is None else str(component)


def send(pathname, search="", changed=("url.pathname",), family="existing", **controls):
    """Run the address callback as the browser does and return only the updated props."""
    key = next(key for key in dashboard.app.callback_map if "route-notice.children" in key)
    entry = dashboard.app.callback_map[key]
    values = {"url.pathname": pathname, "url.search": search, "international-section.data": family}
    for control_id in routing.CONTROLS:
        default = next(
            CHOICES[page.slug, section.slug][1]
            for page in routing.PAGES for section in page.sections if section.control == control_id
        )
        values[f"{control_id}.value"] = controls.get(control_id.replace("-", "_"), default)

    def fill(items):
        return [{**item, "value": values[f"{item['id']}.{item['property']}"]} for item in items]

    response = dashboard.app.server.test_client().post("/_dash-update-component", json={
        "output": key,
        "outputs": [{"id": item.component_id, "property": item.component_property} for item in entry["output"]],
        "inputs": fill(entry["inputs"]), "state": fill(entry["state"]), "changedPropIds": list(changed),
    })
    return response.get_json()["response"] if response.status_code == 200 else {}


class RoutingTests(unittest.TestCase):
    def test_navigation_has_ten_tabs_in_reading_order(self):
        self.assertEqual([page.label for page in routing.PAGES], [
            "Accueil", "Économie", "Niveau de vie", "Logement", "Société", "Population", "Sécurité", "Opinions",
            "International et comparaisons", "Sources et méthodes",
        ])
        self.assertEqual(set(dashboard.BLOCK_BUILDERS), set(routing.BLOCKS))

    def test_every_address_resolves_back_to_the_same_view(self):
        for page in routing.PAGES:
            for section in page.sections:
                values, default = CHOICES.get((page.slug, section.slug), ((None,), None))
                self.assertEqual(section.control is not None, (page.slug, section.slug) in CHOICES)
                self.assertEqual(len({routing.slugify(value) for value in values}), len(values))
                for value in values:
                    route = routing.Route(page, section, value)
                    path = routing.page_path(page.slug, section.slug)
                    query = routing.query_string(route, value, CHOICES)
                    with self.subTest(path=path, query=query):
                        self.assertEqual(routing.resolve(path, query, CHOICES), route)
                        self.assertEqual(query == "", value == default)

    def test_unknown_or_tampered_addresses_fall_back(self):
        for path, search, page, section in (
            ("/nimporte", "", "accueil", "accueil"),
            ("/../etc/passwd", "", "accueil", "accueil"),
            ("/securite/inconnu", "", "securite", "faits-enregistres"),
            ("/securite/nationalite/trop/long", "", "securite", "nationalite"),
            ("/economie", "?indicateur=<script>alert(1)</script>", "economie", "indicateurs"),
            ("/economie", "?indicateur=first_residence_titles", "economie", "indicateurs"),
            ("/economie", "?indicateur=" + "x" * 10_000, "economie", "indicateurs"),
        ):
            with self.subTest(path=path, search=search[:40]):
                route = routing.resolve(path, search, CHOICES)
                self.assertEqual((route.page.slug, route.section.slug, route.known), (page, section, False))
                self.assertEqual(route.value, CHOICES.get((page, section), ((), None))[1])
        self.assertTrue(routing.resolve("/economie/", "?autre=1", CHOICES).known)
        self.assertEqual(routing.resolve(None, None, CHOICES).page, routing.HOME)

    def test_address_sets_the_view_and_its_control(self):
        result = send("/economie", "?indicateur=unemployment_rate", changed=("url.pathname", "url.search"))
        self.assertEqual(result["economy-indicator"]["value"], "unemployment_rate")
        result = send("/securite")
        self.assertFalse(result["page-securite"]["hidden"])
        self.assertTrue(result["page-accueil"]["hidden"])
        self.assertFalse(result["block-securite-faits-enregistres"]["hidden"])
        self.assertTrue(result["block-securite-nationalite"]["hidden"])
        self.assertNotIn("url", result)
        self.assertEqual(result["route"]["data"]["title"], "Sécurité — La France en données")

    def test_control_rewrites_the_query_once(self):
        changed = ("economy-indicator.value",)
        result = send("/economie", changed=changed, economy_indicator="unemployment_rate")
        self.assertEqual(result, {"url": {"search": "?indicateur=unemployment_rate"}})
        # The address now matches the control: neither direction has anything left to do.
        search = result["url"]["search"]
        self.assertEqual(send("/economie", search, changed, economy_indicator="unemployment_rate"), {})
        self.assertNotIn("economy-indicator", send("/economie", search, ("url.search",), economy_indicator="unemployment_rate"))
        self.assertEqual(send("/economie", search, changed), {"url": {"search": ""}})

    def test_controls_of_hidden_views_and_invalid_values_leave_the_address_alone(self):
        self.assertEqual(send("/", changed=("economy-indicator.value",), economy_indicator="unemployment_rate"), {})
        self.assertEqual(send("/economie", changed=("economy-indicator.value",), economy_indicator="nimporte"), {})

    def test_back_to_a_default_address_restores_the_default_control(self):
        result = send("/economie", "", ("url.search",), economy_indicator="unemployment_rate")
        self.assertEqual(result["economy-indicator"]["value"], "real_gdp_per_capita")

    def test_international_sections_switch_family_options_and_indicator_together(self):
        result = send("/international/demographie")
        self.assertEqual(result["international-section"]["data"], "demography")
        values = {option["value"] for option in result["international-indicator"]["options"]}
        self.assertIn(result["international-indicator"]["value"], values)
        self.assertFalse(result["block-international-pays"]["hidden"])

    def test_deep_links_and_service_endpoints_are_served(self):
        client = dashboard.app.server.test_client()
        for path in ("/", "/economie?indicateur=unemployment_rate", "/niveau-de-vie/aides-sociales", "/nimporte"):
            response = client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertIn(b'<html lang="fr">', response.data)
        self.assertEqual(client.get("/healthz").get_json(), {"status": "ok"})
        self.assertIn(b"france_dashboard_http_requests_total", client.get("/metrics").data)

    def test_url_prefix_applies_to_links_and_deep_links(self):
        probe = (
            "import sys, json; sys.path.insert(0, '.'); import app\n"
            "client = app.app.server.test_client()\n"
            "route = app._resolve_route('/donnees/securite', '?indicateur=vols-avec-armes')\n"
            "print(json.dumps([app._page_href('securite'), route.page.slug, route.value,"
            " app._resolve_route('/ailleurs', '').known, client.get('/donnees/securite').status_code,"
            " client.get('/healthz').status_code, client.get('/metrics').status_code]))"
        )
        environment = {
            **os.environ, "DASH_URL_BASE_PATHNAME": "/donnees/", "FRANCE_DASHBOARD_DATA_DIR": str(DEMO),
        }
        result = subprocess.run([sys.executable, "-c", probe], cwd=ROOT, env=environment, capture_output=True, encoding="utf-8", check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(result.stdout.splitlines()[-1]),
            ["/donnees/securite", "securite", "Vols avec armes", False, 200, 200, 200],
        )


class OverviewTests(unittest.TestCase):
    def setUp(self):
        patcher = patch.object(dashboard, "DATA", demo_data())
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_twelve_cards_link_to_the_section_that_shows_their_series(self):
        page = dashboard._overview_page()  # pylint: disable=protected-access
        links = [item for item in components(page) if getattr(item, "className", "") == "fdv-card"]
        expected = [(key, section) for _, cards in dashboard.OVERVIEW_THEMES for key, _, _, section in cards]
        self.assertEqual(len(links), 12)
        for link, (indicator_id, section) in zip(links, expected):
            path, _, query = link.href.partition("?")
            route = routing.resolve(path, query, CHOICES)
            with self.subTest(indicator_id=indicator_id):
                self.assertEqual(type(link).__name__, "Link")
                self.assertTrue(route.known)
                self.assertIn(section, (None, route.section.slug))
                if route.page.slug == "economie" or indicator_id == "tertiary_attainment_25_34":
                    self.assertEqual(route.value, indicator_id)
        text = text_of(links)
        for expected_text in ("83,0", "1,42 ", "115,6", "Valeur provisoire", "Rupture de série en 2022"):
            self.assertIn(expected_text.strip(), text)

    def test_change_never_crosses_a_break_or_a_gap(self):
        data = demo_data()
        for indicator_id, start in (("housing_cost_overburden_rate", 2022), ("tertiary_attainment_25_34", 2024),
                                    ("unemployment_rate", 2021), ("public_debt_gdp", 2015)):
            with self.subTest(indicator_id=indicator_id):
                self.assertEqual(latest_change(series_rows(data, indicator_id))[0], start)
        single = series_rows(data, "immigrant_population_share", dashboard.INDICATORS["immigrant_population_share"].get("max_gap_years", 1))
        self.assertIsNone(latest_change(single))

    def test_change_wording_is_neutral_and_exact(self):
        self.assertEqual(change_text(2021, -0.2, "% de la population active"), "−0,2 point depuis 2021")
        self.assertEqual(change_text(2021, 2.54, "% du PIB"), "+2,5 points depuis 2021")
        self.assertEqual(change_text(2020, 4130, "€ par habitant"), "+4 130 € depuis 2020")
        self.assertEqual(change_text(2020, 0.0, "années"), "0,0 an depuis 2020")


class SectionTests(unittest.TestCase):
    def setUp(self):
        patcher = patch.object(dashboard, "DATA", demo_data())
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_new_series_are_drawn_exported_and_sourced(self):
        for key, (_, _, _, names) in dashboard.SERIES_SECTIONS.items():
            with self.subTest(section=key):
                section = list(components(dashboard._series_section(key)))  # pylint: disable=protected-access
                figure = next(item.figure for item in section if getattr(item, "id", "") == f"{key}-chart")
                exported = pd.read_csv(StringIO(dashboard.download_series_section(key)["content"]))
                self.assertEqual(set(exported["indicator_id"]), set(names))
                self.assertEqual(sorted(value for trace in figure.data for value in trace.y), sorted(exported["value"]))
                self.assertGreater(len(figure.layout.shapes), 0)
                self.assertIn("Source : Eurostat", text_of(section[0]).replace(" ", " ").replace(" ", " "))
        for update, indicator_id in (
            (dashboard.update_economy_chart, "hicp_inflation_rate"),
            (dashboard.update_attainment_chart, "tertiary_attainment_25_34"),
            (dashboard.update_attainment_chart, "early_leavers_18_24"),
        ):
            figure, note = update(indicator_id)
            self.assertGreater(len(figure.data), 0)
            self.assertIn("Eurostat", text_of(note))

    def test_missing_years_and_breaks_interrupt_the_lines(self):
        figure = dashboard._series_figure("at_risk_of_poverty_rate")  # pylint: disable=protected-access
        self.assertEqual([int(trace.x[0]) for trace in figure.data], [2000, 2001, 2004, 2020, 2022])
        self.assertNotIn(2003, [int(year) for trace in figure.data for year in trace.x])
        subtitle = figure.layout.meta["subtitle"].replace(" ", " ")
        self.assertIn("Ruptures de série : 2001, 2004, 2020, 2022.", subtitle)
        self.assertIn("Sans valeur : 2003.", subtitle)

    def test_poverty_caveat_stays_visible(self):
        text = text_of(dashboard._series_section("poverty-trend"))  # pylint: disable=protected-access
        self.assertIn("pas interchangeable avec le taux de pauvreté Filosofi", text)

    def test_labour_definition_change_is_drawn_and_explained(self):
        figure, note = dashboard.update_economy_chart("unemployment_rate")
        self.assertEqual([int(trace.x[0]) for trace in figure.data], [2003, 2021])
        self.assertIn("changement de définition", figure.layout.annotations[0].text)
        self.assertIn("définition différente pour la France depuis 2021", text_of(note))

    def test_national_homicide_rate_uses_its_own_series_and_denominator(self):
        figure, note = dashboard.update_crime_chart("Homicides", "FR", "rate")
        self.assertEqual(figure.layout.yaxis.title.text, "Victimes pour 100 000 habitants")
        self.assertAlmostEqual(figure.data[0].y[-1], 975 / 68_851_996 * 100_000)
        self.assertIn("Population totale Insee", text_of(note))
        exported = pd.read_csv(StringIO(dashboard.download_crime(1, "Homicides", "FR", "rate")["content"]))
        self.assertEqual(exported["value"].round(9).tolist(), [round(value, 9) for value in figure.data[0].y])
        self.assertEqual(set(exported["unit"]), {"victimes pour 100 000 habitants"})

    def test_regional_homicide_rate_is_an_exact_conversion(self):
        source = dashboard.DATA
        source = source[source["indicator_id"].eq("recorded_safety") & source["category"].eq("Homicides") & source["geography_id"].eq("93")]
        rows = recorded_safety_rows(dashboard.DATA, "Homicides", "93", "rate")
        for converted, published in zip(rows["value"], source.sort_values("period")["value"]):
            self.assertAlmostEqual(converted, published * 100)
        self.assertEqual(rows["source_value"].tolist(), source.sort_values("period")["value"].tolist())
        self.assertEqual(set(rows["unit"]), {"pour 100 000 habitants"})
        figure, _ = dashboard.update_crime_chart("Homicides", "93", "rate")
        self.assertEqual(list(figure.data[0].y), rows["value"].tolist())
        self.assertIn("%{y:,.2f}", figure.data[0].hovertemplate)

    def test_other_categories_and_counts_keep_the_published_values(self):
        for category, measure, column in (("Tentatives d'homicide", "rate", "value"), ("Homicides", "count", "count")):
            rows = recorded_safety_rows(dashboard.DATA, category, "FR", measure)
            source = dashboard.DATA[
                dashboard.DATA["indicator_id"].eq("recorded_safety") & dashboard.DATA["category"].eq(category)
                & dashboard.DATA["geography_id"].eq("FR")
            ].sort_values("period")
            self.assertEqual(rows["value"].tolist(), source[column].tolist())
            self.assertNotIn("100 000", rows["unit"].iloc[0])

    def test_nationality_chart_starts_on_the_same_category(self):
        for section in (dashboard._crime_page(), dashboard._crime_nationality_page()):  # pylint: disable=protected-access
            values = [item.value for item in components(section) if str(getattr(item, "id", "")).endswith("-category")]
            self.assertEqual(values, ["Homicides"])

    def test_explicit_axis_ranges_contain_every_point(self):
        figures = {
            **{f"series {key}": dashboard._series_figure(key)  # pylint: disable=protected-access
               for key in (*dashboard.ECONOMY_INDICATORS, *dashboard.ATTAINMENT_INDICATORS, *dashboard.MIGRATION_INDICATORS)},
            **{key: next(item.figure for item in components(dashboard._series_section(key))  # pylint: disable=protected-access
                         if getattr(item, "id", "") == f"{key}-chart") for key in dashboard.SERIES_SECTIONS},
            **{f"rsa {key}": dashboard.update_social_assistance(key)[2] for key in dashboard.RSA_PROFILE_DIMENSIONS},
            **{f"opinion {key}": dashboard.update_survey_chart(key)[0] for key in dashboard.SURVEY_INDICATORS},
        }
        nationality = dashboard.DATA[dashboard.DATA["indicator_id"].eq("recorded_safety_nationality")]["category"].unique()
        for category in nationality:
            for view in ("share", "count"):
                figures[f"{category} {view}"] = dashboard.update_crime_nationality_chart(view, "all", category)[0]
        for section in routing.INTERNATIONAL_FAMILIES.values():
            for option in section_indicator_options(section, dashboard.DATA)[0]:
                figures[option["value"]] = dashboard.update_international_view(option["value"], None, None)[0]
        checked = 0
        for name, figure in figures.items():
            for trace in figure.data:
                for letter in ("x", "y"):
                    axis = figure.layout[f"{letter}axis{(getattr(trace, f'{letter}axis') or letter)[1:]}"]
                    if axis.range is None or axis.type == "category":
                        continue
                    low, high = sorted(float(bound) for bound in axis.range)
                    points = [float(point) for point in trace[letter] if pd.notna(point)]
                    checked += len(points)
                    with self.subTest(figure=name, trace=trace.name, axis=letter):
                        self.assertTrue(all(low <= point <= high for point in points), (low, high, points))
        self.assertGreater(checked, 500)

    def test_provenance_lists_every_loaded_source(self):
        rows = provenance_rows(dashboard.DATA, dashboard.INDICATORS)
        self.assertEqual(len(rows), dashboard.DATA["source_id"].nunique())
        self.assertFalse(rows["publisher"].isin(dashboard.DATA["source_id"]).any())


class DemoInternationalTests(unittest.TestCase):
    def test_each_family_opens_on_data_in_the_demo(self):
        data = demo_data()
        for family in ("existing", "demography", "addiction"):
            options, indicator_id = section_indicator_options(family, data)
            countries = country_selection_for_section(data, "all", family)[1]
            with self.subTest(family=family, indicator_id=indicator_id):
                self.assertGreater(len(build_international_figure(data, indicator_id, countries).data), 0)
                self.assertFalse(next(option for option in options if option["value"] == indicator_id).get("disabled"))
                if family != "addiction":
                    self.assertFalse(latest_comparison_rows(data, indicator_id, countries, None).empty)
        self.assertIn("FR", default_country_codes(data))

    def test_economy_default_is_gdp_per_capita_and_old_english_names_are_relabelled(self):
        data = demo_data()
        gdp = data[data["indicator_id"].eq("international_unemployment_rate") & data["geography_id"].isin(["FR", "DE"])]
        gdp = gdp.assign(indicator_id="international_gdp_per_capita_ppp")
        gdp.loc[gdp["geography_id"].eq("DE"), "geography_name"] = "Germany"
        data = pd.concat([data, gdp])
        self.assertEqual(section_indicator_options("existing", data)[1], "international_gdp_per_capita_ppp")
        names = set(international_rows(data, "international_gdp_per_capita_ppp")["geography_name"])
        self.assertEqual(names, {"France", "Allemagne"})

    def test_default_indicator_covers_france_when_possible(self):
        data = demo_data()
        # The demo has published rates; drop them to test the fallback to volumes.
        rates = ("international_birth_rate", "international_death_rate", "international_natural_change_rate")
        data = data[~data["indicator_id"].isin(rates)]
        births = data[data["indicator_id"].eq("international_births")]
        rate = births.assign(indicator_id="international_birth_rate")
        self.assertEqual(
            section_indicator_options("demography", pd.concat([data, rate]))[1], "international_birth_rate")
        self.assertEqual(
            section_indicator_options("demography", pd.concat([data, rate[rate["geography_id"].eq("DE")]]))[1], "international_births")

    def test_full_data_keeps_the_gdp_based_country_default(self):
        data = demo_data()
        gdp = data[data["indicator_id"].eq("international_unemployment_rate") & data["geography_id"].isin(["FR", "JP"])]
        data = pd.concat([data, gdp.assign(indicator_id="international_gdp_per_capita_ppp")])
        self.assertEqual(default_country_codes(data), ["FR", "JP"])


class AccessibilityTests(unittest.TestCase):
    def test_controls_have_a_label_and_charts_a_summary(self):
        layout = list(components(dashboard.app.layout))
        identifiers = {item.id: item for item in layout if hasattr(item, "id")}
        controls = [item for item in layout if type(item).__name__ in {"Dropdown", "RadioItems", "RangeSlider", "Checklist"}]
        groups = [item for item in layout if getattr(item, "className", "") == "fdv-control"]
        grouped = {child.id for group in groups for child in group.children if child in controls}
        self.assertEqual({item.id for item in controls}, grouped)
        for group in groups:
            self.assertIn(group.role, {"group", "radiogroup"})
            self.assertTrue(text_of(identifiers[getattr(group, "aria-labelledby")]).strip())
        outputs = str(dashboard.app.callback_map.keys())
        for item in layout:
            if type(item).__name__ == "Graph":
                summary = identifiers[f"{item.id}-summary"]
                self.assertTrue(text_of(summary) or f"{item.id}-summary.children" in outputs, item.id)

    def test_skip_link_reaches_the_main_content(self):
        layout = list(components(dashboard.app.layout))
        skip = next(item for item in layout if getattr(item, "className", "") == "fdv-skip")
        target = next(item for item in layout if getattr(item, "id", "") == skip.href.lstrip("#"))
        self.assertEqual((type(target).__name__, target.tabIndex), ("Main", -1))

    def test_summary_gives_first_last_and_extreme_values(self):
        with patch.object(dashboard, "DATA", demo_data()):
            figure, _ = dashboard.update_economy_chart("public_debt_gdp")
        summary = figure.layout.meta["summary"].replace(" ", " ")
        self.assertIn("Dette publique / PIB", summary)
        self.assertIn("115,6 (2025)", summary)
        self.assertRegex(summary, r"minimum [\d,]+ \(\d{4}\), maximum [\d,]+ \(\d{4}\)")


if __name__ == "__main__":
    unittest.main()
