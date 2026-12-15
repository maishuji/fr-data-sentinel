"""French-language Dash app for exploring documented indicators on France."""

# pylint: disable=too-many-lines

from pathlib import Path
import json
import os
from time import perf_counter
import sys

import pandas as pd
import plotly.express as px
from flask import Response, g, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from dash import Dash, Input, Output, State, dcc, html, no_update

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from france_dashboard.catalog import INDICATORS, REGIONS  # noqa: E402
from france_dashboard.international import INTERNATIONAL_INDICATORS  # noqa: E402
from france_dashboard.international_page import international_layout, international_source_note, international_table, section_indicator_options  # noqa: E402
from france_dashboard.international_view import build_international_figure, default_country_codes, international_rows, latest_period, country_selection_for_section, country_selection_with_state, period_options  # noqa: E402
from france_dashboard.analysis import RESIDENT_POPULATION_LABEL, SAFETY_INDICATOR, build_comparison_frame, foreign_share_rows, safety_nationality_rows  # noqa: E402
from france_dashboard.availability import availability_country_options, availability_dimension_options, availability_rows, default_availability_country_codes  # noqa: E402
from france_dashboard.availability_page import availability_layout, build_availability_figure, render_availability_details, render_availability_matrix, render_availability_summary  # noqa: E402
from france_dashboard.survey_page import SURVEY_INDICATORS, build_survey_figure, survey_layout, survey_source_note  # noqa: E402
from france_dashboard.social_assistance_page import build_rsa_covered_figure, build_rsa_profile_figure, rsa_covered_summary, rsa_source_note, social_assistance_layout, social_assistance_rows  # noqa: E402
from france_dashboard.education_page import build_education_figure, education_layout, education_national_summary, education_source_note  # noqa: E402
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
COLORS = {
    "ink": "#162d40",
    "muted": "#586b7c",
    "blue": "#296b8c",
    "teal": "#4b9b8e",
    "gold": "#d79a36",
    "paper": "#f3f6f8",
    "white": "#ffffff",
    "line": "#d9e1e7",
}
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
NATIONALITY_ALL_GROUPS = "all"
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
    version = str(manifest.get("dataset_version", "indisponible"))
    if manifest.get("demo"):
        parent = manifest.get("parent_dataset_version", "indisponible")
        version = f"ÉCHANTILLON DE DÉMONSTRATION, données partielles — {version} (extrait de {parent})"
    return {
        "dataset_version": version,
        "built_at": str(manifest.get("built_at", "indisponible")),
    }


DATASET_METADATA = load_dataset_metadata()


def _format_number(value: float, digits: int = 0) -> str:
    if pd.isna(value):
        return "Indisponible"
    formatted = f"{value:,.{digits}f}"
    return formatted.replace(",", " ").replace(".", ",")


def _base_figure(figure):
    figure.update_layout(
        template="plotly_white",
        margin={"l": 16, "r": 20, "t": 54, "b": 20},
        font={"family": "Arial, sans-serif", "color": COLORS["ink"]},
        title={"x": 0.02, "xanchor": "left", "font": {"size": 17}},
        hovermode="x unified",
        legend={"orientation": "h", "y": 1.02, "x": 1, "xanchor": "right"},
    )
    figure.update_xaxes(title=None, showgrid=False, linecolor=COLORS["line"])
    figure.update_yaxes(gridcolor="#e7edf1", zeroline=False)
    return figure


def _panel(children, **style):
    panel_style = {
        "background": COLORS["white"],
        "border": f"1px solid {COLORS['line']}",
        "borderRadius": "12px",
        "padding": "20px",
        "boxShadow": "0 2px 8px rgba(22, 45, 64, .04)",
    }
    panel_style.update(style)
    return html.Div(children, style=panel_style)


def _source_note(indicator_id: str):
    indicator = INDICATORS[indicator_id]
    rows = DATA[DATA["indicator_id"].eq(indicator_id)] if not DATA.empty else DATA
    provenance = []
    if not rows.empty:
        france_rows = rows[rows["geography_id"].eq("FR")].sort_values("period")
        latest = france_rows.iloc[-1] if not france_rows.empty else rows.iloc[-1]
        provenance.append(f"Dernière période préparée : {latest['period']}.")
        if latest.get("source_release"):
            provenance.append(f"Publication source : {latest['source_release']}.")
        if latest.get("retrieved_at") and latest["retrieved_at"] != "not recorded":
            provenance.append(f"Téléchargement : {latest['retrieved_at']}.")
        if latest.get("status") and latest["status"] not in {"published", "final or not marked provisional"}:
            provenance.append(f"Statut source : {latest['status']}.")
    return html.Div(
        [
            html.P(indicator["description"], style={"margin": "0 0 6px"}),
            html.P(indicator["note"], style={"margin": "0 0 8px", "color": COLORS["muted"]}),
            html.P(" ".join(provenance), style={"margin": "0 0 8px", "color": COLORS["muted"], "fontSize": "12px"}) if provenance else html.Div(),
            html.A(
                "Ouvrir la source officielle ↗",
                href=indicator["source_url"],
                target="_blank",
                rel="noreferrer",
                style={"color": COLORS["blue"], "fontWeight": 600},
            ),
        ],
        style={"fontSize": "14px", "lineHeight": "1.5"},
    )


