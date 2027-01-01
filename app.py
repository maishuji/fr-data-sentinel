"""French-language Dash app for exploring documented indicators on France."""

# pylint: disable=too-many-lines

from pathlib import Path
import json
import os
from time import perf_counter
import sys

import pandas as pd
from flask import Response, g, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from dash import ClientsideFunction, Dash, Input, Output, State, ctx, dcc, html, no_update
from dash.exceptions import UnsupportedRelativePath

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from france_dashboard import routing  # noqa: E402
from france_dashboard.catalog import INDICATORS, REGIONS  # noqa: E402
from france_dashboard.international import INTERNATIONAL_INDICATORS  # noqa: E402
from france_dashboard.international_page import international_layout, international_source_note, international_table, section_indicator_options  # noqa: E402
from france_dashboard.international_view import build_international_figure, default_country_codes, international_rows, latest_period, country_selection_for_section, country_selection_with_state, period_options  # noqa: E402
from france_dashboard.analysis import DIFFERENT_DEFINITION, HOMICIDE_CATEGORY, HOMICIDE_RATE_INDICATOR, RESIDENT_POPULATION_LABEL, SAFETY_INDICATOR, build_comparison_frame, foreign_share_rows, recorded_safety_rows, safety_nationality_rows  # noqa: E402
from france_dashboard.availability import availability_area_options, availability_country_options, availability_dimension_options, availability_rows, default_availability_country_codes  # noqa: E402
from france_dashboard.availability_page import availability_layout, build_availability_figure, render_availability_details, render_availability_matrix, render_availability_summary  # noqa: E402
from france_dashboard.components import EMPTY_MESSAGE, control, control_grid, empty_state, graph, panel, source_panel  # noqa: E402
from france_dashboard.figures import COLORS, add_line, base_figure, described, empty_figure, describe_status, format_number, french_date, french_dates, french_period, french_text, unit_digits, year_axis  # noqa: E402
from france_dashboard.methods_page import methods_layout  # noqa: E402
from france_dashboard.series_page import add_discontinuity_markers, build_series_figure, change_text, latest_change, series_rows  # noqa: E402
from france_dashboard.survey_page import SURVEY_INDICATORS, build_survey_figure, survey_layout, survey_source_note  # noqa: E402
from france_dashboard.social_assistance_page import RSA_PROFILE_DIMENSIONS, build_rsa_covered_figure, build_rsa_profile_figure, rsa_covered_summary, rsa_source_note, social_assistance_layout, social_assistance_rows  # noqa: E402
from france_dashboard.education_page import build_education_figure, education_layout, education_national_summary, education_source_note  # noqa: E402
from france_dashboard import economy_sectors_page as sectors_page  # noqa: E402
from france_dashboard import housing_page  # noqa: E402
from france_dashboard.filosofi_page import INDICATORS as FILOSOFI_INDICATORS, build_filosofi_figure, filosofi_layout, filosofi_national_summary, filosofi_rows, filosofi_source_note  # noqa: E402
from france_dashboard.religion_page import build_religion_figure, religion_export_rows, religion_layout, religion_source_note, religion_summary, religion_table  # noqa: E402
from france_dashboard.religion_snapshot import ons_religion_rows, pew_no_religion_rows, teo2_affiliation_rows  # noqa: E402

DATA_DIR_OVERRIDE = os.environ.get("FRANCE_DASHBOARD_DATA_DIR", "")
GOLD_DATA_PATH = Path(DATA_DIR_OVERRIDE or "data/gold") / "indicators.csv"
LEGACY_DATA_PATH = Path("data/processed/indicators.csv")
COMMON_DOWNLOAD_COLUMNS = [
    "indicator_id", "period", "geography_id", "geography_name", "comparison_group", "source_entity", "comparability", "reference_type", "reference_date", "window_start", "window_end", "age_group", "source_series_id", "source_maturity", "measure_type", "value", "value_lower", "value_upper", "unit",
    "denominator", "denominator_year", "denominator_value", "denominator_source_id",
    "denominator_source_release", "denominator_retrieved_at", "denominator_reference_date",
    "denominator_status", "population_group",
    "profile_dimension", "category", "count_unit", "count", "source_id", "source_release",
    "retrieved_at", "status", "break_id", "notes", "license", "survey_id", "question_id",
    "question_wording", "fieldwork_start", "fieldwork_end", "sample_size",
    "collection_mode", "survey_institute", "commissioner", "response_basis",
]
COUNT_UNIT_PLURALS = {
    "Victime": "victimes",
    "Victime entendue": "victimes entendues",
    "Infraction": "infractions",
    "Véhicule": "véhicules",
    "Mis en cause": "mis en cause",
}
# The same annual national series are offered on both sides of the comparison.
COMPARISON_INDICATORS = (
    "real_gdp_per_capita", "employment_rate", "unemployment_rate", "public_debt_gdp",
    "immigrant_population_share", "foreign_population_share",
    "immigrant_population_count", "foreign_population_count",
    "first_residence_titles", "valid_residence_titles",
    SAFETY_INDICATOR,
)
ECONOMY_INDICATORS = {
    "real_gdp_per_capita": "PIB réel par habitant",
    "hicp_inflation_rate": "Inflation (IPCH)",
    "unemployment_rate": "Taux de chômage",
    "employment_rate": "Taux d’emploi",
    "public_debt_gdp": "Dette publique",
}
MIGRATION_INDICATORS = {
    "first_residence_titles": "Premiers titres de séjour",
    "valid_residence_titles": "Titres de séjour valides",
    "immigrant_population_share": "Part des immigrés",
    "foreign_population_share": "Part des étrangers",
    "immigrant_population_count": "Nombre d’immigrés",
    "foreign_population_count": "Nombre d’étrangers",
}
ATTAINMENT_INDICATORS = {
    "tertiary_attainment_25_34": "Diplômés du supérieur (25–34 ans)",
    "early_leavers_18_24": "Sortants précoces (18–24 ans)",
}
LIFE_EXPECTANCY_INDICATORS = {
    "life_expectancy_birth_total": "Ensemble",
    "life_expectancy_birth_women": "Femmes",
    "life_expectancy_birth_men": "Hommes",
}
# Sections showing fixed series: heading, introduction, chart title and series.
SERIES_SECTIONS = {
    "life-expectancy": (
        "Espérance de vie à la naissance",
        "L’indicateur résume les conditions de mortalité d’une année. Il ne prédit pas la durée de vie des enfants qui naissent cette année-là.",
        "Espérance de vie à la naissance", LIFE_EXPECTANCY_INDICATORS,
    ),
    "poverty-trend": (
        "Évolution du taux de risque de pauvreté",
        "Cette enquête européenne donne une tendance depuis 2000. Elle n’est pas interchangeable avec le taux de pauvreté Filosofi "
        "de la rubrique « Revenus et pauvreté par territoire » : sources, populations, seuils et années de revenu diffèrent. "
        "Ne pas soustraire, moyenner ni enchaîner les deux taux.",
        "", {"at_risk_of_poverty_rate": "Taux de risque de pauvreté"},
    ),
    "housing-cost": (
        "Surcharge des coûts du logement",
        "Part des personnes dont le ménage consacre plus de 40 % de son revenu disponible au logement, allocations logement déduites.",
        "", {"housing_cost_overburden_rate": "Taux de surcharge"},
    ),
}
SECTOR_SEE_ALSO_INDICATORS = {
    "international_agriculture_value_added_gdp", "international_industry_value_added_gdp",
    "international_services_value_added_gdp",
}
SERIES_SEE_ALSO = {"housing-cost": ("prix de vente et taxe foncière (page Logement)", ("logement", "prix"))}
HOUSING_CARD_INDICATORS = {"housing_house_median_price", "housing_apartment_median_price"}
# Overview cards by theme: indicator, short label, page, section.
OVERVIEW_THEMES = (
    ("Économie", (
        ("real_gdp_per_capita", "PIB réel par habitant", "economie", None),
        ("unemployment_rate", "Taux de chômage des 15–74 ans", "economie", None),
        ("hicp_inflation_rate", "Inflation annuelle (IPCH)", "economie", None),
        ("public_debt_gdp", "Dette publique", "economie", None),
    )),
    ("Niveau de vie", (
        ("at_risk_of_poverty_rate", "Risque de pauvreté (enquête)", "niveau-de-vie", "pauvrete"),
        ("housing_cost_overburden_rate", "Surcharge des coûts du logement", "niveau-de-vie", "logement"),
    )),
    ("Logement", (
        ("housing_house_median_price", "Prix médian des maisons vendues", "logement", "prix"),
        ("housing_apartment_median_price", "Prix médian des appartements vendus", "logement", "prix"),
    )),
    ("Société", (
        ("life_expectancy_birth_total", "Espérance de vie à la naissance", "societe", "esperance-de-vie"),
        ("tertiary_attainment_25_34", "Diplômés du supérieur, 25–34 ans", "societe", "education"),
    )),
    ("Population", (("immigrant_population_share", "Part de la population immigrée", "population", "immigration"),)),
    ("Sécurité", (("homicide_victims_rate", "Victimes d’homicide enregistrées", "securite", "faits-enregistres"),)),
)
OVERVIEW_LINKS = (
    ("international", None, "International et comparaisons", "La France et d’autres pays, la religion, et deux séries françaises côte à côte."),
    ("sources", None, "Sources et méthodes", "D’où viennent les chiffres, comment les lire et ce qui n’est pas publié."),
)
UNFLAGGED_STATUSES = {"published", "final or not marked provisional", ""}
NATIONALITY_ALL_GROUPS = "all"
NATIONALITY_STYLES = {"Mis en cause": 0, "Victimes enregistrées": 1, RESIDENT_POPULATION_LABEL: 2}
REQUEST_COUNT = Counter(
    "france_dashboard_http_requests_total",
    "HTTP requests handled by the dashboard service.",
    ["method", "route", "status"],
)
REQUEST_LATENCY = Histogram(
    "france_dashboard_http_request_duration_seconds",
    "HTTP request duration for the dashboard service.",
    ["method", "route"],
)


