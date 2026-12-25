"""Shared style, hover and number-format contracts checked on every figure."""

import math
import re
import unittest
from unittest.mock import patch

import pandas as pd

import app as dashboard
from app import _latest_card
from france_dashboard import figures
from france_dashboard.availability import AVAILABILITY_AREAS, default_availability_country_codes
from france_dashboard.components import EMPTY_MESSAGE, empty_state
from france_dashboard.countries import COUNTRIES
from france_dashboard.international import INTERNATIONAL_INDICATORS
from france_dashboard.religion_page import build_religion_figure, ons_figure, pew_figure, teo2_figure
from france_dashboard.social_assistance_page import RSA_PROFILE_DIMENSIONS
from france_dashboard.survey_page import SURVEY_INDICATORS

INTERNAL_NAME = re.compile(r"_[a-z]+|[a-z]+_[a-z]+")
TOKEN = re.compile(r"%\{([^}:]+)(?::([^}]+))?\}")
SHELL = re.compile(r"\bmake |uv run|scripts/|docs/|\bREG\b|\bDEP\b|gold courant")


def demo_data() -> pd.DataFrame:
    """Load the committed sample exactly as the application does."""
    with patch.object(dashboard, "GOLD_DATA_PATH", dashboard.Path("demo/gold/indicators.csv")):
        return dashboard.load_indicators()


def every_figure():
    """Yield every figure the interface can draw from its selectors."""
    data = dashboard.DATA
    for indicator in ("real_gdp_per_capita", "employment_rate", "unemployment_rate", "public_debt_gdp"):
        yield indicator, dashboard.update_economy_chart(indicator)[0]
    for indicator in ("immigrant_population_share", "foreign_population_share", "immigrant_population_count",
                      "foreign_population_count", "first_residence_titles", "valid_residence_titles"):
        yield indicator, dashboard.update_migration_chart(indicator)[0]
    for category in data.loc[data["indicator_id"].eq("recorded_safety"), "category"].unique():
        for metric in ("rate", "count"):
            yield f"{category}/{metric}", dashboard.update_crime_chart(category, "FR", metric)[0]
    for category in data.loc[data["indicator_id"].eq("recorded_safety_nationality"), "category"].unique():
        for view in ("share", "count"):
            yield f"{category}/{view}", dashboard.update_crime_nationality_chart(view, "all", category)[0]
    for indicator in ("education_primary_age_foreign_share", "education_lower_secondary_age_foreign_share"):
        yield indicator, dashboard.update_education_nationality(indicator)[0]
    for indicator in dashboard.FILOSOFI_INDICATORS:
        for level in ("REG", "DEP"):
            yield f"{indicator}/{level}", dashboard.update_filosofi_view(indicator, level)[0]
    for indicator in SURVEY_INDICATORS:
        yield indicator, dashboard.update_survey_chart(indicator)[0]
    for dimension in RSA_PROFILE_DIMENSIONS:
        covered, _, profile, _ = dashboard.update_social_assistance(dimension)
        yield "rsa", covered
        yield f"rsa/{dimension}", profile
    for pair in (("real_gdp_per_capita", "employment_rate"), ("recorded_safety", "public_debt_gdp"),
                 ("real_gdp_per_capita", "real_gdp_per_capita")):
        yield "/".join(pair), dashboard.update_comparison_chart(*pair, "Homicides", "FR", "rate")[0]
    for indicator in INTERNATIONAL_INDICATORS:
        yield indicator, dashboard.update_international_view(indicator, list(COUNTRIES), None)[0]
    for area in AVAILABILITY_AREAS:
        yield f"availability/{area}", dashboard.update_availability_view(default_availability_country_codes(), None, area)[1]
    yield "religion", build_religion_figure("all", "all", figures.COLORS)
    for build in (teo2_figure, ons_figure, pew_figure):
        yield build.__name__, build(figures.COLORS)


def _linear(color: str) -> list[float]:
    channels = [int(color[index:index + 2], 16) / 255 for index in (1, 3, 5)]
    return [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4 for value in channels]


def _apply(matrix, vector) -> list[float]:
    return [sum(weight * value for weight, value in zip(row, vector)) for row in matrix]