def _empty_state(topic: str):
    return _panel(
        [
            html.H3(f"Données {topic} indisponibles", style={"marginTop": 0}),
            html.P("Préparez les sources locales avant d’ouvrir le tableau de bord."),
            html.Code("make fetch-data && make prepare-data"),
        ],
        borderLeft=f"4px solid {COLORS['gold']}",
    )


def _latest_card(indicator_id: str, frame: pd.DataFrame | None = None, category: str | None = None):
    source = DATA if frame is None else frame
    rows = source[source["indicator_id"].eq(indicator_id)] if not source.empty else source
    if category is not None and not rows.empty:
        rows = rows[rows["category"].eq(category)]
    if not rows.empty:
        rows = rows[rows["geography_id"].eq("FR")].sort_values("period")
    indicator = INDICATORS[indicator_id]
    if rows.empty:
        value_text, period_text = "En préparation", "Source à intégrer"
        unit = indicator["unit"]
        status = ""
    else:
        latest = rows.iloc[-1]
        value = latest["count"] if indicator_id == "recorded_safety" else latest["value"]
        if indicator_id == "recorded_safety":
            digits = 0
        elif "%" in str(latest.get("unit", "")):
            digits = 1
        elif "millions" in str(latest.get("unit", "")):
            digits = 1
        else:
            digits = 0
        value_text = _format_number(value, digits)
        unit = latest["unit"]
        if indicator_id == "recorded_safety":
            unit = COUNT_UNIT_PLURALS.get(latest["count_unit"], latest["count_unit"])
        period_text = str(latest["period"])
        status = str(latest.get("status", ""))
    label = f"{category} — {indicator['label'].lower()}" if category else indicator["label"]
    children = [
        html.Div(label, style={"fontSize": "14px", "color": COLORS["muted"], "minHeight": "38px"}),
        html.Div(value_text, style={"fontSize": "26px", "fontWeight": 700, "color": COLORS["ink"], "margin": "12px 0 3px"}),
        html.Div(f"{unit} · {period_text}", style={"fontSize": "12px", "color": COLORS["muted"]}),
    ]
    if status == "provisoire":
        children.append(html.Div("Valeur provisoire", style={"color": "#8a5a00", "fontSize": "12px", "marginTop": "8px"}))
    return _panel(children, padding="18px", minWidth="190px", flex="1 1 190px")


def _add_series_discontinuity_markers(figure, rows: pd.DataFrame, max_gap_years: int, series_name: str = ""):
    """Make source breaks and missing-year gaps visible on time-series charts."""
    suffix = f" ({series_name})" if series_name else ""
    gap = rows["_year"].diff().gt(max_gap_years) | rows["_year"].diff().lt(1)
    source_break = rows["break_id"].fillna("").astype(str).ne("")
    discontinuities = []
    for index in rows.index[gap | source_break]:
        year = rows.at[index, "_year"]
        if pd.isna(year):
            continue
        labels = []
        if gap.at[index]:
            labels.append("année manquante")
        if source_break.at[index]:
            break_id = rows.at[index, "break_id"]
            labels.append(
                "changement de définition"
                if "définition" in str(break_id).casefold()
                else "rupture de série"
            )
        discontinuities.append((float(year), " · ".join(labels) + suffix))

    if not discontinuities:
        return figure

    minimum_year = rows["_year"].min()
    maximum_year = rows["_year"].max()
    edge_threshold = max(2, (maximum_year - minimum_year) * 0.12)
    figure.update_layout(margin={"t": 82})
    for marker_index, (year, label) in enumerate(discontinuities):
        figure.add_vline(
            x=year,
            line_dash="dash",
            line_color=COLORS["gold"],
            line_width=1.5,
            opacity=0.9,
        )
        figure.add_annotation(
            x=year,
            y=1.01 + (marker_index % 2) * 0.06,
            xref="x",
            yref="paper",
            text=f"{int(year)} · {label}",
            showarrow=False,
            xanchor="right" if year >= maximum_year - edge_threshold else "left",
            yanchor="bottom",
            font={"size": 10, "color": "#8a5a00"},
            bgcolor="rgba(255, 255, 255, 0.9)",
            bordercolor=COLORS["gold"],
            borderwidth=1,
            borderpad=3,
        )
    return figure