def load_indicators() -> pd.DataFrame:
    # An explicit directory must never silently fall back to the user's own data.
    data_path = GOLD_DATA_PATH if DATA_DIR_OVERRIDE or GOLD_DATA_PATH.exists() else LEGACY_DATA_PATH
    if not data_path.exists():
        return pd.DataFrame()
    frame = pd.read_csv(data_path, dtype={"period": str, "geography_id": str}, keep_default_na=False)
    for column in ("value", "value_lower", "value_upper", "count", "denominator_value"):
        if column in frame:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame


DATA = load_indicators()


def load_dataset_metadata() -> dict[str, str]:
    """Load the published gold manifest without making it a runtime dependency."""
    manifest_path = GOLD_DATA_PATH.parent / "manifest.json"
    if not manifest_path.exists():
        return {"dataset_version": "indisponible", "built_at": "indisponible"}
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"dataset_version": "indisponible", "built_at": "indisponible"}
    metadata = {
        "dataset_version": str(manifest.get("dataset_version", "indisponible")),
        "built_at": str(manifest.get("built_at", "indisponible")),
    }
    if manifest.get("demo"):
        metadata["demo_parent_version"] = str(manifest.get("parent_dataset_version", "indisponible"))
    return metadata


DATASET_METADATA = load_dataset_metadata()

app = Dash(__name__, title=routing.SITE_TITLE, update_title=None, meta_tags=[
    {"name": "description", "content": "Statistiques publiques françaises avec leurs sources, définitions, ruptures de série et limites."},
])
app.index_string = app.index_string.replace("<html>", '<html lang="fr">')
# WSGI entry point for production: gunicorn --config gunicorn.conf.py app:server
server = app.server


def _dataset_version_text() -> str:
    """Describe the exact dataset version, kept out of the headline."""
    text = f"Version des données : {DATASET_METADATA['dataset_version']}"
    parent = DATASET_METADATA.get("demo_parent_version")
    return f"{text} (extrait de {parent})" if parent else text


def _demo_banner():
    """Keep the partial sample unmistakable on every tab."""
    if "demo_parent_version" not in DATASET_METADATA:
        return None
    return html.Div(
        [html.Strong("ÉCHANTILLON DE DÉMONSTRATION"), " — données partielles : certains pays, territoires, années et indicateurs sont absents."],
        className="fdv-demo-banner",
        role="note",
        title=_dataset_version_text(),
    )


def _source_note(indicator_id: str):
    indicator = INDICATORS[indicator_id]
    rows = DATA[DATA["indicator_id"].eq(indicator_id)] if not DATA.empty else DATA
    provenance = []
    if not rows.empty:
        france_rows = rows[rows["geography_id"].eq("FR")].sort_values("period")
        latest = france_rows.iloc[-1] if not france_rows.empty else rows.iloc[-1]
        provenance.append(f"Dernière période disponible : {french_period(latest['period'])}.")
        if latest.get("source_release"):
            release = french_text(french_dates(latest["source_release"])).replace("estimations to", "estimations jusqu’à")
            provenance.append(f"Publication source : {release}.")
        if latest.get("retrieved_at") and latest["retrieved_at"] != "not recorded":
            provenance.append(f"Téléchargement : {french_date(latest['retrieved_at'])}.")
        if latest.get("status") and latest["status"] not in UNFLAGGED_STATUSES:
            provenance.append(f"Statut source : {describe_status(latest['status'])}.")
    return html.Div(
        [
            html.P(french_text(indicator["description"]), style={"margin": "0 0 6px"}),
            html.P(french_text(indicator["note"]), style={"margin": "0 0 8px", "color": COLORS["muted"]}),
            html.P(" ".join(provenance), style={"margin": "0 0 8px", "color": COLORS["muted"], "fontSize": "12px"}) if provenance else html.Div(),
            html.A(
                "Ouvrir la source officielle ↗",
                href=indicator["source_url"],
                target="_blank",
                rel="noreferrer",
                style={"color": COLORS["blue"], "fontWeight": 600},
            ),
        ],
        className="fdv-note",
    )


def _page_href(page: str, section: str | None = None, value: str | None = None) -> str:
    """Return the address of a section, including any deployment prefix."""
    path = routing.page_path(page, section)
    route = routing.resolve(path, "", ROUTE_CHOICES)
    return app.get_relative_path(path + routing.query_string(route, value, ROUTE_CHOICES))


def _card_notes(rows: pd.DataFrame, unit: str) -> list[str]:
    """Return the change within the latest unbroken segment, then the status of the value."""
    latest = rows.iloc[-1]
    change = latest_change(rows)
    notes = [change_text(*change, unit)] if change else []
    status = describe_status(latest.get("status", ""))
    flags = ["Valeur provisoire"] if "provisoire" in status else []
    if "estim" in status:
        flags.append("Valeur estimée")
    if DIFFERENT_DEFINITION in status:
        flags.append("Définition différente depuis 2021" if rows.loc[rows["_definition"], "period"].tolist()[-1:] == ["2021"] else "Définition différente")
    breaks = rows.loc[rows["break_id"].ne(""), "_year"]
    if not breaks.empty and breaks.iloc[-1] >= latest["_year"] - 5:
        flags.append(f"Rupture de série en {int(breaks.iloc[-1])}")
    return [*notes, *([" · ".join(flags)] if flags else [])]


def _latest_card(indicator_id: str, frame: pd.DataFrame | None = None, category: str | None = None, label: str = "", href: str = ""):
    """Show the latest national value; with ``href`` the whole card is a link."""
    source = DATA if frame is None else frame
    if indicator_id in HOUSING_CARD_INDICATORS and not source.empty:
        # The national price covers France without Alsace, Moselle and Mayotte (DVF).
        source = source[source["indicator_id"].eq(indicator_id) & source["geography_id"].eq(housing_page.FRANCE_DVF)]
        source = source.assign(geography_id="FR")
    if category is not None and not source.empty:
        source = source[source["category"].eq(category)]
    indicator = INDICATORS[indicator_id]
    rows = series_rows(source, indicator_id, indicator.get("max_gap_years", 1))
    notes = []
    if rows.empty:
        value_text, unit, period_text = "Indisponible", indicator["unit"], "absent de ces données"
    else:
        latest = rows.iloc[-1]
        counted = indicator_id == SAFETY_INDICATOR
        unit = COUNT_UNIT_PLURALS.get(latest["count_unit"], latest["count_unit"]) if counted else latest["unit"]
        value_text = format_number(latest["count"]) if counted else format_number(latest["value"], unit_digits(unit))
        period_text = str(latest["period"])
        notes = [] if counted else _card_notes(rows, str(unit))
    if indicator_id in HOUSING_CARD_INDICATORS:
        notes = ["France hors Alsace, Moselle et Mayotte", *notes]
    percent = not rows.empty and str(unit).startswith("% ")
    label = label or (f"{category} — {indicator['label'].lower()}" if category else french_text(indicator["label"]))
    children = [
        html.Span(label, className="fdv-card-label"),
        html.Span(f"{value_text}\u202f%" if percent else value_text, className="fdv-card-value"),
        html.Span(f"{unit.removeprefix('% ') if percent else unit} · {period_text}", className="fdv-card-unit"),
        *(html.Span(note, className="fdv-card-note") for note in notes),
    ]
    return dcc.Link(children, href=href, className="fdv-card") if href else html.Div(children, className="fdv-card")


def _series_figure(indicator_id: str, frame: pd.DataFrame | None = None):
    """Draw one national series with its breaks and missing years."""
    return build_series_figure(DATA if frame is None else frame, INDICATORS, {indicator_id: INDICATORS[indicator_id]["label"]})


def _nationality_group(population_group: str | None) -> str | None:
    """Translate the "both populations" control value into no filter."""
    return None if population_group in (None, NATIONALITY_ALL_GROUPS) else population_group


def _safety_nationality_view(view: str, population_group: str | None, category: str) -> pd.DataFrame:
    """Return the rows shared by the nationality chart and its CSV export."""
    build_rows = safety_nationality_rows if view == "count" else foreign_share_rows
    return build_rows(DATA, category, _nationality_group(population_group))


def _safety_nationality_figure(view: str, population_group: str | None, category: str):
    rows = _safety_nationality_view(view, population_group, category)
    if rows.empty or rows["value"].isna().all():
        return empty_figure("Aucune donnée de nationalité disponible pour cette sélection")
    if view == "count":
        figure = base_figure(title=f"{category} — nombre de personnes enregistrées", subtitle="France, selon la nationalité", height=500)
        # Colour and symbol carry the nationality, the dash carries the population.
        for (group, nationality), points in rows.groupby(["population_group", "nationality"]):
            add_line(
                figure, points.assign(break_id=""), name=f"{group} — nationalité {nationality.lower()}", unit="personnes", digits=0,
                style=0 if nationality == "Française" else 1, dash="solid" if group == "Mis en cause" else "dot", legend=True,
            )
        y_title = "Nombre de personnes"
    else:
        rows["_year"] = pd.to_numeric(rows["period"], errors="coerce")
        # A flagged break in the Insee context series must not be bridged.
        rows["_segment"] = rows["break_id"].ne("").groupby(rows["population_group"]).cumsum()
        figure = base_figure(title=f"{category} — part des personnes étrangères", subtitle="France, personnes étrangères / (françaises + étrangères)", height=500)
        for group, points in rows.groupby("population_group", sort=False):
            context = group == RESIDENT_POPULATION_LABEL
            add_line(
                figure, points, name=group, unit="%", digits=1, value_name="Part", segment="_segment", legend=True,
                style=NATIONALITY_STYLES.get(group, 3), width=2 if context else 3, dash="dash" if context else "solid",
            )
        y_title = "Part des personnes étrangères (%)"
    year_axis(figure, rows["_year"])
    figure.update_yaxes(title=y_title, rangemode="tozero")
    if view != "count":
        context = rows[rows["population_group"].eq(RESIDENT_POPULATION_LABEL)]
        if not context.empty:
            context = series_rows(context.assign(indicator_id="context"), "context")
            figure = add_discontinuity_markers(figure, context, "population résidente")
    return figure


