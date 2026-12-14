"""Dashboard components for Insee Filosofi living standards and poverty."""

import pandas as pd
import plotly.express as px
from dash import dcc, html


from .filosofi_pipeline import ATTRIBUTION, LICENSE, LICENSE_URL, NOTES

INDICATORS = ("filosofi_median_living_standard", "filosofi_poverty_rate")


def filosofi_layout(colors: dict[str, str]) -> html.Div:
    """Create the living-standards dashboard tab."""
    return html.Div([
        html.H2("Niveau de vie et pauvreté", style={"marginTop": 0}),
        html.P("Instantané territorial Insee pour les revenus 2023. Les valeurs 2021 ne sont pas comparables : Filosofi 2 introduit une rupture méthodologique. Les communes ne sont pas affichées, car la plupart des taux de pauvreté y sont confidentiels.", style={"color": colors["muted"], "maxWidth": "980px", "lineHeight": "1.6"}),
        html.Div([
            html.Div([html.Label("Indicateur"), dcc.Dropdown(id="filosofi-indicator", options=[{"label": "Niveau de vie médian", "value": INDICATORS[0]}, {"label": "Taux de pauvreté", "value": INDICATORS[1]}], value=INDICATORS[1], clearable=False)]),
            html.Div([html.Label("Niveau géographique"), dcc.Dropdown(id="filosofi-level", options=[{"label": "Régions", "value": "REG"}, {"label": "Départements", "value": "DEP"}], value="REG", clearable=False)]),
        ], style={"display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(240px, 1fr))", "gap": "14px", "maxWidth": "760px"}),
        html.Div(id="filosofi-national-summary", style={"marginTop": "16px"}),
        dcc.Graph(id="filosofi-chart", config={"displaylogo": False}),
        html.Div(id="filosofi-source-note", style={"fontSize": "14px", "lineHeight": "1.5", "color": colors["muted"]}),
        html.Button("Télécharger les données CSV", id="filosofi-download-button", n_clicks=0, style={"marginTop": "14px", "background": colors["blue"], "color": "white", "border": 0, "borderRadius": "8px", "padding": "11px 16px", "fontWeight": 600, "cursor": "pointer"}),
        dcc.Download(id="filosofi-download"),
    ])


def filosofi_rows(data: pd.DataFrame, indicator_id: str, level: str) -> pd.DataFrame:
    """Select exactly the rows shared by the chart and CSV export."""
    if data.empty or level not in {"REG", "DEP"}:
        return pd.DataFrame(columns=data.columns)
    rows = data[data["indicator_id"].eq(indicator_id)].copy()
    return rows[rows["geography_id"].astype(str).str.startswith(level + "-")]


def build_filosofi_figure(data: pd.DataFrame, indicator_id: str, level: str, colors: dict[str, str]):
    """Show only directly published regional or departmental figures."""
    if data.empty:
        return px.bar(title="Données Filosofi non préparées — lancez make fetch-data puis make prepare-data")
    rows = filosofi_rows(data, indicator_id, level)
    if rows.empty:
        return px.bar(title=f"Aucune observation publiée au niveau {level}")
    rows = rows.sort_values("value", ascending=True)
    figure = px.bar(rows, x="value", y="geography_name", orientation="h", labels={"value": rows["unit"].iloc[0], "geography_name": "Territoire"}, color_discrete_sequence=[colors["blue"]], hover_data={"period": True, "geography_id": True})
    figure.update_layout(template="plotly_white", margin={"l": 20, "r": 20, "t": 24, "b": 20})
    return figure


def filosofi_national_summary(data: pd.DataFrame, indicator_id: str, colors: dict[str, str]):
    """Display the metropolitan France source observation as a headline value."""
    rows = data[data["indicator_id"].eq(indicator_id) & data["geography_id"].eq("FRANCE-FM")] if not data.empty else data
    if rows.empty:
        return html.Div("Valeur nationale non disponible dans les données préparées.")
    row = rows.iloc[0]
    return html.Div([html.Div("France métropolitaine · revenus 2023", style={"fontSize": "13px", "color": colors["muted"]}), html.Div(f"{float(row['value']):,.1f} {row['unit']}", style={"fontSize": "30px", "fontWeight": 700, "color": colors["blue"], "margin": "5px 0"})], style={"background": "white", "border": f"1px solid {colors['line']}", "borderRadius": "10px", "padding": "16px"})


def filosofi_source_note():
    """Return the source and interpretation caveat for the displayed vintage."""
    return html.Div([
        html.P(ATTRIBUTION + "."),
        html.P(NOTES),
        html.P(["Réutilisation : ", html.A(LICENSE + " ↗", href=LICENSE_URL, target="_blank", rel="noreferrer")]),
        html.A("Documentation de l’opération Insee ↗", href="https://www.insee.fr/fr/metadonnees/source/operation/s2286/presentation", target="_blank", rel="noreferrer"),
    ])