def _series_figure(indicator_id: str, frame: pd.DataFrame | None = None):
    source = DATA if frame is None else frame
    rows = source[source["indicator_id"].eq(indicator_id)].copy() if not source.empty else source
    if not rows.empty:
        rows = rows[rows["geography_id"].eq("FR")].copy()
        rows["_year"] = pd.to_numeric(rows["period"], errors="coerce")
        rows = rows.sort_values("_year")
    if rows.empty:
        return _base_figure(px.line(title=INDICATORS[indicator_id]["label"]))
    indicator = INDICATORS[indicator_id]
    if "break_id" not in rows:
        rows["break_id"] = ""
    max_gap_years = indicator.get("max_gap_years", 1)
    gap = rows["_year"].diff().gt(max_gap_years) | rows["_year"].diff().lt(1)
    source_break = rows["break_id"].fillna("").astype(str).ne("")
    rows["_segment"] = (gap | source_break).cumsum()
    figure = px.line(
        rows,
        x="_year",
        y="value",
        line_group="_segment",
        markers=True,
        title=indicator["label"],
        hover_data=[column for column in ("status", "source_release") if column in rows],
        color_discrete_sequence=[COLORS["blue"]],
    )
    figure.update_traces(line={"color": COLORS["blue"], "width": 3}, marker={"size": 7})
    figure.update_yaxes(title=indicator["unit"])
    figure.update_xaxes(tickformat=".0f")
    figure = _base_figure(figure)
    return _add_series_discontinuity_markers(figure, rows, max_gap_years)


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
        return _base_figure(px.line(title="Aucune donnée de nationalité disponible pour cette sélection"))
    if view == "count":
        figure = px.line(
            rows,
            x="_year",
            y="value",
            color="nationality",
            line_dash="population_group",
            markers=True,
            title=f"{category} — nombre de personnes enregistrées",
            labels={"nationality": "Nationalité", "population_group": "Population", "_year": "Année", "value": "Nombre"},
            hover_data=[column for column in ("status", "source_release") if column in rows],
            color_discrete_map={"Française": COLORS["blue"], "Étrangère": COLORS["teal"]},
            line_dash_map={"Mis en cause": "solid", "Victimes enregistrées": "dot"},
        )
        y_title = "Nombre de personnes"
    else:
        rows["_year"] = pd.to_numeric(rows["period"], errors="coerce")
        # A flagged break in the Insee context series must not be bridged.
        rows["_segment"] = rows["break_id"].ne("").groupby(rows["population_group"]).cumsum()
        figure = px.line(
            rows,
            x="_year",
            y="value",
            color="population_group",
            line_group="_segment",
            markers=True,
            title=f"{category} — part des personnes étrangères (%)",
            labels={"population_group": "Population", "_year": "Année", "value": "Part (%)"},
            hover_data=["status", "source_release"],
            color_discrete_map={
                "Mis en cause": COLORS["blue"],
                "Victimes enregistrées": COLORS["teal"],
                RESIDENT_POPULATION_LABEL: COLORS["muted"],
            },
        )
        y_title = "Part des personnes étrangères (%)"
    figure.update_traces(line={"width": 3}, marker={"size": 7})
    figure.update_yaxes(title=y_title, rangemode="tozero")
    figure.update_xaxes(tickformat=".0f")
    figure = _base_figure(figure)
    figure.update_layout(legend={"title": None, "y": -0.12, "yanchor": "top", "x": 0, "xanchor": "left"})
    if view != "count":
        figure.update_traces(line={"width": 2, "dash": "dash"}, selector={"name": RESIDENT_POPULATION_LABEL})
        context = rows[rows["population_group"].eq(RESIDENT_POPULATION_LABEL)]
        if not context.empty:
            figure = _add_series_discontinuity_markers(figure, context, 1, "population résidente")
    return figure


def _overview_page():
    if DATA.empty:
        return _empty_state("du tableau de bord")

    economy_cards = [_latest_card(indicator_id) for indicator_id in ("real_gdp_per_capita", "employment_rate", "unemployment_rate", "public_debt_gdp")]
    migration_cards = [
        _latest_card(indicator_id)
        for indicator_id in (
            "immigrant_population_share",
            "foreign_population_share",
            "first_residence_titles",
            "valid_residence_titles",
        )
    ]
    crime_cards = [_latest_card("recorded_safety", category="Homicides")]
    return html.Div(
        [
            _panel(
                [
                    html.Div("QUESTION OUVERTE", style={"fontSize": "11px", "fontWeight": 700, "letterSpacing": "1.5px", "color": COLORS["blue"]}),
                    html.H2("Comment la France évolue-t-elle ?", style={"margin": "8px 0", "fontSize": "30px"}),
                    html.P(
                        "Comparez les indicateurs, leurs périodes et leurs sources. Les tendances peuvent diverger; "
                        "aucun score unique ne résume la trajectoire du pays.",
                        style={"maxWidth": "860px", "fontSize": "16px", "lineHeight": "1.6", "color": COLORS["muted"]},
                    ),
                ],
                padding="26px",
            ),
            html.H3("Économie et finances publiques", style={"margin": "28px 0 12px"}),
            html.Div(economy_cards, style={"display": "flex", "gap": "14px", "flexWrap": "wrap"}),
            html.H3("Population et immigration", style={"margin": "28px 0 12px"}),
            html.Div(migration_cards, style={"display": "flex", "gap": "14px", "flexWrap": "wrap"}),
            html.H3("Sécurité", style={"margin": "28px 0 12px"}),
            html.Div(crime_cards, style={"display": "flex", "gap": "14px", "flexWrap": "wrap"}),
            html.P(
                "Les valeurs affichées sont des indicateurs distincts. Une évolution simultanée ne prouve pas un lien de cause à effet.",
                style={"fontSize": "13px", "color": COLORS["muted"], "marginTop": "24px"},
            ),
        ]
    )