def _options(labels: dict[str, str]) -> list[dict[str, str]]:
    """Turn a value-to-label mapping into control options."""
    return [{"label": label, "value": value} for value, label in labels.items()]


def _card_route_value(indicator_id: str) -> str:
    """Value of the target section's main control that a home card opens."""
    if indicator_id == HOMICIDE_RATE_INDICATOR:
        return "Homicides"
    if indicator_id in HOUSING_CARD_INDICATORS:
        return "apartment" if "apartment" in indicator_id else "house"
    return indicator_id


def _overview_page():
    if DATA.empty:
        return empty_state("du tableau de bord")
    themes = [
        html.Section(
            [
                html.H3(theme, id=f"theme-{routing.slugify(theme)}", className="fdv-theme-title"),
                *(
                    _latest_card(indicator_id, label=label, href=_page_href(page, section, _card_route_value(indicator_id)))
                    for indicator_id, label, page, section in cards
                ),
            ],
            className=f"fdv-theme fdv-theme-{len(cards)}",
            **{"aria-labelledby": f"theme-{routing.slugify(theme)}"},
        )
        for theme, cards in OVERVIEW_THEMES
    ]
    themes.append(html.Section(
        [
            html.H3("Pour aller plus loin", id="theme-more", className="fdv-theme-title"),
            *(
                dcc.Link(
                    [html.Span(label, className="fdv-card-title"), html.Span(text, className="fdv-card-unit")],
                    href=_page_href(page, section), className="fdv-card fdv-card-plain",
                )
                for page, section, label, text in OVERVIEW_LINKS
            ),
        ],
        className="fdv-theme fdv-theme-2", **{"aria-labelledby": "theme-more"},
    ))
    return html.Div([
        panel([
            html.H2("Comment la France évolue-t-elle ?", className="fdv-pitch-title"),
            html.P(
                "Des statistiques publiques, chacune avec sa source, sa définition, ses ruptures et ses limites. "
                "Choisissez une carte pour voir la série complète et télécharger les données. Aucun score unique ne résume le pays.",
                className="fdv-pitch",
            ),
        ]),
        html.Div(themes, className="fdv-themes"),
        html.P(
            "Dernière valeur disponible pour chaque indicateur. L’écart affiché porte sur dix ans au plus et ne franchit jamais une rupture de série. "
            "Des évolutions simultanées ne prouvent pas un lien de cause à effet.",
            className="fdv-footnote",
        ),
    ])


def _economy_page():
    return html.Div(
        [
            empty_state("économiques") if DATA.empty or not DATA["indicator_id"].isin(ECONOMY_INDICATORS).any() else html.Div(),
            panel(
                [
                    html.H2("Économie, emploi et finances publiques", style={"marginTop": 0}),
                    html.P("Les séries distinguent l’activité moyenne, les prix, le marché du travail et l’endettement public.", style={"color": COLORS["muted"]}),
                    control("Indicateur", dcc.RadioItems(id="economy-indicator", options=_options(ECONOMY_INDICATORS), value="real_gdp_per_capita")),
                ]
            ),
            panel(graph("economy-chart"), marginTop="16px"),
            source_panel(html.Div(id="economy-source-note"), ("Télécharger les données (CSV)", "economy-download-button", "economy-download")),
        ]
    )


def _series_section(key: str):
    """Build a section whose chart has no control."""
    heading, introduction, title, names = SERIES_SECTIONS[key]
    see_also = SERIES_SEE_ALSO.get(key)
    return html.Div([
        panel([
            html.H2(heading, style={"marginTop": 0}),
            html.P(french_text(introduction), style={"color": COLORS["muted"], "maxWidth": "960px", "lineHeight": "1.55", "marginBottom": 0}),
            *([html.P(["Voir aussi : ", dcc.Link(see_also[0], href=_page_href(*see_also[1]))], className="fdv-see-also")] if see_also else []),
        ]),
        panel(graph(f"{key}-chart", build_series_figure(DATA, INDICATORS, names, title)), marginTop="16px"),
        source_panel(_source_note(next(iter(names))), ("Télécharger les données (CSV)", f"{key}-download-button", f"{key}-download")),
    ])


def _attainment_section():
    return html.Div([
        panel([
            html.H2("Niveau d’études des jeunes", style={"marginTop": 0}),
            html.P(
                "Deux mesures issues de l’enquête sur les forces de travail : les diplômés du supérieur parmi les 25–34 ans et les "
                "18–24 ans peu diplômés qui ne sont plus en formation. Elles portent sur des âges différents et ne s’additionnent pas.",
                style={"color": COLORS["muted"], "maxWidth": "960px", "lineHeight": "1.55"},
            ),
            control("Indicateur", dcc.RadioItems(id="attainment-indicator", options=_options(ATTAINMENT_INDICATORS), value="tertiary_attainment_25_34")),
        ]),
        panel(graph("attainment-chart"), marginTop="16px"),
        source_panel(html.Div(id="attainment-source-note"), ("Télécharger les données (CSV)", "attainment-download-button", "attainment-download")),
    ])


def _migration_page():
    cards = (
        ("immigrant_population_share", "Part de la population immigrée"),
        ("foreign_population_share", "Part de la population étrangère"),
        ("first_residence_titles", "Premiers titres de séjour délivrés"),
        ("valid_residence_titles", "Titres de séjour valides"),
    )
    return html.Div(
        [
            empty_state("de population et d’immigration") if DATA.empty or not DATA["indicator_id"].isin(MIGRATION_INDICATORS).any() else html.Div(),
            html.Div(
                [_latest_card(indicator_id, label=label, href=_page_href("population", "immigration", indicator_id)) for indicator_id, label in cards],
                className="fdv-cards",
            ),
            panel(
                [
                    html.H2("Population et immigration", style={"marginTop": 0}),
                    html.P(
                        "L’Insee distingue les immigrés (lieu de naissance et nationalité à la naissance) des étrangers (nationalité actuelle). "
                        "Les premiers titres sont un flux annuel et les titres valides un stock administratif ; aucun ne mesure le solde migratoire.",
                        style={"color": COLORS["muted"], "maxWidth": "900px", "lineHeight": "1.55"},
                    ),
                    control("Indicateur", dcc.RadioItems(id="migration-indicator", options=_options(MIGRATION_INDICATORS), value="first_residence_titles")),
                ],
                marginTop="16px",
            ),
            panel(graph("migration-chart"), marginTop="16px"),
            source_panel(html.Div(id="migration-source-note"), ("Télécharger les données (CSV)", "migration-download-button", "migration-download")),
        ]
    )


def _crime_geographies(crime: pd.DataFrame) -> list[dict[str, str]]:
    """Offer France and the regions present in the dataset."""
    available = set(crime["geography_id"].astype(str)) if not crime.empty else set()
    return [{"label": "France (somme des régions)", "value": "FR", "title": "France (somme des régions)"}] + [
        {"label": name, "value": code, "title": name}
        for code, name in sorted(REGIONS.items(), key=lambda item: item[1])
        if code in available
    ]


def _crime_page():
    crime = DATA[DATA["indicator_id"].eq("recorded_safety")] if not DATA.empty else pd.DataFrame()
    categories = sorted(crime["category"].dropna().unique()) if not crime.empty else ["Homicides", "Cambriolages de logement"]
    return html.Div(
        [
            empty_state("de sécurité") if crime.empty else html.Div(),
            html.Div(
                [
                    _latest_card(HOMICIDE_RATE_INDICATOR, label="Victimes d’homicide, taux national"),
                    _latest_card(SAFETY_INDICATOR, category=HOMICIDE_CATEGORY, label="Homicides, nombre de victimes"),
                ],
                className="fdv-cards",
            ),
            panel(
                [
                    html.H2("Sécurité et délinquance enregistrée", style={"marginTop": 0}),
                    html.P(
                        "Les enregistrements ne couvrent pas tous les faits. Selon la catégorie, l’unité compte des victimes, "
                        "des infractions, des véhicules ou des personnes mises en cause ; ces unités ne s’additionnent pas.",
                        style={"color": COLORS["muted"], "maxWidth": "960px", "lineHeight": "1.55"},
                    ),
                    control_grid(
                        control("Catégorie", dcc.Dropdown(id="crime-category", options=[{"label": category, "value": category, "title": category} for category in categories], value=HOMICIDE_CATEGORY, clearable=False)),
                        control("Territoire", dcc.Dropdown(id="crime-geography", options=_crime_geographies(crime), value="FR", clearable=False)),
                        control("Mesure", dcc.RadioItems(id="crime-metric", options=[{"label": "Taux", "value": "rate"}, {"label": "Nombre", "value": "count"}], value="rate")),
                    ),
                ],
                marginTop="16px",
            ),
            panel(graph("crime-chart"), marginTop="16px"),
            source_panel(html.Div(id="crime-source-note"), ("Télécharger les données (CSV)", "crime-download-button", "crime-download")),
        ]
    )


