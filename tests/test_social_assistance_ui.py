"""UI coverage for France-only RSA counts and beneficiary profiles."""

import io
import unittest
from unittest.mock import patch

import pandas as pd

import app as dashboard
from france_dashboard.social_assistance_page import (
    build_rsa_covered_figure,
    build_rsa_profile_figure,
    rsa_covered_summary,
    rsa_source_note,
    social_assistance_rows,
)


def component_text(component) -> str:
    """Collect rendered text from a Dash component tree."""
    if isinstance(component, str):
        return component
    if isinstance(component, (list, tuple)):
        return " ".join(component_text(child) for child in component)
    return component_text(getattr(component, "children", []))


def rsa_frame() -> pd.DataFrame:
    """Return a compact UI fixture preserving distinct RSA population concepts."""
    common = {
        "geography_id": "FR",
        "geography_name": "France",
        "comparison_group": "france",
        "source_entity": "France",
        "comparability": "national",
        "reference_type": "stock_31_december",
        "measure_type": "count",
        "value_lower": None,
        "value_upper": None,
        "denominator_year": "",
        "nationality": "all",
        "retrieved_at": "2026-10-20T00:00:00+00:00",
        "status": "published",
        "break_id": "",
        "license": "Licence Ouverte v2.0 (Etalab)",
        "count_unit": "personnes",
    }
    rows = []
    for year, value in (("2017", 3_800_000), ("2024", 3_658_700)):
        rows.append({
            **common,
            "indicator_id": "rsa_covered_population_count",
            "period": year,
            "reference_date": f"{year}-12-31",
            "value": value,
            "unit": "personnes couvertes",
            "denominator": "Aucun; dénombrement de personnes couvertes",
            "denominator_value": None,
            "population_group": "Allocataire, conjoint et personnes à charge couverts par le RSA",
            "profile_dimension": "",
            "category": "",
            "count": value,
            "source_id": "drees_rsa_national",
            "source_release": "2024",
            "notes": "Population couverte au 31 décembre.",
            "break_id": "rsa_cnaf_2016_production_change" if year == "2017" else "",
        })
    for year, count, population in (
        ("2017", 3_800_000, 66_992_000),
        ("2024", 3_658_700, 68_606_000),
    ):
        rows.append({
            **common,
            "indicator_id": "rsa_covered_population_share",
            "period": year,
            "reference_date": f"{year}-12-31",
            "value": count / population * 100,
            "unit": "% de la population résidente",
            "measure_type": "percentage",
            "denominator": "Population résidente Insee au 1er janvier suivant",
            "denominator_year": str(int(year) + 1),
            "denominator_value": population,
            "denominator_source_id": "insee_population_monthly_rsa",
            "denominator_source_release": "2025-11-28",
            "denominator_retrieved_at": "2026-10-20T00:00:00+00:00",
            "denominator_reference_date": f"{int(year) + 1}-01-01",
            "denominator_status": "P" if year == "2024" else "A",
            "population_group": "Allocataire, conjoint et personnes à charge couverts par le RSA",
            "profile_dimension": "",
            "category": "",
            "count": count,
            "source_id": "drees_rsa_national",
            "source_release": "2024",
            "notes": "Taux de couverture calculé.",
            "break_id": "rsa_cnaf_2016_production_change" if year == "2017" else "",
        })
    profile_common = {
        **common,
        "indicator_id": "rsa_recipient_profile_share",
        "period": "2024",
        "reference_date": "2024-12-31",
        "unit": "% des adultes bénéficiaires du RSA",
        "measure_type": "percentage",
        "denominator": "Adultes bénéficiaires du RSA (allocataires et conjoints)",
        "denominator_year": "2024",
        "denominator_value": 2_048_400,
        "population_group": "Adultes bénéficiaires du RSA (allocataires et conjoints)",
        "source_id": "drees_rsa_profiles",
        "source_release": "2024",
        "notes": "Profil des adultes bénéficiaires au 31 décembre.",
    }
    rows.extend([
        {**profile_common, "profile_dimension": "sex", "category": "Femmes",
         "value": 54.0369, "count": 1_106_900},
        {**profile_common, "profile_dimension": "sex", "category": "Hommes",
         "value": 45.9631, "count": 941_500},
        {**profile_common, "profile_dimension": "sex_and_family_configuration",
         "category": "femmes seules sans personne à charge", "value": 30.0, "count": 614_520},
        {**profile_common, "profile_dimension": "sex_and_family_configuration",
         "category": "autres adultes bénéficiaires", "value": 70.0, "count": 1_433_880},
    ])
    return pd.DataFrame(rows)