def _economy_page():
    options = [
        {"label": INDICATORS[indicator_id]["label"], "value": indicator_id, "title": INDICATORS[indicator_id]["label"]}
        for indicator_id in ("real_gdp_per_capita", "employment_rate", "unemployment_rate", "public_debt_gdp")
    ]
    return html.Div(
        [
            _empty_state("économiques") if DATA.empty or not DATA["indicator_id"].isin(["public_debt_gdp", "real_gdp_per_capita", "employment_rate", "unemployment_rate"]).any() else html.Div(),
            _panel(
                [
                    html.H2("Économie et finances publiques", style={"marginTop": 0}),
                    html.P("Les séries distinguent l’activité moyenne, le marché du travail et l’endettement public.", style={"color": COLORS["muted"]}),
                    dcc.Dropdown(id="economy-indicator", options=options, value="real_gdp_per_capita", clearable=False, style={"maxWidth": "480px"}),
                ]
            ),
            _panel(dcc.Graph(id="economy-chart", config={"displaylogo": False}), marginTop="16px"),
            html.Div(id="economy-source-note", style={"marginTop": "14px"}),
            html.Button("Télécharger les données CSV", id="economy-download-button", n_clicks=0, style=BUTTON_STYLE),
            dcc.Download(id="economy-download"),
        ]
    )


def _migration_page():
    options = [
        {"label": INDICATORS[indicator_id]["label"], "value": indicator_id, "title": INDICATORS[indicator_id]["label"]}
        for indicator_id in (
            "immigrant_population_share", "foreign_population_share",
            "immigrant_population_count", "foreign_population_count",
            "first_residence_titles", "valid_residence_titles",
        )
    ]
    return html.Div(
        [
            _empty_state("de population et d’immigration") if DATA.empty or not DATA["indicator_id"].isin(["first_residence_titles", "valid_residence_titles", "immigrant_population_share", "foreign_population_share"]).any() else html.Div(),
            _panel(
                [
                    html.H2("Population et immigration", style={"marginTop": 0}),
                    html.P(
                        "L’Insee distingue les immigrés (lieu de naissance et nationalité à la naissance) des étrangers (nationalité actuelle). "
                        "Les premiers titres sont un flux annuel et les titres valides un stock administratif; aucun ne mesure le solde migratoire.",
                        style={"color": COLORS["muted"], "maxWidth": "900px", "lineHeight": "1.55"},
                    ),
                    dcc.Dropdown(id="migration-indicator", options=options, value="first_residence_titles", clearable=False, style={"maxWidth": "480px"}),
                ]
            ),
            _panel(dcc.Graph(id="migration-chart", config={"displaylogo": False}), marginTop="16px"),
            html.Div(id="migration-source-note", style={"marginTop": "14px"}),
            html.Button("Télécharger les données CSV", id="migration-download-button", n_clicks=0, style=BUTTON_STYLE),
            dcc.Download(id="migration-download"),
        ]
    )