def _crime_nationality_page():
    nationality_crime = DATA[DATA["indicator_id"].eq("recorded_safety_nationality")] if not DATA.empty else pd.DataFrame()
    categories = sorted(nationality_crime["category"].dropna().unique()) if not nationality_crime.empty else [HOMICIDE_CATEGORY]
    subjects = sorted(nationality_crime["population_group"].dropna().unique()) if not nationality_crime.empty else ["Mis en cause"]
    return html.Div(
        [
            empty_state("de nationalité") if nationality_crime.empty else html.Div(),
            panel(
                [
                    html.H2("Victimes et mis en cause selon la nationalité", style={"marginTop": 0}),
                    html.P(
                        "La source SSMSI distingue ici la nationalité française et étrangère ; elle ne fournit pas de pays d’origine détaillé. "
                        "Les personnes mises en cause ne sont pas nécessairement condamnées.",
                        style={"color": COLORS["muted"], "maxWidth": "960px", "lineHeight": "1.55"},
                    ),
                    control_grid(
                        control("Mesure", dcc.RadioItems(id="crime-nationality-view", options=[{"label": "Part des personnes étrangères (%)", "value": "share"}, {"label": "Nombre de personnes", "value": "count"}], value="share")),
                        control("Population", dcc.Dropdown(id="crime-nationality-subject", options=[{"label": "Victimes enregistrées et mis en cause", "value": NATIONALITY_ALL_GROUPS}] + [{"label": value, "value": value, "title": value} for value in subjects], value=NATIONALITY_ALL_GROUPS, clearable=False)),
                        # Same default as the recorded-crime section, not the first in alphabetical order.
                        control("Catégorie", dcc.Dropdown(id="crime-nationality-category", options=[{"label": value, "value": value, "title": value} for value in categories], value=HOMICIDE_CATEGORY if HOMICIDE_CATEGORY in categories else categories[0], clearable=False)),
                        width=240,
                    ),
                ]
            ),
            panel(graph("crime-nationality-chart"), marginTop="16px"),
            source_panel(
                html.Div(id="crime-nationality-source-note"),
                ("Télécharger la ventilation par nationalité (CSV)", "crime-nationality-download-button", "crime-nationality-download"),
            ),
        ]
    )


def _comparison_page():
    crime_rows = DATA[DATA["indicator_id"].eq("recorded_safety")] if not DATA.empty else pd.DataFrame()
    categories = sorted(crime_rows["category"].dropna().unique()) if not crime_rows.empty else ["Homicides"]
    series_options = [
        {"label": INDICATORS[key]["label"], "value": key, "title": INDICATORS[key]["label"]}
        for key in COMPARISON_INDICATORS
    ]
    return html.Div(
        [
            empty_state("comparatives") if DATA.empty else html.Div(),
            panel(
                [
                    html.H2("Comparer des trajectoires", style={"marginTop": 0}),
                    html.P(
                        "Cette vue aligne deux séries nationales sur leurs années communes et fixe la première année à 100. "
                        "Les séries de sécurité peuvent aussi porter sur une région. La vue décrit des évolutions agrégées ; "
                        "elle ne démontre pas un lien de cause à effet.",
                        style={"color": COLORS["muted"], "maxWidth": "960px", "lineHeight": "1.55"},
                    ),
                    control_grid(
                        control("Série A", dcc.Dropdown(id="comparison-series-a", options=series_options, value="real_gdp_per_capita", clearable=False)),
                        control("Série B", dcc.Dropdown(id="comparison-series-b", options=series_options, value="employment_rate", clearable=False)),
                        html.Div(
                            control("Catégorie de sécurité", dcc.Dropdown(id="comparison-category", options=[{"label": category, "value": category, "title": category} for category in categories], value=HOMICIDE_CATEGORY, clearable=False)),
                            id="comparison-category-control", style={"display": "none"},
                        ),
                        html.Div(
                            control("Territoire de sécurité", dcc.Dropdown(id="comparison-geography", options=_crime_geographies(crime_rows), value="FR", clearable=False)),
                            id="comparison-geography-control", style={"display": "none"},
                        ),
                        html.Div(
                            control("Mesure de sécurité", dcc.RadioItems(id="comparison-crime-measure", options=[{"label": "Taux", "value": "rate"}, {"label": "Nombre", "value": "count"}], value="rate")),
                            id="comparison-crime-measure-control", style={"display": "none"},
                        ),
                    ),
                ]
            ),
            panel(graph("comparison-chart"), marginTop="16px"),
            source_panel(html.Div(id="comparison-source-note"), ("Télécharger la comparaison (CSV)", "comparison-download-button", "comparison-download")),
        ]
    )


@app.server.get("/healthz")
def healthz():
    """Return a lightweight liveness response for the container platform."""
    return {"status": "ok"}, 200


@app.server.get("/metrics")
def metrics():
    """Expose low-cardinality Prometheus metrics for an internal scraper.

    Set FRANCE_DASHBOARD_METRICS=off where nothing scrapes them, such as the
    public deployment (ADR 0012): the endpoint then answers 404.
    """
    if os.environ.get("FRANCE_DASHBOARD_METRICS", "on").lower() == "off":
        return Response("Not Found", status=404, mimetype="text/plain")
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


@app.server.before_request
def start_request_timer():
    """Start timing a request without recording user-controlled URL labels."""
    g.dashboard_request_started = perf_counter()


@app.server.after_request
def observe_request(response):
    """Record request count and duration with bounded route labels."""
    route = request.endpoint or "unknown"
    REQUEST_COUNT.labels(request.method, route, str(response.status_code)).inc()
    started = getattr(g, "dashboard_request_started", None)
    if started is not None:
        REQUEST_LATENCY.labels(request.method, route).observe(perf_counter() - started)
    return response


def _route_choices() -> routing.Choices:
    """List the values of each section's main control, which are also its valid addresses."""
    def ids(values, default):
        return tuple(values), default

    def categories(indicator_id):
        values = sorted(DATA.loc[DATA["indicator_id"].eq(indicator_id), "category"].unique()) if not DATA.empty else []
        values = values or [HOMICIDE_CATEGORY]
        return ids(values, HOMICIDE_CATEGORY if HOMICIDE_CATEGORY in values else values[0])

    choices = {
        ("economie", "indicateurs"): ids(ECONOMY_INDICATORS, "real_gdp_per_capita"),
        ("economie", "secteurs"): ids(sectors_page.SECTOR_LABELS, sectors_page.DEFAULT_SECTOR),
        ("economie", "automobile"): ids(sectors_page.COMPARISONS, sectors_page.DEFAULT_COMPARISON),
        ("niveau-de-vie", "territoires"): ids(FILOSOFI_INDICATORS, FILOSOFI_INDICATORS[1]),
        ("niveau-de-vie", "aides-sociales"): ids(RSA_PROFILE_DIMENSIONS, "sex"),
        ("societe", "education"): ids(ATTAINMENT_INDICATORS, "tertiary_attainment_25_34"),
        ("population", "immigration"): ids(MIGRATION_INDICATORS, "first_residence_titles"),
        ("population", "enfants-scolarises"): ids(
            ("education_primary_age_foreign_share", "education_lower_secondary_age_foreign_share"), "education_primary_age_foreign_share"),
        ("securite", "faits-enregistres"): categories(SAFETY_INDICATOR),
        ("securite", "nationalite"): categories("recorded_safety_nationality"),
        ("logement", "prix"): ids(housing_page.KINDS, "house"),
        ("logement", "taxe-fonciere"): ids((code for code, _ in housing_page.tax_geographies(DATA)), housing_page.TAX_FRANCE),
        ("opinions", "enquetes"): ids(SURVEY_INDICATORS, SURVEY_INDICATORS[0]),
        ("international", "series-francaises"): ids(COMPARISON_INDICATORS, "real_gdp_per_capita"),
        ("sources", "disponibilite"): ids((option["value"] for option in availability_area_options()), "crime_and_linkage"),
    }
    for section, family in routing.INTERNATIONAL_FAMILIES.items():
        options, default = section_indicator_options(family, DATA)
        choices["international", section] = ids((option["value"] for option in options), default)
    return choices


ROUTE_CHOICES = _route_choices()
BLOCK_BUILDERS = {
    ("accueil", "accueil"): _overview_page,
    ("economie", "indicateurs"): _economy_page,
    ("economie", "secteurs"): lambda: sectors_page.sectors_layout(DATA, COLORS, html.Span([
        "Voir aussi : ", dcc.Link("industrie, services et agriculture en part du PIB, par pays (page International)",
                                  href=_page_href("international", "economie")),
        ". Les chiffres diffèrent : la Banque mondiale rapporte les secteurs au PIB, et son industrie comprend la "
        "construction, qui est ici une ligne à part."])),
    ("economie", "automobile"): lambda: sectors_page.car_layout(DATA, COLORS),
    ("niveau-de-vie", "territoires"): lambda: filosofi_layout(COLORS),
    ("niveau-de-vie", "pauvrete"): lambda: _series_section("poverty-trend"),
    ("niveau-de-vie", "logement"): lambda: _series_section("housing-cost"),
    ("niveau-de-vie", "aides-sociales"): lambda: social_assistance_layout(DATA, panel, COLORS, INDICATORS),
    ("logement", "prix"): lambda: housing_page.price_layout(DATA, COLORS, html.Span([
        "Voir aussi : ", dcc.Link("surcharge des coûts du logement (page Niveau de vie)", href=_page_href("niveau-de-vie", "logement"))])),
    ("logement", "taxe-fonciere"): lambda: housing_page.tax_layout(DATA, COLORS),
    ("logement", "prix-et-taxe"): lambda: housing_page.comparison_layout(DATA, COLORS),
    ("societe", "esperance-de-vie"): lambda: _series_section("life-expectancy"),
    ("societe", "education"): _attainment_section,
    ("population", "immigration"): _migration_page,
    ("population", "enfants-scolarises"): lambda: education_layout(COLORS),
    ("securite", "faits-enregistres"): _crime_page,
    ("securite", "nationalite"): _crime_nationality_page,
    ("opinions", "enquetes"): lambda: survey_layout(INDICATORS, COLORS),
    ("international", "pays"): lambda: international_layout(DATA, panel, COLORS),
    ("international", "religion"): lambda: religion_layout(COLORS),
    ("international", "series-francaises"): _comparison_page,
    ("sources", "methode"): lambda: methods_layout(DATA, INDICATORS, DATASET_METADATA),
    ("sources", "disponibilite"): lambda: availability_layout(panel, COLORS),
}


