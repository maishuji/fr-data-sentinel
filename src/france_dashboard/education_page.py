"""France-only education nationality proxy dashboard components."""

import pandas as pd
import plotly.express as px
from dash import dcc, html


def education_layout(colors: dict[str, str]) -> html.Div:
    """Build the education tab and its selector/graph components."""
    return html.Div(
        [
            html.H2("Nationalité des enfants scolarisés", style={"marginTop": 0}),
            html.P(
                "Les données publiques contrôlées ne croisent pas nationalité et niveau scolaire. "
                "Ces deux indicateurs sont donc des proxies d'âge issus du recensement 2021, "
                "et non la part exacte d'élèves étrangers au primaire ou au collège.",
                style={"color": colors["muted"], "maxWidth": "980px", "lineHeight": "1.6"},
            ),
            html.Div(
                [
                    html.Label("Groupe d'âge", htmlFor="education-age-group"),
                    dcc.Dropdown(
                        id="education-age-group",
                        options=[
                            {"label": "Âge du primaire (6–10 ans)", "value": "education_primary_age_foreign_share"},
                            {"label": "Âge du collège (11–14 ans)", "value": "education_lower_secondary_age_foreign_share"},
                        ],
                        value="education_primary_age_foreign_share",
                        clearable=False,
                    ),
                ],
                style={"maxWidth": "640px", "marginBottom": "12px"},
            ),
            html.Div(id="education-national-summary", style={"marginTop": "16px"}),
            dcc.Graph(id="education-nationality-chart", config={"displayModeBar": False}),
            html.Div(id="education-source-note"),
            html.Button(
                "Télécharger les agrégats CSV",
                id="education-download-button",
                n_clicks=0,
                style={"marginTop": "14px", "background": colors["blue"], "color": "white", "border": 0, "borderRadius": "8px", "padding": "11px 16px", "fontWeight": 600, "cursor": "pointer"},
            ),
            dcc.Download(id="education-download"),
        ]
    )


def build_education_figure(data: pd.DataFrame, indicator_id: str, colors: dict[str, str]):
    """Plot regional residence-based proxy shares; the national estimate is shown separately."""
    if data.empty or "indicator_id" not in data:
        return px.bar(title="Données éducation indisponibles")
    rows = data[data["indicator_id"].eq(indicator_id)].copy()
    if rows.empty:
        return px.bar(title="Indicateur non préparé — exécutez make fetch-data puis make prepare-data")
    rows = rows[rows["geography_id"].astype(str).str.startswith("REG-")]
    if rows.empty:
        return px.bar(title="Aucune donnée territoriale disponible")
    rows = rows.sort_values("value", ascending=True)
    figure = px.bar(
        rows,
        x="value",
        y="geography_name",
        orientation="h",
        title=str(rows["population_group"].iloc[0]) + " — recensement 2021",
        labels={"value": "% pondéré", "geography_name": "Territoire de résidence"},
        hover_data={"period": True, "count": ":,.0f", "denominator_value": ":,.0f"},
        color_discrete_sequence=[colors["blue"]],
    )
    figure.update_layout(template="plotly_white", margin={"l": 16, "r": 20, "t": 54, "b": 20})
    figure.update_xaxes(range=[0, max(float(rows["value"].max()) * 1.15, 1)])
    return figure


def education_national_summary(data: pd.DataFrame, indicator_id: str, colors: dict[str, str]):
    """Present the national estimate and its weighted numerator/denominator."""
    rows = data[
        data["indicator_id"].eq(indicator_id) & data["geography_id"].eq("FR")
    ] if not data.empty else data
    if rows.empty:
        return html.Div("Estimation nationale en attente du traitement de la source Insee.")
    row = rows.iloc[0]
    return html.Div(
        [
            html.Div("France — recensement 2021", style={"fontSize": "13px", "color": colors["muted"]}),
            html.Div(f"{float(row['value']):.2f} %", style={"fontSize": "30px", "fontWeight": 700, "color": colors["blue"], "margin": "5px 0"}),
            html.Div(
                f"Numérateur pondéré : {float(row['count']):,.0f} · Dénominateur pondéré : {float(row['denominator_value']):,.0f}",
                style={"fontSize": "13px", "color": colors["muted"]},
            ),
        ],
        style={"background": "white", "border": f"1px solid {colors['line']}", "borderRadius": "10px", "padding": "16px"},
    )


def education_source_note(indicator_id: str, data: pd.DataFrame, colors: dict[str, str]):
    """Show source vintage and the limitations next to the chart."""
    rows = data[data["indicator_id"].eq(indicator_id)] if not data.empty else data
    source_release = str(rows["source_release"].iloc[0]) if not rows.empty else "Recensement de la population 2021"
    notes = str(rows["notes"].iloc[0]) if not rows.empty else (
        "Proxy d'âge uniquement : le niveau scolaire n'est pas renseigné dans cette source."
    )
    return html.Div(
        [
            html.P(f"Source : Insee, {source_release}.", style={"marginBottom": "4px"}),
            html.P(notes, style={"color": colors["muted"], "fontSize": "13px", "lineHeight": "1.5"}),
            html.A(
                "Fichier détail Insee sur data.gouv.fr ↗",
                href="https://www.data.gouv.fr/datasets/recensement-de-la-population-fichiers-detail-individus-localises-au-canton-ou-ville",
                target="_blank",
                rel="noreferrer",
                style={"color": colors["blue"], "fontWeight": 600},
            ),
        ],
        style={"fontSize": "14px"},
    )