def _crime_page():
    crime = DATA[DATA["indicator_id"].eq("recorded_safety")] if not DATA.empty else pd.DataFrame()
    categories = sorted(crime["category"].dropna().unique()) if not crime.empty else ["Homicides", "Cambriolages de logement"]
    nationality_crime = DATA[DATA["indicator_id"].eq("recorded_safety_nationality")] if not DATA.empty else pd.DataFrame()
    nationality_categories = sorted(nationality_crime["category"].dropna().unique()) if not nationality_crime.empty else ["Homicides"]
    nationality_subjects = sorted(nationality_crime["population_group"].dropna().unique()) if not nationality_crime.empty else ["Mis en cause"]
    geography_options = [{"label": "France (somme des régions)", "value": "FR", "title": "France (somme des régions)"}]
    available_geographies = set(crime["geography_id"].astype(str)) if not crime.empty else set()
    geography_options += [
        {"label": name, "value": code, "title": name}
        for code, name in sorted(REGIONS.items(), key=lambda item: item[1])
        if code in available_geographies
    ]
    return html.Div(
        [
            _empty_state("de sécurité") if crime.empty else html.Div(),
            _panel(
                [
                    html.H2("Sécurité et délinquance enregistrée", style={"marginTop": 0}),
                    html.P(
                        "Les enregistrements ne couvrent pas tous les faits. Selon la catégorie, l’unité compte des victimes, "
                        "des infractions, des véhicules ou des personnes mises en cause; ces unités ne s’additionnent pas.",
                        style={"color": COLORS["muted"], "maxWidth": "960px", "lineHeight": "1.55"},
                    ),
                    html.Div(
                        [
                            html.Div([html.Label("Indicateur"), dcc.Dropdown(id="crime-category", options=[{"label": category, "value": category, "title": category} for category in categories], value="Homicides", clearable=False)]),
                            html.Div([html.Label("Territoire"), dcc.Dropdown(id="crime-geography", options=geography_options, value="FR", clearable=False)]),
                            html.Div([html.Label("Mesure"), dcc.RadioItems(id="crime-metric", options=[{"label": "Taux", "value": "rate"}, {"label": "Nombre", "value": "count"}], value="rate", inline=True)]),
                        ],
                        style={"display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(210px, 1fr))", "gap": "14px"},
                    ),
                ]
            ),
            _panel(dcc.Graph(id="crime-chart", config={"displaylogo": False}), marginTop="16px"),
            html.Div(id="crime-source-note", style={"marginTop": "14px"}),
            html.H3("Caractéristiques selon la nationalité", style={"margin": "28px 0 12px"}),
            _panel(
                [
                    html.P(
                        "La source SSMSI distingue ici la nationalité française et étrangère; elle ne fournit pas de pays d’origine détaillé. "
                        "Les personnes mises en cause ne sont pas nécessairement condamnées.",
                        style={"color": COLORS["muted"], "maxWidth": "960px", "lineHeight": "1.55"},
                    ),
                    html.Div(
                        [
                            html.Div([html.Label("Mesure"), dcc.RadioItems(id="crime-nationality-view", options=[{"label": "Part des personnes étrangères (%)", "value": "share"}, {"label": "Nombre de personnes", "value": "count"}], value="share")]),
                            html.Div([html.Label("Population"), dcc.Dropdown(id="crime-nationality-subject", options=[{"label": "Victimes enregistrées et mis en cause", "value": NATIONALITY_ALL_GROUPS}] + [{"label": value, "value": value, "title": value} for value in nationality_subjects], value=NATIONALITY_ALL_GROUPS, clearable=False)]),
                            html.Div([html.Label("Indicateur"), dcc.Dropdown(id="crime-nationality-category", options=[{"label": value, "value": value, "title": value} for value in nationality_categories], value=nationality_categories[0], clearable=False)]),
                        ],
                        style={"display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(240px, 1fr))", "gap": "14px"},
                    ),
                ]
            ),
            _panel(dcc.Graph(id="crime-nationality-chart", config={"displaylogo": False}), marginTop="16px"),
            html.Div(id="crime-nationality-source-note", style={"marginTop": "14px"}),
            html.Button("Télécharger les données CSV", id="crime-download-button", n_clicks=0, style=BUTTON_STYLE),
            dcc.Download(id="crime-download"),
            html.Button("Télécharger la ventilation par nationalité", id="crime-nationality-download-button", n_clicks=0, style=BUTTON_STYLE),
            dcc.Download(id="crime-nationality-download"),
        ]
    )


def _international_page():
    return international_layout(DATA, _panel, BUTTON_STYLE, COLORS)


def _availability_page():
    return availability_layout(_panel, BUTTON_STYLE, COLORS)


def _social_assistance_page():
    return social_assistance_layout(DATA, _panel, BUTTON_STYLE, COLORS, INDICATORS)