def _block_id(page: str, block: str) -> str:
    return f"block-{page}-{block}"


def _navigation():
    """Main navigation: real links, so that every page can be opened or shared directly."""
    return html.Nav(
        html.Ul([
            html.Li(dcc.Link(page.label, href=_page_href(page.slug)), **{"data-route": page.slug})
            for page in routing.PAGES
        ]),
        id="main-nav", className="fdv-nav", **{"aria-label": "Thèmes"},
    )


def _page_container(page: routing.Page):
    """Keep every page mounted and hidden: selections survive, and no component is removed mid-update."""
    sub_navigation = html.Nav(
        html.Ul([
            html.Li(dcc.Link(section.label, href=_page_href(page.slug, section.slug)), **{"data-route": f"{page.slug}/{section.slug}"})
            for section in page.sections
        ]),
        className="fdv-subnav", **{"aria-label": f"Rubriques — {page.label}"},
    ) if len(page.sections) > 1 else None
    return html.Div(
        [
            sub_navigation,
            *(html.Div(BLOCK_BUILDERS[page.slug, block](), id=_block_id(page.slug, block), hidden=True) for block in page.blocks),
        ],
        id=f"page-{page.slug}", hidden=True,
    )


app.layout = html.Div(
    [
        html.A("Aller au contenu", href="#contenu", className="fdv-skip"),
        dcc.Location(id="url", refresh=False),
        dcc.Store(id="route"),
        _demo_banner(),
        html.Header(
            [
                html.H1(routing.SITE_TITLE, className="fdv-title"),
                html.Div("Des séries vérifiables, des définitions visibles, des conclusions ouvertes.", style={"color": COLORS["muted"]}),
            ],
            className="fdv-container fdv-header",
        ),
        html.Div(_navigation(), className="fdv-container fdv-nav-frame"),
        html.Main(
            [
                html.P(id="route-notice", role="status", className="fdv-notice", hidden=True),
                *(_page_container(page) for page in routing.PAGES),
            ],
            id="contenu", tabIndex=-1,
            className="fdv-container fdv-main",
        ),
        html.Footer(
            [
                html.Div("Conçu pour une lecture descriptive. Sources et limites sont indiquées au niveau de chaque indicateur."),
                html.Div(
                    f"Données préparées le {french_date(DATASET_METADATA['built_at'])}"
                    if DATASET_METADATA["built_at"] != "indisponible" else "Date de préparation des données indisponible",
                    style={"marginTop": "4px"},
                ),
                html.Div(_dataset_version_text(), style={"marginTop": "4px"}),
            ],
            className="fdv-container fdv-footer",
            style={"color": COLORS["muted"], "fontSize": "12px"},
        ),
    ],
    style={"background": COLORS["paper"], "minHeight": "100vh", "color": COLORS["ink"], "fontFamily": "Arial, sans-serif"},
)


def _resolve_route(pathname: str | None, search: str | None) -> routing.Route:
    """Resolve a browser address under the configured URL prefix."""
    try:
        path = app.strip_relative_path(pathname or "/")
    except UnsupportedRelativePath:
        path = "inconnu"
    return routing.resolve(path, search, ROUTE_CHOICES)


@app.callback(
    output={
        "search": Output("url", "search"),
        "route": Output("route", "data"),
        "notice": Output("route-notice", "children"),
        "notice_hidden": Output("route-notice", "hidden"),
        "pages": [Output(f"page-{page.slug}", "hidden") for page in routing.PAGES],
        "blocks": [Output(_block_id(*block), "hidden") for block in routing.BLOCKS],
        "controls": [Output(control_id, "value") for control_id in routing.CONTROLS],
        "family": Output("international-section", "data"),
        "family_options": Output("international-indicator", "options"),
    },
    inputs={
        "pathname": Input("url", "pathname"),
        "search": Input("url", "search"),
        "values": [Input(control_id, "value") for control_id in routing.CONTROLS],
    },
    state={"family": State("international-section", "data")},
)
def synchronise_address(pathname, search, values, family):
    """Keep the address, the visible section and its main control consistent.

    One callback owns both directions, so a change never echoes back: an address
    change sets the control, and a control change only rewrites the query.
    """
    current = dict(zip(routing.CONTROLS, values))
    route = _resolve_route(pathname, search)
    result = {
        "search": no_update, "route": no_update, "notice": no_update, "notice_hidden": no_update,
        "pages": [no_update] * len(routing.PAGES), "blocks": [no_update] * len(routing.BLOCKS),
        "controls": [no_update] * len(routing.CONTROLS), "family": no_update, "family_options": no_update,
    }
    triggered = {item["prop_id"].split(".")[0] for item in ctx.triggered} - {""}
    if triggered and "url" not in triggered:
        values_allowed, _ = ROUTE_CHOICES.get((route.page.slug, route.section.slug), ((), None))
        selected = current.get(route.section.control)
        if route.section.control in triggered and selected in values_allowed and selected != route.value:
            result["search"] = routing.query_string(route, selected, ROUTE_CHOICES)
        return result

    result["route"] = {"page": route.page.slug, "section": route.section.slug, "title": route.title}
    result["notice"] = "" if route.known else "Adresse inconnue ou incomplète : une sélection par défaut est affichée."
    result["notice_hidden"] = route.known
    result["pages"] = [page != route.page for page in routing.PAGES]
    result["blocks"] = [block != (route.page.slug, route.section.block_slug) for block in routing.BLOCKS]
    result["controls"] = [
        route.value if control_id == route.section.control and route.value != current[control_id] else no_update
        for control_id in routing.CONTROLS
    ]
    target = routing.INTERNATIONAL_FAMILIES.get(route.section.slug) if route.page.slug == "international" else None
    if target and target != family:
        result["family"] = target
        result["family_options"] = section_indicator_options(target, DATA)[0]
    return result


app.clientside_callback(
    ClientsideFunction("fdv", "showRoute"), Output("main-nav", "className"), Input("route", "data"), prevent_initial_call=True,
)
# The summary travels inside the figure, so no figure is sent back to the server.
for graph_id in (
    "economy-chart", "attainment-chart", "education-nationality-chart", "filosofi-chart", "religion-chart", "survey-chart",
    "rsa-covered-chart", "rsa-profile-chart", "migration-chart", "crime-chart", "crime-nationality-chart",
    "international-chart", "availability-chart", "comparison-chart",
    "housing-map", "housing-ranking", "housing-tax-chart", "housing-rate-chart", "housing-compare-chart",
    "sector-bars", "sector-chart", "car-value-added-chart", "car-employment-chart", "car-index-chart",
):
    app.clientside_callback(
        ClientsideFunction("fdv", "chartSummary"), Output(f"{graph_id}-summary", "children"), Input(graph_id, "figure"),
    )


@app.callback(
    Output("housing-map", "figure"),
    Output("housing-ranking", "figure"),
    Output("housing-table", "children"),
    Output("housing-headline", "children"),
    Input("housing-kind", "value"),
    Input("housing-measure", "value"),
    Input("housing-year", "value"),
    Input("housing-level", "value"),
    prevent_initial_call=False,
)
@described
def update_housing_prices(kind, measure, year, level):
    kind, measure, level = kind or "house", measure or "median", level or "DEP"
    year = year or (housing_page.price_years(DATA) or [""])[-1]
    return (
        housing_page.patch_price_map(DATA, kind, measure, year),
        housing_page.build_price_ranking(DATA, kind, measure, year, level),
        housing_page.price_table(DATA, kind, measure, year, level),
        housing_page.price_headline(DATA, kind, measure, year),
    )


@app.callback(Output("housing-download", "data"), Input("housing-download-button", "n_clicks"),
              State("housing-kind", "value"), State("housing-measure", "value"), State("housing-year", "value"),
              prevent_initial_call=True)
def download_housing_prices(_clicks, kind, measure, year):
    rows = housing_page.price_download_rows(DATA, kind or "house", measure or "median", year or "")
    return dcc.send_data_frame(rows.to_csv, f"logement-prix-{kind}-{measure}-{year}.csv", index=False)


@app.callback(Output("housing-tax-chart", "figure"), Output("housing-tax-note", "children"),
              Input("housing-tax-geography", "value"))
@described
def update_housing_tax(geography_id):
    geography_id = geography_id or housing_page.TAX_FRANCE
    return housing_page.build_tax_figure(DATA, geography_id), housing_page.tax_note(DATA, geography_id)


@app.callback(Output("housing-tax-download", "data"), Input("housing-tax-download-button", "n_clicks"),
              prevent_initial_call=True)
def download_housing_tax(_clicks):
    return dcc.send_data_frame(housing_page.tax_download_rows(DATA).to_csv, "logement-taxe-fonciere.csv", index=False)


@app.callback(Output("housing-compare-download", "data"), Input("housing-compare-download-button", "n_clicks"),
              prevent_initial_call=True)