def _oklab(linear) -> list[float]:
    cones = _apply(((0.4122215, 0.5363325, 0.0514460), (0.2119035, 0.6806995, 0.1073970),
                    (0.0883025, 0.2817188, 0.6299787)), linear)
    return _apply(((0.2104543, 0.7936178, -0.0040720), (1.9779985, -2.4285922, 0.4505937),
                   (0.0259040, 0.7827718, -0.8086758)), [math.cbrt(value) for value in cones])


# Machado, Oliveira and Fernandes (2009), severity 1.
SIMULATIONS = {
    "normal": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "protanopia": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
    "deuteranopia": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
}


class PaletteTests(unittest.TestCase):
    def test_every_pair_is_distinct_including_simulated_colour_blindness(self):
        for vision, matrix in SIMULATIONS.items():
            colors = {color: _oklab([min(1, max(0, value)) for value in _apply(matrix, _linear(color))])
                      for color in figures.COLORWAY}
            for index, first in enumerate(figures.COLORWAY):
                for second in figures.COLORWAY[:index]:
                    with self.subTest(vision=vision, pair=(first, second)):
                        self.assertGreaterEqual(100 * math.dist(colors[first], colors[second]), 8)

    def test_blue_and_teal_differ_in_lightness_and_every_colour_contrasts_with_white(self):
        blue, teal = (_oklab(_linear(figures.COLORS[name]))[0] for name in ("blue", "teal"))
        self.assertGreater(abs(blue - teal), 0.1)
        for color in figures.COLORWAY:
            luminance = sum(weight * value for weight, value in zip((0.2126, 0.7152, 0.0722), _linear(color)))
            self.assertGreaterEqual(1.05 / (luminance + 0.05), 3)


class FigureContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = demo_data()

    def setUp(self):
        patcher = patch.object(dashboard, "DATA", self.data)
        patcher.start()
        self.addCleanup(patcher.stop)

    def assert_style(self, figure):
        """Check the layout rules shared by every figure, including empty ones."""
        layout = figure.layout
        self.assertEqual(layout.separators, ", ")
        self.assertEqual(layout.template.layout.font.family, "Arial, sans-serif")
        self.assertEqual(layout.template.layout.paper_bgcolor, "#ffffff")
        self.assertGreater(len(layout.title.text), 4)
        self.assertFalse(layout.legend.title.text)
        texts = [layout.title.text, layout.xaxis.title.text, layout.yaxis.title.text,
                 *(annotation.text for annotation in layout.annotations)]
        for text in filter(None, texts):
            self.assertNotRegex(text, INTERNAL_NAME)
            self.assertNotRegex(text, SHELL)

    def assert_hover(self, trace):
        """Check the French label, period, value and separators of one trace."""
        template = trace.hovertemplate
        self.assertTrue(template and template.endswith("<extra></extra>"))
        self.assertTrue(template.startswith("<b>"))
        self.assertNotRegex(f"{template} {trace.name}", INTERNAL_NAME)
        for field, number_format in TOKEN.findall(template):
            if number_format:
                self.assertRegex(number_format, r"^,\.\df$")
            else:
                # An unformatted numeric coordinate would bypass the French separators.
                self.assertTrue(field.startswith("customdata") or field in {"x", "y"})
                if field in {"x", "y"}:
                    self.assertIsInstance(trace[field][0], str)
        for value in () if trace.customdata is None else trace.customdata:
            for text in (item for item in value if isinstance(item, str)):
                self.assertNotRegex(text, INTERNAL_NAME)
                self.assertNotRegex(text, r"published|estimate|projection or|\d\.\d")

    def test_every_figure_follows_the_shared_style_and_leaks_no_internal_name(self):
        drawn = 0
        for name, figure in every_figure():
            with self.subTest(figure=name):
                self.assert_style(figure)
                for trace in figure.data:
                    drawn += 1
                    self.assert_hover(trace)
                    if not name.startswith(("availability", "religion")):
                        self.assertRegex(trace.hovertemplate, "Année|Mois|Vague|Période|Cycle|Au 31 décembre")
        self.assertGreater(drawn, 100)

    def test_series_sharing_a_chart_never_differ_by_colour_alone(self):
        for name, figure in every_figure():
            styles = {}
            for trace in figure.data:
                if trace.type == "scatter":
                    style = (trace.marker.symbol, trace.line.dash)
                else:
                    # Adjacent horizontal bars and stacked segments are separated by position or pattern.
                    style = (trace.type, str(trace.marker.pattern.shape), trace.name if name.startswith("availability") else "")
                styles.setdefault(trace.name, style)
            with self.subTest(figure=name):
                self.assertEqual(len(set(styles.values())), len(styles))

    def test_graphs_share_one_modebar_configuration(self):
        layout = dashboard.app.server.test_client().get("/_dash-layout").get_json()
        configurations = []

        def visit(node):
            if isinstance(node, dict):
                if node.get("type") == "Graph":
                    configurations.append(node["props"]["config"])
                node = list(node.values())
            for child in node if isinstance(node, list) else ():
                visit(child)

        visit(layout)
        self.assertEqual(len(configurations), 25)
        for configuration in configurations:
            self.assertEqual(configuration, configurations[0])

    def test_empty_states_are_written_for_visitors(self):
        with patch.object(dashboard, "DATA", pd.DataFrame()):
            shown = [
                empty_state("de sécurité"), dashboard.update_crime_chart("Homicides", "FR", "rate"),
                dashboard.update_education_nationality("education_primary_age_foreign_share"),
                dashboard.update_filosofi_view("filosofi_poverty_rate", "REG"),
                dashboard.update_survey_chart(SURVEY_INDICATORS[0]), dashboard.update_survey_chart(SURVEY_INDICATORS[-1]),
                dashboard.update_social_assistance("sex"),
            ]
        text = str(shown)
        self.assertIn(EMPTY_MESSAGE, text)
        self.assertNotRegex(text, SHELL)


