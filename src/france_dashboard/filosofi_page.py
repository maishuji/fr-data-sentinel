"""Dashboard components for Insee Filosofi living standards and poverty."""

import pandas as pd
import plotly.graph_objects as go
from dash import dcc, html

from .components import EMPTY_MESSAGE, graph, panel, source_panel
from .figures import NARROW_SPACE, base_figure, empty_figure, format_number, hover_template, number_token, unit_digits
from .filosofi_pipeline import ATTRIBUTION, LICENSE, LICENSE_URL, NOTES

INDICATORS = ("filosofi_median_living_standard", "filosofi_poverty_rate")
LABELS = {INDICATORS[0]: "Niveau de vie médian", INDICATORS[1]: "Taux de pauvreté au seuil de 60 %"}
LEVELS = {"REG": ("Régions", "par région"), "DEP": ("Départements", "par département")}


def _display_unit(unit: str) -> str:
    """Shorten the source unit, whose wording repeats « par »."""
    return "€ par an et par unité de consommation" if unit.startswith("€") else unit


def filosofi_layout(colors: dict[str, str]) -> html.Div:
    """Create the living-standards dashboard tab."""
    return html.Div([
        panel([
            html.H2("Niveau de vie et pauvreté", style={"marginTop": 0}),
            html.P("Instantané territorial Insee pour les revenus 2023. Les valeurs 2021 ne sont pas comparables : Filosofi 2 introduit une rupture méthodologique. Les communes ne sont pas affichées, car la plupart des taux de pauvreté y sont confidentiels.", style={"color": colors["muted"], "maxWidth": "980px", "lineHeight": "1.6"}),
            html.Div([
                html.Div([html.Label("Indicateur"), dcc.Dropdown(id="filosofi-indicator", options=[{"label": "Niveau de vie médian", "value": INDICATORS[0]}, {"label": "Taux de pauvreté", "value": INDICATORS[1]}], value=INDICATORS[1], clearable=False)]),
                html.Div([html.Label("Niveau géographique"), dcc.Dropdown(id="filosofi-level", options=[{"label": label, "value": level} for level, (label, _) in LEVELS.items()], value="REG", clearable=False)]),
            ], style={"display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(240px, 1fr))", "gap": "14px", "maxWidth": "760px"}),
        ]),
        html.Div(id="filosofi-national-summary", style={"marginTop": "16px"}),
        panel(graph("filosofi-chart"), marginTop="16px"),
        source_panel(
            html.Div(id="filosofi-source-note", style={"color": colors["muted"]}),
            ("Télécharger les données (CSV)", "filosofi-download-button", "filosofi-download"),
        ),
    ])


def filosofi_rows(data: pd.DataFrame, indicator_id: str, level: str) -> pd.DataFrame:
    """Select exactly the rows shared by the chart and CSV export."""
    if data.empty or level not in LEVELS:
        return pd.DataFrame(columns=data.columns)
    rows = data[data["indicator_id"].eq(indicator_id)].copy()
    return rows[rows["geography_id"].astype(str).str.startswith(level + "-")]


def build_filosofi_figure(data: pd.DataFrame, indicator_id: str, level: str, colors: dict[str, str]):
    """Show only directly published regional or departmental figures."""
    if data.empty:
        return empty_figure("Données Filosofi indisponibles", EMPTY_MESSAGE)
    rows = filosofi_rows(data, indicator_id, level)
    level_text = LEVELS.get(level, ("", "pour ce niveau géographique"))[1]
    title = f"{LABELS[indicator_id]} {level_text}"
    if rows.empty:
        return empty_figure(title, "Aucune valeur n’est publiée à ce niveau géographique.")
    rows = rows.sort_values("value", ascending=True)
    unit = _display_unit(str(rows["unit"].iloc[0]))
    figure = go.Figure(go.Bar(
        x=rows["value"], y=rows["geography_name"], orientation="h", name=LABELS[indicator_id],
        marker={"color": colors["blue"]}, customdata=rows[["period"]].to_numpy(),
        hovertemplate=hover_template(
            "%{y}", ("Année des revenus", "%{customdata[0]}"),
            ("Valeur", f"{number_token('x', unit_digits(unit))}{NARROW_SPACE}{unit}"),
        ),
    ))
    base_figure(figure, title, "Revenus 2023, France métropolitaine et La Réunion", value_axis="x", height=max(340, 22 * len(rows) + 150))
    figure.update_xaxes(title="% de la population" if unit == "%" else unit, showgrid=True, gridcolor=colors.get("grid", colors["line"]))
    figure.update_yaxes(title=None, showgrid=False, dtick=1)
    return figure


def filosofi_national_summary(data: pd.DataFrame, indicator_id: str, colors: dict[str, str]):
    """Display the metropolitan France source observation as a headline value."""
    rows = data[data["indicator_id"].eq(indicator_id) & data["geography_id"].eq("FRANCE-FM")] if not data.empty else data
    if rows.empty:
        return html.Div("Valeur nationale indisponible dans cette version du tableau de bord.")
    row = rows.iloc[0]
    unit = str(row["unit"])
    value = format_number(float(row["value"]), unit_digits(unit))
    return panel([html.Div("France métropolitaine · revenus 2023", style={"fontSize": "13px", "color": colors["muted"]}), html.Div(f"{value} {_display_unit(unit)}", style={"fontSize": "30px", "fontWeight": 700, "color": colors["blue"], "margin": "5px 0"})])


def filosofi_source_note():
    """Return the source and interpretation caveat for the displayed vintage."""
    return html.Div([
        html.P(ATTRIBUTION + "."),
        html.P(NOTES),
        html.P(["Réutilisation : ", html.A(LICENSE + " ↗", href=LICENSE_URL, target="_blank", rel="noreferrer")]),
        html.A("Documentation de l’opération Insee ↗", href="https://www.insee.fr/fr/metadonnees/source/operation/s2286/presentation", target="_blank", rel="noreferrer"),
    ])