def download_housing_comparison(_clicks):
    return dcc.send_data_frame(housing_page.comparison_download_rows(DATA).to_csv, "logement-prix-et-taxe.csv", index=False)


@app.callback(Output("sector-chart", "figure"), Input("sector-code", "value"))
@described
def update_sector_chart(code):
    return sectors_page.build_sector_trend(DATA, code or sectors_page.DEFAULT_SECTOR)


@app.callback(Output("car-value-added-chart", "figure"), Output("car-employment-chart", "figure"),
              Output("car-table", "children"), Input("car-comparison", "value"))
@described
def update_car_charts(comparison):
    comparison = comparison or sectors_page.DEFAULT_COMPARISON
    return (sectors_page.build_car_share_figure(DATA, sectors_page.CAR_VALUE_ADDED_SHARE, comparison),
            sectors_page.build_car_share_figure(DATA, sectors_page.CAR_EMPLOYMENT_SHARE, comparison),
            sectors_page.car_table(DATA, comparison))


def _register_indicator_download(name: str, indicator_id: str, filename: str) -> None:
    """One CSV button per chart, with every contract column of its indicator."""
    def download(_clicks):
        return dcc.send_data_frame(_download_indicator(indicator_id).to_csv, filename, index=False)
    download.__name__ = f"download_{name.replace('-', '_')}"
    app.callback(Output(f"{name}-download", "data"), Input(f"{name}-download-button", "n_clicks"),
                 prevent_initial_call=True)(download)


for _name, _indicator_id, _filename in (
    ("sector", sectors_page.SECTOR_SHARE, "economie-secteurs-valeur-ajoutee.csv"),
    ("car-value-added", sectors_page.CAR_VALUE_ADDED_SHARE, "industrie-automobile-valeur-ajoutee.csv"),
    ("car-employment", sectors_page.CAR_EMPLOYMENT_SHARE, "industrie-automobile-emploi.csv"),
    ("car-index", sectors_page.CAR_PRODUCTION_INDEX, "industrie-automobile-production-mensuelle.csv"),
):
    _register_indicator_download(_name, _indicator_id, _filename)


@app.callback(Output("economy-chart", "figure"), Output("economy-source-note", "children"), Input("economy-indicator", "value"))
@described
def update_economy_chart(indicator_id):
    return _series_figure(indicator_id), _source_note(indicator_id)


@app.callback(Output("attainment-chart", "figure"), Output("attainment-source-note", "children"), Input("attainment-indicator", "value"))
@described
def update_attainment_chart(indicator_id):
    return _series_figure(indicator_id), _source_note(indicator_id)


@app.callback(
    Output("education-nationality-chart", "figure"),
    Output("education-national-summary", "children"),
    Output("education-source-note", "children"),
    Input("education-age-group", "value"),
)
@described
def update_education_nationality(indicator_id):
    selected_id = indicator_id or "education_primary_age_foreign_share"
    figure = build_education_figure(DATA, selected_id, COLORS)
    summary = education_national_summary(DATA, selected_id, COLORS)
    note = education_source_note(selected_id, DATA, COLORS)
    return figure, summary, note


@app.callback(
    Output("education-download", "data"),
    Input("education-download-button", "n_clicks"),
    State("education-age-group", "value"),
    prevent_initial_call=True,
)
def download_education_nationality(_clicks, indicator_id):
    selected_id = indicator_id or "education_primary_age_foreign_share"
    rows = _download_indicator(selected_id)
    return dcc.send_data_frame(rows.to_csv, f"{selected_id}.csv", index=False)


@app.callback(
    Output("filosofi-chart", "figure"),
    Output("filosofi-national-summary", "children"),
    Output("filosofi-source-note", "children"),
    Input("filosofi-indicator", "value"),
    Input("filosofi-level", "value"),
)
@described
def update_filosofi_view(indicator_id, level):
    selected = indicator_id if indicator_id in FILOSOFI_INDICATORS else FILOSOFI_INDICATORS[1]
    return (
        build_filosofi_figure(DATA, selected, level or "REG", COLORS),
        filosofi_national_summary(DATA, selected, COLORS),
        filosofi_source_note(),
    )


@app.callback(
    Output("filosofi-download", "data"),
    Input("filosofi-download-button", "n_clicks"),
    State("filosofi-indicator", "value"),
    State("filosofi-level", "value"),
    prevent_initial_call=True,
)
def download_filosofi(_clicks, indicator_id, level):
    selected = indicator_id if indicator_id in FILOSOFI_INDICATORS else FILOSOFI_INDICATORS[1]
    rows = filosofi_rows(DATA, selected, level or "REG")
    return dcc.send_data_frame(rows.to_csv, f"{selected}_{level or 'REG'}.csv", index=False)


@app.callback(
    Output("religion-chart", "figure"),
    Output("religion-summary", "children"),
    Output("religion-table", "children"),
    Output("religion-source-note", "children"),
    Input("religion-construct", "value"),
    Input("religion-status", "value"),
)
@described
def update_religion_view(construct, status):
    return (
        build_religion_figure(construct, status, COLORS),
        religion_summary(construct, status, COLORS),
        religion_table(construct, status),
        religion_source_note(),
    )


@app.callback(
    Output("religion-download", "data"),
    Input("religion-download-button", "n_clicks"),
    State("religion-construct", "value"),
    State("religion-status", "value"),
    prevent_initial_call=True,
)
def download_religion(_clicks, construct, status):
    rows = religion_export_rows(construct, status)
    return dcc.send_data_frame(rows.to_csv, "religion-source-matrix.csv", index=False)


@app.callback(
    Output("religion-teo2-download", "data"),
    Input("religion-teo2-download-button", "n_clicks"),
    prevent_initial_call=True,
)
def download_religion_teo2(_clicks):
    return dcc.send_data_frame(teo2_affiliation_rows().to_csv, "religion-teo2-france-2019-2020.csv", index=False)


@app.callback(
    Output("religion-ons-download", "data"),
    Input("religion-ons-download-button", "n_clicks"),
    prevent_initial_call=True,
)
def download_religion_ons(_clicks):
    return dcc.send_data_frame(ons_religion_rows().to_csv, "religion-ons-england-wales-2021.csv", index=False)


@app.callback(
    Output("religion-pew-download", "data"),
    Input("religion-pew-download-button", "n_clicks"),
    prevent_initial_call=True,
)
def download_religion_pew(_clicks):
    return dcc.send_data_frame(pew_no_religion_rows().to_csv, "religion-pew-east-asia-2023-no-religion.csv", index=False)


@app.callback(
    Output("survey-chart", "figure"),
    Output("survey-source-note", "children"),
    Input("survey-indicator", "value"),
)
@described
def update_survey_chart(indicator_id):
    figure = build_survey_figure(DATA, indicator_id, INDICATORS, COLORS)
    return figure, survey_source_note(DATA, indicator_id, INDICATORS)


@app.callback(
    Output("rsa-covered-chart", "figure"),
    Output("rsa-covered-summary", "children"),
    Output("rsa-profile-chart", "figure"),
    Output("rsa-source-note", "children"),
    Input("rsa-profile-dimension", "value"),
)
@described
def update_social_assistance(profile_dimension):
    profile_dimension = profile_dimension or "sex"
    return (
        build_rsa_covered_figure(DATA, INDICATORS, COLORS),
        rsa_covered_summary(DATA, COLORS),
        build_rsa_profile_figure(DATA, profile_dimension, INDICATORS, COLORS),
        rsa_source_note(DATA, profile_dimension, INDICATORS, COLORS),
    )


@app.callback(Output("migration-chart", "figure"), Output("migration-source-note", "children"), Input("migration-indicator", "value"))
@described
def update_migration_chart(indicator_id):
    return _series_figure(indicator_id), _source_note(indicator_id)


@app.callback(Output("crime-chart", "figure"), Output("crime-source-note", "children"), Input("crime-category", "value"), Input("crime-geography", "value"), Input("crime-metric", "value"))
@described
def update_crime_chart(category, geography, metric):
    if DATA.empty:
        return empty_figure("Données de sécurité indisponibles", EMPTY_MESSAGE), _source_note("recorded_safety")
    rows = recorded_safety_rows(DATA, category, geography, metric)
    if rows.empty:
        return empty_figure("Aucune observation disponible pour cette sélection"), _source_note("recorded_safety")
    count_unit, unit = rows["count_unit"].iloc[0], rows["unit"].iloc[-1]
    plural = COUNT_UNIT_PLURALS.get(count_unit, count_unit)
    if metric == "count":
        unit, y_title, digits = plural, f"Nombre de {plural}", 0
    else:
        unit = unit.removeprefix(f"{plural} ")
        y_title, digits = f"{plural.capitalize()} {unit}", unit_digits(unit, rows["value"])
    rows = rows.assign(_year=pd.to_numeric(rows["period"], errors="coerce"))
    figure = base_figure(title=f"{category} — {rows['geography_name'].iloc[0]}", subtitle=f"{y_title}, faits enregistrés par la police et la gendarmerie")
    add_line(figure, rows, name=category, unit=unit, digits=digits, value_name="Nombre" if metric == "count" else "Taux")
    year_axis(figure, rows["_year"])
    figure.update_yaxes(title=y_title, rangemode="tozero")
    national_rate = rows["indicator_id"].iloc[0] == HOMICIDE_RATE_INDICATOR
    if national_rate:
        first = rows["period"].iloc[0]
        details = (
            f"Source : SSMSI pour les victimes, Insee pour la population. Dénominateur : {rows['denominator'].iloc[0]}. "
            f"Le taux commence en {first}, première année avec ce dénominateur dans les données du projet ; "
            "la mesure « Nombre » remonte plus loin."
        )
    else:
        denominator_year = str(rows["denominator_year"].iloc[-1]).replace("varies by region", "variable selon la région")
        details = f"Unité de compte de cette série : {count_unit}. Millésime du dénominateur : {denominator_year}."
        if category == HOMICIDE_CATEGORY and metric == "rate":
            details += " Taux publié pour 1 000 habitants, multiplié par 100 pour l’exprimer pour 100 000 habitants."
    note = html.Div(
        [
            _source_note(HOMICIDE_RATE_INDICATOR if national_rate else SAFETY_INDICATOR),
            html.P(details, style={"marginBottom": 0, "fontSize": "13px", "color": COLORS["muted"]}),
        ]
    )
    return figure, note