def _comparison_page():
    geography_options = [{"label": "France (somme des régions)", "value": "FR", "title": "France (somme des régions)"}]
    if not DATA.empty:
        available_geographies = set(DATA.loc[DATA["indicator_id"].eq("recorded_safety"), "geography_id"].astype(str))
        geography_options += [
            {"label": name, "value": code}
            for code, name in sorted(REGIONS.items(), key=lambda item: item[1])
            if code in available_geographies
        ]
    crime_rows = DATA[DATA["indicator_id"].eq("recorded_safety")] if not DATA.empty else pd.DataFrame()
    categories = sorted(crime_rows["category"].dropna().unique()) if not crime_rows.empty else ["Homicides"]
    series_options = [
        {"label": INDICATORS[key]["label"], "value": key, "title": INDICATORS[key]["label"]}
        for key in COMPARISON_INDICATORS
    ]
    return html.Div(
        [
            _empty_state("comparatives") if DATA.empty else html.Div(),
            _panel(
                [
                    html.H2("Comparer des trajectoires", style={"marginTop": 0}),
                    html.P(
                        "Cette vue aligne deux séries nationales sur leurs années communes et fixe la première année à 100. "
                        "Les séries de sécurité peuvent aussi porter sur une région. La vue décrit des évolutions agrégées; "
                        "elle ne démontre pas un lien de cause à effet.",
                        style={"color": COLORS["muted"], "maxWidth": "960px", "lineHeight": "1.55"},
                    ),
                    html.Div(
                        [
                            html.Div([html.Label("Série A"), dcc.Dropdown(id="comparison-series-a", options=series_options, value="real_gdp_per_capita", clearable=False)]),
                            html.Div([html.Label("Série B"), dcc.Dropdown(id="comparison-series-b", options=series_options, value="employment_rate", clearable=False)]),
                            html.Div(
                                [html.Label("Catégorie de sécurité"), dcc.Dropdown(id="comparison-category", options=[{"label": category, "value": category, "title": category} for category in categories], value="Homicides", clearable=False)],
                                id="comparison-category-control",
                                style={"display": "none"},
                            ),
                            html.Div(
                                [html.Label("Territoire de sécurité"), dcc.Dropdown(id="comparison-geography", options=geography_options, value="FR", clearable=False)],
                                id="comparison-geography-control",
                                style={"display": "none"},
                            ),
                            html.Div(
                                [
                                    html.Label("Mesure de sécurité"),
                                    dcc.RadioItems(
                                        id="comparison-crime-measure",
                                        options=[{"label": "Taux", "value": "rate"}, {"label": "Nombre", "value": "count"}],
                                        value="rate",
                                        inline=True,
                                    ),
                                ],
                                id="comparison-crime-measure-control",
                                style={"display": "none"},
                            ),
                        ],
                        style={"display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(220px, 1fr))", "gap": "14px"},
                    ),
                ]
            ),
            _panel(dcc.Graph(id="comparison-chart", config={"displaylogo": False}), marginTop="16px"),
            html.Div(id="comparison-source-note", style={"marginTop": "14px"}),
            html.Button("Télécharger la comparaison CSV", id="comparison-download-button", n_clicks=0, style=BUTTON_STYLE),
            dcc.Download(id="comparison-download"),
        ]
    )


BUTTON_STYLE = {
    "marginTop": "14px",
    "background": COLORS["blue"],
    "color": "white",
    "border": 0,
    "borderRadius": "8px",
    "padding": "11px 16px",
    "fontWeight": 600,
    "cursor": "pointer",
}

TAB_STYLE = {"padding": "13px 17px", "fontWeight": 600, "color": COLORS["muted"]}
TAB_SELECTED_STYLE = {"padding": "13px 17px", "fontWeight": 700, "color": COLORS["blue"], "borderTop": f"3px solid {COLORS['blue']}"}

app = Dash(__name__)
app.title = "La France en données"


@app.server.get("/healthz")
def healthz():
    """Return a lightweight liveness response for the container platform."""
    return {"status": "ok"}, 200


@app.server.get("/metrics")
def metrics():
    """Expose low-cardinality Prometheus metrics for an internal scraper."""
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