class FormatTests(unittest.TestCase):
    def test_decimals_follow_the_unit(self):
        for unit, digits in (("années", 1), ("victimes pour 100 000 habitants", 2), ("% du PIB", 1),
                             ("millions de personnes", 1), ("titres délivrés dans l’année", 0),
                             ("€ par habitant (volumes chaînés 2020)", 0), ("modelled deaths per 100,000 population", 2),
                             ("fins d’année observées sur 10", 2)):
            with self.subTest(unit=unit):
                self.assertEqual(figures.unit_digits(unit), digits)
        # Homicide rates per 1,000 inhabitants would otherwise all read 0,01.
        self.assertEqual(figures.unit_digits("pour 1 000 habitants", [0.013, 0.014]), 4)
        self.assertEqual(figures.unit_digits("pour 1 000 habitants", [4.2]), 2)

    def test_latest_card_uses_unit_decimals(self):
        data = demo_data()
        for indicator, pattern in (("life_expectancy_birth_total", r"'83,0'"), ("homicide_victims_rate", r"'1,42'"),
                                   ("real_gdp_per_capita", r"38\\u202f360")):
            with self.subTest(indicator=indicator):
                self.assertRegex(str(_latest_card(indicator, data)).replace(" ", "\\u202f"), pattern)

    def test_french_dates_periods_and_spacing(self):
        self.assertEqual(figures.french_date("2026-10-31T21:32:51+00:00"), "31 octobre 2026")
        self.assertEqual(figures.french_date("2026-01-01"), "1er janvier 2026")
        self.assertEqual(figures.french_date("inconnue"), "inconnue")
        self.assertEqual(figures.french_period("2026-09"), "septembre 2026")
        self.assertEqual(figures.french_text("Stock; pas un flux (15-74 ans) : oui"),
                         "Stock ; pas un flux (15–74 ans) : oui")

    def test_status_appears_only_when_it_qualifies_the_value(self):
        for status in ("published", "A", "final or not marked provisional", "", float("nan"),
                       "published WDI; observation/estimate origin unspecified"):
            self.assertEqual(figures.flagged_status(status), "")
        self.assertIn("provisoire", figures.flagged_status("published; flags=p"))
        self.assertIn("estimation", figures.flagged_status("projection or estimate"))
        self.assertIn("rupture de série", figures.flagged_status("published", "insee_population_census_2024"))


if __name__ == "__main__":
    unittest.main()