@app.callback(
    Output("crime-nationality-chart", "figure"),
    Output("crime-nationality-source-note", "children"),
    Input("crime-nationality-view", "value"),
    Input("crime-nationality-subject", "value"),
    Input("crime-nationality-category", "value"),
)
@described
def update_crime_nationality_chart(view, population_group, category):
    figure = _safety_nationality_figure(view, population_group, category)
    note_style = {"fontSize": "13px", "color": COLORS["muted"], "lineHeight": "1.5"}
    if view == "count":
        paragraphs = [
            "Les valeurs sont des décomptes nationaux publiés par le SSMSI, pas des taux de criminalité par nationalité. "
            "Les cellules protégées par le secret statistique apparaissent comme indisponibles.",
        ]
        sources = [_source_note("recorded_safety_nationality")]
    else:
        paragraphs = _foreign_share_notes(population_group, category)
        sources = [_source_note("recorded_safety_nationality"), _source_note("foreign_population_share")]
    if category == "Homicides":
        paragraphs.append(
            "Homicides : selon le SSMSI, la somme de ce fichier ne coïncide pas avec le total national publié, qui fait foi."
        )
    return figure, html.Div([*(html.P(text, style=note_style) for text in paragraphs), *sources])


def _foreign_share_notes(population_group: str | None, category: str) -> list[str]:
    """Describe how to read the displayed share, its gaps and its context line."""
    notes = [
        "Calcul : personnes étrangères / (personnes françaises + étrangères), pour la même année, la même catégorie "
        "et la même population. Les fichiers SSMSI du 29 janvier 2026 ne comportent pas de modalité « nationalité inconnue » "
        "et leur documentation ne précise pas le traitement de ces cas ; les deux groupes y totalisent l’ensemble publié. "
        "Si l’une des deux valeurs n’est pas publiée, la part n’est pas calculée.",
        "Cette part n’est ni un rapport de risque ni un taux de délinquance. Des personnes enregistrées peuvent ne pas "
        "résider en France ; elles ne figurent alors pas dans la population résidente. L’âge et le sexe, le lieu de "
        "résidence, la situation socio-économique, le signalement et l’activité policière peuvent différer entre les "
        "groupes ; leur effet n’est pas mesuré ici. Mis en cause ne signifie pas condamné.",
    ]
    rows = _safety_nationality_view("share", population_group, category)
    if rows.empty:
        return notes
    is_context = rows["population_group"].eq(RESIDENT_POPULATION_LABEL)
    shares, context = rows[~is_context], rows[is_context & rows["value"].notna()]
    missing = shares[shares["value"].isna()]
    if not missing.empty:
        cells = ", ".join(f"{row.population_group} {row.period}" for row in missing.itertuples())
        notes.append(f"Part non calculée (valeur non publiée ou total nul) : {cells}.")
    if _nationality_group(population_group) is None:
        absent = {"Mis en cause", "Victimes enregistrées"} - set(shares["population_group"])
        if absent:
            notes.append(f"Population absente de la source pour cette catégorie : {', '.join(sorted(absent))}.")
    context_note = "Repère en tirets : part des étrangers dans la population résidente (Insee), pour la même année"
    years_without_context = sorted(set(shares["period"]) - set(context["period"]))
    if years_without_context:
        context_note += f" ; aucune valeur pour {', '.join(years_without_context)}, sans extrapolation"
    provisional = context.loc[context["status"].eq("provisoire"), "period"].tolist()
    if provisional:
        context_note += f" ; valeur provisoire pour {', '.join(provisional)}"
    notes.append(f"{context_note}.")
    return notes


def _download_indicator(indicator_id: str) -> pd.DataFrame:
    if DATA.empty:
        return pd.DataFrame(columns=COMMON_DOWNLOAD_COLUMNS)
    frame = DATA[DATA["indicator_id"].eq(indicator_id)].copy()
    keep = [column for column in COMMON_DOWNLOAD_COLUMNS if column in frame]
    return frame[keep]


@app.callback(Output("economy-download", "data"), Input("economy-download-button", "n_clicks"), State("economy-indicator", "value"), prevent_initial_call=True)
def download_economy(_clicks, indicator_id):
    return dcc.send_data_frame(_download_indicator(indicator_id).to_csv, f"{indicator_id}.csv", index=False)


@app.callback(Output("attainment-download", "data"), Input("attainment-download-button", "n_clicks"), State("attainment-indicator", "value"), prevent_initial_call=True)
def download_attainment(_clicks, indicator_id):
    return dcc.send_data_frame(_download_indicator(indicator_id).to_csv, f"{indicator_id}.csv", index=False)


def download_series_section(key: str):
    """Export exactly the series drawn in a section without controls."""
    rows = pd.concat([_download_indicator(indicator_id) for indicator_id in SERIES_SECTIONS[key][3]], ignore_index=True)
    return dcc.send_data_frame(rows.to_csv, f"{key.replace('-', '_')}.csv", index=False)


for section_key in SERIES_SECTIONS:
    app.callback(
        Output(f"{section_key}-download", "data"), Input(f"{section_key}-download-button", "n_clicks"), prevent_initial_call=True,
    )(lambda _clicks, key=section_key: download_series_section(key))


@app.callback(
    Output("survey-download", "data"),
    Input("survey-download-button", "n_clicks"),
    State("survey-indicator", "value"),
    prevent_initial_call=True,
)
def download_survey(_clicks, indicator_id):
    if indicator_id not in SURVEY_INDICATORS:
        raise ValueError("Unknown survey indicator")
    return dcc.send_data_frame(
        _download_indicator(indicator_id).to_csv,
        f"{indicator_id}.csv",
        index=False,
    )


@app.callback(
    Output("rsa-download", "data"),
    Input("rsa-download-button", "n_clicks"),
    State("rsa-profile-dimension", "value"),
    prevent_initial_call=True,
)
def download_social_assistance(_clicks, profile_dimension):
    rows = social_assistance_rows(DATA, profile_dimension or "sex")
    keep = [column for column in COMMON_DOWNLOAD_COLUMNS if column in rows]
    return dcc.send_data_frame(rows[keep].to_csv, "rsa_france.csv", index=False)


@app.callback(Output("migration-download", "data"), Input("migration-download-button", "n_clicks"), State("migration-indicator", "value"), prevent_initial_call=True)
def download_migration(_clicks, indicator_id):
    return dcc.send_data_frame(_download_indicator(indicator_id).to_csv, f"{indicator_id}.csv", index=False)


@app.callback(Output("crime-download", "data"), Input("crime-download-button", "n_clicks"), State("crime-category", "value"), State("crime-geography", "value"), State("crime-metric", "value"), prevent_initial_call=True)
def download_crime(_clicks, category, geography, metric):
    if DATA.empty:
        return dcc.send_data_frame(pd.DataFrame(columns=COMMON_DOWNLOAD_COLUMNS).to_csv, "ssmsi.csv", index=False)
    frame = recorded_safety_rows(DATA, category, geography, metric)
    keep = [
        column
        for column in (
            "period", "geography_id", "geography_name", "category", "value", "unit",
            "source_value", "source_unit",
            "denominator", "denominator_value", "denominator_year", "denominator_source_id", "denominator_reference_date", "count", "count_unit",
            "source_id", "source_release", "retrieved_at", "status", "break_id", "notes",
        )
        if column in frame
    ]
    return dcc.send_data_frame(frame[keep].to_csv, f"ssmsi_{category.lower().replace(' ', '_')}_{geography}.csv", index=False)


@app.callback(
    Output("crime-nationality-download", "data"),
    Input("crime-nationality-download-button", "n_clicks"),
    State("crime-nationality-view", "value"),
    State("crime-nationality-subject", "value"),
    State("crime-nationality-category", "value"),
    prevent_initial_call=True,
)
def download_crime_nationality(_clicks, view, population_group, category):
    """Export exactly the rows behind the displayed nationality view."""
    rows = _safety_nationality_view(view, population_group, category)
    if view == "count":
        columns = [*COMMON_DOWNLOAD_COLUMNS, "nationality"]
        rows = rows[[column for column in columns if column in rows]]
    group = _nationality_group(population_group) or "ensemble"
    measure = "nombre" if view == "count" else "part_etrangers"
    filename = f"ssmsi_nationalite_{measure}_{category.lower().replace(' ', '_')}_{group.lower().replace(' ', '_')}.csv"
    return dcc.send_data_frame(rows.to_csv, filename, index=False)


def update_international_country_options(region, section="existing", selected_codes=None):
    return country_selection_for_section(DATA, region, section, selected_codes)


@app.callback(
    Output("international-countries", "options"),
    Output("international-countries", "value"),
    Output("international-country-selection", "data"),
    Input("international-region", "value"),
    Input("international-section", "data"),
    State("international-countries", "value"),
    State("international-country-selection", "data"),
)
def update_international_country_selection(region, section, selected_codes, selection_state):
    return country_selection_with_state(DATA, region, section, selected_codes, selection_state)