app.layout = html.Div(
    [
        html.Header(
            [
                html.Div("FRANCE / INDICATEURS", style={"fontSize": "11px", "fontWeight": 700, "letterSpacing": "1.8px", "color": COLORS["teal"]}),
                html.H1("La France en données", style={"margin": "6px 0 4px", "fontSize": "30px"}),
                html.Div("Des séries vérifiables, des définitions visibles, des conclusions ouvertes.", style={"color": COLORS["muted"]}),
                html.Div(
                    f"Version des données : {DATASET_METADATA['dataset_version']} · Dernier rafraîchissement : {DATASET_METADATA['built_at']}",
                    style={"color": COLORS["muted"], "fontSize": "12px", "marginTop": "8px"},
                ),
            ],
            style={"maxWidth": "1220px", "margin": "0 auto", "padding": "24px 24px 14px"},
        ),
        html.Main(
            dcc.Tabs(
                id="dashboard-tabs",
                value="overview",
                colors={"border": COLORS["line"], "primary": COLORS["blue"], "background": COLORS["paper"]},
                children=[
                    dcc.Tab(label="Vue d’ensemble", value="overview", children=[_overview_page()], style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
                    dcc.Tab(label="Économie", value="economy", children=[_economy_page()], style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
                    dcc.Tab(label="Éducation", value="education", children=[education_layout(COLORS)], style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
                    dcc.Tab(label="Niveau de vie", value="filosofi", children=[filosofi_layout(COLORS)], style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
                    dcc.Tab(label="Religion", value="religion", children=[religion_layout(COLORS)], style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
                    dcc.Tab(label="Opinions et confiance", value="surveys", children=[survey_layout(INDICATORS, COLORS, BUTTON_STYLE)], style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
                    dcc.Tab(label="Aides sociales", value="social-assistance", children=[_social_assistance_page()], style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
                    dcc.Tab(label="Population et immigration", value="migration", children=[_migration_page()], style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
                    dcc.Tab(label="Sécurité", value="crime", children=[_crime_page()], style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
                    dcc.Tab(label="Comparaisons", value="comparison", children=[_comparison_page()], style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
                    dcc.Tab(label="International", value="international", children=[_international_page()], style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
                    dcc.Tab(label="Disponibilité des données", value="availability", children=[_availability_page()], style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
                ],
            ),
            style={"maxWidth": "1220px", "margin": "0 auto", "padding": "0 24px 40px"},
        ),
        html.Footer(
            "Conçu pour une lecture descriptive. Sources et limites sont indiquées au niveau de chaque indicateur.",
            style={"maxWidth": "1220px", "margin": "0 auto", "padding": "0 24px 28px", "color": COLORS["muted"], "fontSize": "12px"},
        ),
    ],
    style={"background": COLORS["paper"], "minHeight": "100vh", "color": COLORS["ink"], "fontFamily": "Arial, sans-serif"},
)

@app.callback(Output("economy-chart", "figure"), Output("economy-source-note", "children"), Input("economy-indicator", "value"))
def update_economy_chart(indicator_id):
    return _series_figure(indicator_id), _panel(_source_note(indicator_id))


@app.callback(
    Output("education-nationality-chart", "figure"),
    Output("education-national-summary", "children"),
    Output("education-source-note", "children"),
    Input("education-age-group", "value"),
)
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
def update_social_assistance(profile_dimension):
    profile_dimension = profile_dimension or "sex"
    return (
        build_rsa_covered_figure(DATA, INDICATORS, COLORS),
        rsa_covered_summary(DATA, COLORS),
        build_rsa_profile_figure(DATA, profile_dimension, INDICATORS, COLORS),
        rsa_source_note(DATA, profile_dimension, INDICATORS, COLORS),
    )


@app.callback(Output("migration-chart", "figure"), Output("migration-source-note", "children"), Input("migration-indicator", "value"))
def update_migration_chart(indicator_id):
    return _series_figure(indicator_id), _panel(_source_note(indicator_id))


@app.callback(Output("crime-chart", "figure"), Output("crime-source-note", "children"), Input("crime-category", "value"), Input("crime-geography", "value"), Input("crime-metric", "value"))
def update_crime_chart(category, geography, metric):
    if DATA.empty:
        return _base_figure(px.line(title="Les données locales ne sont pas préparées")), _panel(_source_note("recorded_safety"))
    rows = DATA[(DATA["indicator_id"].eq("recorded_safety")) & DATA["category"].eq(category) & DATA["geography_id"].eq(geography)].sort_values("period")
    if rows.empty:
        figure = _base_figure(px.line(title="Aucune observation disponible pour cette sélection"))
        return figure, _panel(_source_note("recorded_safety"))
    if metric == "count":
        y_column = "count"
        y_title = f"Nombre — unité : {rows['count_unit'].iloc[0]}"
    else:
        y_column = "value"
        y_title = rows["unit"].iloc[-1]
    title = f"{category} — {rows['geography_name'].iloc[0]}"
    figure = px.line(rows, x="period", y=y_column, markers=True, title=title)
    figure.update_traces(line={"color": COLORS["blue"], "width": 3}, marker={"size": 7})
    figure.update_yaxes(title=y_title)
    note = html.Div(
        [
            _source_note("recorded_safety"),
            html.P(
                f"Unité de compte de cette série : {rows['count_unit'].iloc[0]}. "
                f"Millésime du dénominateur : {rows['denominator_year'].iloc[-1]}.",
                style={"marginBottom": 0, "fontSize": "13px", "color": COLORS["muted"]},
            ),
        ]
    )
    return _base_figure(figure), _panel(note)


@app.callback(
    Output("crime-nationality-chart", "figure"),
    Output("crime-nationality-source-note", "children"),
    Input("crime-nationality-view", "value"),
    Input("crime-nationality-subject", "value"),
    Input("crime-nationality-category", "value"),
)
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
    return figure, _panel([*(html.P(text, style=note_style) for text in paragraphs), *sources])


def _foreign_share_notes(population_group: str | None, category: str) -> list[str]:
    """Describe how to read the displayed share, its gaps and its context line."""
    notes = [
        "Calcul : personnes étrangères / (personnes françaises + étrangères), pour la même année, la même catégorie "
        "et la même population. Les fichiers SSMSI du 29 janvier 2026 ne comportent pas de modalité « nationalité inconnue » "
        "et leur documentation ne précise pas le traitement de ces cas; les deux groupes y totalisent l’ensemble publié. "
        "Si l’une des deux valeurs n’est pas publiée, la part n’est pas calculée.",
        "Cette part n’est ni un rapport de risque ni un taux de délinquance. Des personnes enregistrées peuvent ne pas "
        "résider en France; elles ne figurent alors pas dans la population résidente. L’âge et le sexe, le lieu de "
        "résidence, la situation socio-économique, le signalement et l’activité policière peuvent différer entre les "
        "groupes; leur effet n’est pas mesuré ici. Mis en cause ne signifie pas condamné.",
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
        context_note += f"; aucune valeur pour {', '.join(years_without_context)}, sans extrapolation"
    provisional = context.loc[context["status"].eq("provisoire"), "period"].tolist()
    if provisional:
        context_note += f"; valeur provisoire pour {', '.join(provisional)}"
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
    frame = DATA[(DATA["indicator_id"].eq("recorded_safety")) & DATA["category"].eq(category) & DATA["geography_id"].eq(geography)].copy()
    if metric == "count":
        frame["value"] = frame["count"]
        frame["unit"] = frame["count_unit"]
    keep = [
        column
        for column in (
            "period", "geography_id", "geography_name", "category", "value", "unit",
            "denominator", "denominator_value", "denominator_year", "count", "count_unit",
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
    Input("international-section", "value"),
    State("international-countries", "value"),
    State("international-country-selection", "data"),
)
def update_international_country_selection(region, section, selected_codes, selection_state):
    return country_selection_with_state(DATA, region, section, selected_codes, selection_state)

app.callback(Output("international-indicator", "options"), Output("international-indicator", "value"),
             Input("international-section", "value"))(section_indicator_options)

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
def update_international_view(indicator_id, country_codes, period, year_range=None):
    indicator_id = indicator_id or next(iter(INTERNATIONAL_INDICATORS))
    country_codes = default_country_codes(DATA, "all") if country_codes is None else country_codes
    figure = _base_figure(build_international_figure(DATA, indicator_id, country_codes, year_range))
    period = period or latest_period(DATA, indicator_id, country_codes, year_range)
    selected_data = DATA
    if year_range and "period" in DATA:
        selected_data = DATA[pd.to_numeric(DATA["period"], errors="coerce").between(*year_range)]
    table = international_table(selected_data, indicator_id, country_codes, period, _format_number, COLORS)
    note = _panel(international_source_note(selected_data, indicator_id, country_codes, COLORS))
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
def update_availability_view(country_codes, focus, area_id):
    country_codes = country_codes or default_availability_country_codes("all")
    area_id = area_id or "crime_and_linkage"
    focus_options = availability_dimension_options(area_id)
    valid_focus = {option["value"] for option in focus_options}
    focus = focus if focus in valid_focus else focus_options[0]["value"]
    summary = render_availability_summary(country_codes, focus, COLORS)
    figure = _base_figure(build_availability_figure(country_codes, COLORS, area_id))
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
        figure = _base_figure(px.line(title=error))
        return comparison, figure, _panel(
            [
                html.P(error, style={"marginTop": 0}),
                html.P(
                    "Les séries sont agrégées et peuvent différer par définition, période, population couverte et pratiques d’enregistrement. "
                    "Une co-évolution ne démontre pas un lien de cause à effet.",
                    style={"color": COLORS["muted"]},
                ),
            ]
        )
    long = pd.concat(
        [
            comparison[["period", "series_a_index"]].rename(columns={"series_a_index": "index"}).assign(series=label_a),
            comparison[["period", "series_b_index"]].rename(columns={"series_b_index": "index"}).assign(series=label_b),
        ],
        ignore_index=True,
    )
    figure = px.line(long, x="period", y="index", color="series", markers=True, title="Évolutions relatives sur la période commune")
    figure.update_traces(line={"width": 3}, marker={"size": 7})
    figure.update_yaxes(title="Index (première année commune = 100)")
    base_period = comparison["period"].iloc[0]
    summary = html.P(
        f"{len(comparison)} années communes, de {comparison['period'].iloc[0]} à {comparison['period'].iloc[-1]}; "
        f"chaque série vaut 100 en {base_period}. Les valeurs brutes et leurs unités restent disponibles au téléchargement.",
        style={"marginTop": 0},
    )
    flagged_status = []
    for column, label in (("series_a_status", f"série A, {label_a}"), ("series_b_status", f"série B, {label_b}")):
        flagged = comparison[~comparison[column].fillna("").isin(["published", "final or not marked provisional", ""])]
        if not flagged.empty:
            statuses = "; ".join(
                f"{status} ({', '.join(group['period'])})" for status, group in flagged.groupby(column)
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
    return comparison, _base_figure(figure), _panel(notes)


@app.callback(
    Output("comparison-chart", "figure"),
    Output("comparison-source-note", "children"),
    Input("comparison-series-a", "value"),
    Input("comparison-series-b", "value"),
    Input("comparison-category", "value"),
    Input("comparison-geography", "value"),
    Input("comparison-crime-measure", "value"),
)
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