class SocialAssistanceUITests(unittest.TestCase):
    def setUp(self):
        self.frame = rsa_frame()

    def test_covered_chart_and_summary_show_count_and_population_share(self):
        figure = build_rsa_covered_figure(
            self.frame, dashboard.INDICATORS, dashboard.COLORS
        )
        summary = component_text(rsa_covered_summary(self.frame, dashboard.COLORS))

        self.assertEqual(list(figure.data[0].x), [2017, 2024])
        self.assertEqual(list(figure.data[0].y), [3_800_000, 3_658_700])
        self.assertEqual(figure.layout.yaxis.title.text, "Personnes couvertes")
        self.assertIn("5,33 %", summary)
        self.assertIn("3 658 700", summary)
        self.assertIn("68 606 000", summary)
        self.assertIn("2025-01-01", summary)
        self.assertIn("31 décembre 2024", summary)
        self.assertIn("personnes à charge", summary)

    def test_profile_selector_keeps_dimensions_and_denominator_separate(self):
        sex = build_rsa_profile_figure(
            self.frame, "sex", dashboard.INDICATORS, dashboard.COLORS
        )
        family = build_rsa_profile_figure(
            self.frame,
            "sex_and_family_configuration",
            dashboard.INDICATORS,
            dashboard.COLORS,
        )

        self.assertEqual({trace.name for trace in sex.data}, {"Femmes", "Hommes"})
        self.assertEqual(
            {trace.name for trace in family.data},
            {"femmes seules sans personne à charge", "autres adultes bénéficiaires"},
        )
        self.assertEqual(sex.layout.yaxis.title.text, "% des adultes bénéficiaires du RSA")
        self.assertNotIn("raison", str(family).lower())

    def test_method_note_states_unavailable_kpis_and_population_concepts(self):
        note = component_text(rsa_source_note(
            self.frame, "sex", dashboard.INDICATORS, dashboard.COLORS
        ))

        for text in (
            "2024-12-31",
            "2 048 400",
            "Licence Ouverte v2.0",
            "31 décembre N",
            "1er janvier N+1",
            "provisoires",
            "durée moyenne au RSA",
            "raisons d’entrée",
            "ne constitue pas une cause",
            "2017–2024",
        ):
            self.assertIn(text, note)

    def test_layout_exposes_france_rsa_controls_and_download(self):
        client = dashboard.app.server.test_client()
        layout_text = str(client.get("/_dash-layout").get_json())

        self.assertIn("Aides sociales", layout_text)
        for component_id in (
            "rsa-profile-dimension",
            "rsa-covered-summary",
            "rsa-covered-chart",
            "rsa-profile-chart",
            "rsa-source-note",
            "rsa-download-button",
            "rsa-download",
        ):
            self.assertIn(component_id, layout_text)

    def test_csv_keeps_audited_fields_and_selected_profile_dimension(self):
        with patch.object(dashboard, "DATA", self.frame):
            result = dashboard.download_social_assistance(1, "sex")
        exported = pd.read_csv(io.StringIO(result["content"]))

        self.assertEqual(result["filename"], "rsa_france.csv")
        for column in (
            "profile_dimension",
            "reference_date",
            "license",
            "count",
            "denominator_value",
            "denominator_source_id",
            "denominator_reference_date",
        ):
            self.assertIn(column, exported)
        self.assertEqual(
            set(exported.loc[
                exported["indicator_id"].eq("rsa_recipient_profile_share"),
                "profile_dimension",
            ]),
            {"sex"},
        )
        self.assertNotIn("sex_and_family_configuration", set(exported["profile_dimension"].dropna()))

    def test_unknown_profile_dimension_is_rejected(self):
        with self.assertRaises(ValueError):
            social_assistance_rows(self.frame, "reason")


if __name__ == "__main__":
    unittest.main()