@app.callback(
    Output("international-period", "options"),
    Output("international-period", "value"),
    Input("international-indicator", "value"),
    Input("international-countries", "value"),
    Input("international-years", "value"),
)
def update_international_period_options(indicator_id, country_codes=None, year_range=None):
    options = period_options(DATA, indicator_id, country_codes, year_range)
    return options, latest_period(DATA, indicator_id, country_codes, year_range)

@app.callback(
    Output("international-chart", "figure"),
    Output("international-table", "children"),
    Output("international-source-note", "children"),
    Input("international-indicator", "value"),
    Input("international-countries", "value"),
    Input("international-period", "value"),
    Input("international-years", "value"),
)
@described
def update_international_view(indicator_id, country_codes, period, year_range=None):
    indicator_id = indicator_id or next(iter(INTERNATIONAL_INDICATORS))
    country_codes = default_country_codes(DATA, "all") if country_codes is None else country_codes
    figure = build_international_figure(DATA, indicator_id, country_codes, year_range)
    period = period or latest_period(DATA, indicator_id, country_codes, year_range)
    selected_data = DATA
    if year_range and "period" in DATA:
        selected_data = DATA[pd.to_numeric(DATA["period"], errors="coerce").between(*year_range)]
    table = international_table(selected_data, indicator_id, country_codes, period, format_number, COLORS)
    note = international_source_note(selected_data, indicator_id, country_codes, COLORS)
    if indicator_id in SECTOR_SEE_ALSO_INDICATORS:
        note = html.Div([note, html.P([
            "Voir aussi : ", dcc.Link("secteurs d’activité en part de la valeur ajoutée (page Économie)",
                                      href=_page_href("economie", "secteurs")),
            ". Ces indicateurs de la Banque mondiale rapportent les secteurs au PIB (nomenclature CITI) ; "
            "la page Économie les rapporte à la valeur ajoutée, d’après Eurostat, et y sépare la construction de "
            "l’industrie : les chiffres diffèrent."],
            className="fdv-see-also")])
    return figure, table, note

@app.callback(
    Output("availability-countries", "options"),
    Output("availability-countries", "value"),
    Input("availability-region", "value"),
)
def update_availability_country_options(region):
    region = region or "all"
    return availability_country_options(region), default_availability_country_codes(region)


@app.callback(
    Output("availability-focus", "options"),
    Output("availability-focus", "value"),
    Input("availability-area", "value"),
)
def update_availability_focus_options(area_id):
    area_id = area_id or "crime_and_linkage"
    options = availability_dimension_options(area_id)
    default = "crime_migration_background" if area_id == "crime_and_linkage" else options[0]["value"]
    return options, default


@app.callback(
    Output("availability-summary", "children"),
    Output("availability-chart", "figure"),
    Output("availability-matrix", "children"),
    Output("availability-details", "children"),
    Input("availability-countries", "value"),
    Input("availability-focus", "value"),
    Input("availability-area", "value"),
)
@described
def update_availability_view(country_codes, focus, area_id):
    country_codes = country_codes or default_availability_country_codes("all")
    area_id = area_id or "crime_and_linkage"
    focus_options = availability_dimension_options(area_id)
    valid_focus = {option["value"] for option in focus_options}
    focus = focus if focus in valid_focus else focus_options[0]["value"]
    summary = render_availability_summary(country_codes, focus, COLORS)
    figure = build_availability_figure(country_codes, COLORS, area_id)
    matrix = render_availability_matrix(country_codes, COLORS, area_id)
    details = render_availability_details(country_codes, focus, COLORS)
    return summary, figure, matrix, details


@app.callback(
    Output("availability-download", "data"),
    Input("availability-download-button", "n_clicks"),
    State("availability-countries", "value"),
    State("availability-area", "value"),
    prevent_initial_call=True,
)
def download_availability(_clicks, country_codes, area_id):
    rows = availability_rows(country_codes or default_availability_country_codes("all"), area_id=area_id or "crime_and_linkage")
    return dcc.send_data_frame(rows.to_csv, "data_availability_review.csv", index=False)


@app.callback(
    Output("international-download", "data"),
    Input("international-download-button", "n_clicks"),
    State("international-indicator", "value"),
    State("international-countries", "value"),
    State("international-years", "value"),
    prevent_initial_call=True,
)
def download_international(_clicks, indicator_id, country_codes, year_range=None):
    rows = international_rows(DATA, indicator_id, country_codes)
    if year_range and not rows.empty:
        rows = rows[rows["_year"].between(*year_range)]
    keep = [column for column in COMMON_DOWNLOAD_COLUMNS if column in rows]
    filename = f"international_{indicator_id}.csv"
    return dcc.send_data_frame(rows[keep].to_csv, filename, index=False)


def _build_comparison(series_a, series_b, category, geography, metric):
    comparison, label_a, label_b, error = build_comparison_frame(
        DATA, series_a, series_b, category, geography, metric
    )
    if error and comparison.empty:
        return comparison, empty_figure(error, "Aucune comparaison à afficher."), html.Div(
            [
                html.P(error, style={"marginTop": 0}),
                html.P(
                    "Les séries sont agrégées et peuvent différer par définition, période, population couverte et pratiques d’enregistrement. "
                    "Une co-évolution ne démontre pas un lien de cause à effet.",
                    style={"color": COLORS["muted"]},
                ),
            ]
        )
    base_period = comparison["period"].iloc[0]
    figure = base_figure(
        title="Évolutions relatives sur la période commune",
        subtitle=f"Indice, {base_period} = 100. Lecture descriptive, sans lien de cause à effet démontré.",
    )
    for index, (side, label) in enumerate((("series_a", label_a), ("series_b", label_b))):
        unit = str(comparison[f"{side}_unit"].iloc[0])
        values = comparison[f"{side}_value"]
        rows = comparison[["period", f"{side}_index"]].assign(
            status=comparison[f"{side}_status"],
            _value=[f"{format_number(value, unit_digits(unit, values))} {unit}" for value in values],
        )
        add_line(
            figure, rows, name=label, unit="", digits=1, style=index, x="period", y=f"{side}_index",
            value_name="Indice", extra=(("Valeur", "_value"),), legend=True,
        )
    year_axis(figure, comparison["period"])
    figure.update_yaxes(title=f"Indice ({base_period} = 100)")
    summary = html.P(
        f"{len(comparison)} années communes, de {comparison['period'].iloc[0]} à {comparison['period'].iloc[-1]}\u202f; "
        f"chaque série vaut 100 en {base_period}. Les valeurs brutes et leurs unités restent disponibles au téléchargement.",
        style={"marginTop": 0},
    )
    flagged_status = []
    for column, label in (("series_a_status", f"série A, {label_a}"), ("series_b_status", f"série B, {label_b}")):
        flagged = comparison[~comparison[column].fillna("").isin(["published", "final or not marked provisional", ""])]
        if not flagged.empty:
            statuses = " ; ".join(
                f"{describe_status(status)} ({', '.join(group['period'])})" for status, group in flagged.groupby(column)
            )
            flagged_status.append(f"{label} : {statuses}")
    source_status_note = html.P(
        "Statut des observations communes — " + " · ".join(flagged_status) + ".",
        style={"fontSize": "13px", "color": COLORS["muted"]},
    ) if flagged_status else html.Div()
    limitation = html.P(
        "Lecture descriptive uniquement : deux séries peuvent évoluer ensemble sans relation de cause à effet, et cette vue "
        "ne démontre pas un lien de cause à effet. D’autres facteurs et des changements de mesure peuvent contribuer aux évolutions.",
        style={"color": COLORS["muted"], "lineHeight": "1.55"},
    )
    comparison_caveat = html.P(error, style={"fontSize": "13px", "color": COLORS["muted"]}) if error else html.Div()
    notes = html.Div([summary, comparison_caveat, source_status_note, limitation, _source_note(series_a), _source_note(series_b)])
    return comparison, figure, notes


@app.callback(
    Output("comparison-chart", "figure"),
    Output("comparison-source-note", "children"),
    Input("comparison-series-a", "value"),
    Input("comparison-series-b", "value"),
    Input("comparison-category", "value"),
    Input("comparison-geography", "value"),
    Input("comparison-crime-measure", "value"),
)
@described
def update_comparison_chart(series_a, series_b, category, geography, metric):
    _, figure, note = _build_comparison(series_a, series_b, category, geography, metric)
    return figure, note


@app.callback(
    Output("comparison-category-control", "style"),
    Output("comparison-geography-control", "style"),
    Output("comparison-crime-measure-control", "style"),
    Input("comparison-series-a", "value"),
    Input("comparison-series-b", "value"),
)
def toggle_crime_controls(series_a, series_b):
    show = {"display": "block"}
    hide = {"display": "none"}
    style = show if SAFETY_INDICATOR in (series_a, series_b) else hide
    return style, style, style


@app.callback(
    Output("comparison-download", "data"),
    Input("comparison-download-button", "n_clicks"),
    State("comparison-series-a", "value"),
    State("comparison-series-b", "value"),
    State("comparison-category", "value"),
    State("comparison-geography", "value"),
    State("comparison-crime-measure", "value"),
    prevent_initial_call=True,
)
def download_comparison(_clicks, series_a, series_b, category, geography, metric):
    comparison, _, _ = _build_comparison(series_a, series_b, category, geography, metric)
    if comparison.empty:
        return no_update
    filename = f"comparison_{series_a}_{series_b}"
    if SAFETY_INDICATOR in (series_a, series_b):
        filename += f"_{category.lower().replace(' ', '_')}_{geography}"
    return dcc.send_data_frame(comparison.to_csv, f"{filename}.csv", index=False)


if __name__ == "__main__":
    app.run(
        debug=False,
        host=os.environ.get("DASH_HOST", "0.0.0.0"),
        port=int(os.environ.get("DASH_PORT", "8050")),
    )
