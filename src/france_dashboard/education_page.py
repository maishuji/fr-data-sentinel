"""France-only education nationality proxy dashboard components."""

import pandas as pd
import plotly.graph_objects as go
from dash import dcc, html

from .components import EMPTY_MESSAGE, graph, panel, source_panel
from .figures import COLORWAY, NARROW_SPACE, base_figure, empty_figure, format_number, french_text, hover_template, number_token

SAMPLING_NOTE = (
    "Estimations pondérées issues du fichier détail du recensement. Leur incertitude d’échantillonnage n’est pas "
    "affichée : ce graphique ne permet pas de dire si un écart entre territoires est statistiquement significatif."
)


def education_layout(colors: dict[str, str]) -> html.Div:
    """Build the education tab and its selector/graph components."""
    return html.Div(
        [
            panel([
                html.H2("Nationalité des enfants scolarisés", style={"marginTop": 0}),
                html.P(
                    "Les données publiques contrôlées ne croisent pas nationalité et niveau scolaire. "
                    "Ces deux indicateurs sont donc des indicateurs approchés par l'âge issus du recensement 2021, "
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
                    style={"maxWidth": "640px"},
                ),
            ]),
            html.Div(id="education-national-summary", style={"marginTop": "16px"}),
            panel(graph("education-nationality-chart"), marginTop="16px"),
            source_panel(
                html.Div(id="education-source-note"),
                ("Télécharger les agrégats (CSV)", "education-download-button", "education-download"),
            ),
        ]
    )


def build_education_figure(data: pd.DataFrame, indicator_id: str, colors: dict[str, str]):
    """Plot regional residence-based proxy shares against the national estimate."""
    rows = data[data["indicator_id"].eq(indicator_id)] if not data.empty and "indicator_id" in data else pd.DataFrame()
    if rows.empty:
        return empty_figure("Données éducation indisponibles", EMPTY_MESSAGE)
    national = rows[rows["geography_id"].eq("FR")]
    rows = rows[rows["geography_id"].astype(str).str.startswith("REG-")].sort_values("value", ascending=True)
    if rows.empty:
        return empty_figure("Aucune donnée territoriale disponible", EMPTY_MESSAGE)
    group = str(rows["population_group"].iloc[0])
    figure = go.Figure(go.Bar(
        x=rows["value"],
        y=rows["geography_name"],
        orientation="h",
        name="Part d’enfants de nationalité étrangère",
        marker={"color": colors["blue"]},
        customdata=rows[["period", "count", "denominator_value"]].to_numpy(),
        hovertemplate=hover_template(
            "%{y}",
            ("Année", "%{customdata[0]}"),
            ("Part", number_token("x", 1) + f"{NARROW_SPACE}% des enfants scolarisés du groupe d’âge"),
            ("Enfants de nationalité étrangère (pondéré)", number_token("customdata[1]", 0)),
            ("Enfants scolarisés (pondéré)", number_token("customdata[2]", 0)),
        ),
    ))
    figure = base_figure(
        figure,
        f"Enfants de nationalité étrangère — {group[:1].lower()}{group[1:]}",
        "Par région de résidence, recensement 2021. Incertitude d’échantillonnage non affichée.",
        value_axis="x",
        height=max(340, 24 * len(rows) + 150),
    )
    maximum = float(rows["value"].max())
    if not national.empty:
        reference = float(national["value"].iloc[0])
        maximum = max(maximum, reference)
        figure.add_vline(x=reference, line_dash="dash", line_color=COLORWAY[1], line_width=2.5)
        figure.add_annotation(
            x=reference, y=0, yref="paper", yanchor="bottom", xanchor="left", xshift=6, showarrow=False,
            text=f"France : {format_number(reference, 1)}{NARROW_SPACE}%", bgcolor="rgba(255, 255, 255, 0.9)",
        )
    figure.update_xaxes(
        title="% des enfants scolarisés", range=[0, max(maximum * 1.08, 1)],
        showgrid=True, gridcolor=colors["grid"],
    )
    figure.update_yaxes(title=None, showgrid=False)
    return figure


def education_national_summary(data: pd.DataFrame, indicator_id: str, colors: dict[str, str]):
    """Present the national estimate and its weighted numerator/denominator."""
    rows = data[
        data["indicator_id"].eq(indicator_id) & data["geography_id"].eq("FR")
    ] if not data.empty else data
    if rows.empty:
        return html.Div("Estimation nationale indisponible dans cette version du tableau de bord.")
    row = rows.iloc[0]
    return panel(
        [
            html.Div("France — recensement 2021", style={"fontSize": "13px", "color": colors["muted"]}),
            html.Div(f"{format_number(float(row['value']), 1)} %", style={"fontSize": "30px", "fontWeight": 700, "color": colors["blue"], "margin": "5px 0"}),
            html.Div(
                f"Numérateur pondéré : {format_number(float(row['count']))} · Dénominateur pondéré : {format_number(float(row['denominator_value']))}",
                style={"fontSize": "13px", "color": colors["muted"]},
            ),
        ]
    )


def education_source_note(indicator_id: str, data: pd.DataFrame, colors: dict[str, str]):
    """Show source vintage and the limitations next to the chart."""
    rows = data[data["indicator_id"].eq(indicator_id)] if not data.empty else data
    source_release = str(rows["source_release"].iloc[0]) if not rows.empty else "Recensement de la population 2021"
    notes = str(rows["notes"].iloc[0]) if not rows.empty else (
        "Indicateur approché par l'âge uniquement : le niveau scolaire n'est pas renseigné dans cette source."
    )
    return html.Div(
        [
            html.P(f"Source : Insee, {source_release}.", style={"marginBottom": "4px"}),
            html.P(french_text(notes).replace("Proxy d'âge", "Indicateur approché par l'âge"), style={"color": colors["muted"], "fontSize": "13px"}),
            html.P(SAMPLING_NOTE, style={"color": colors["muted"], "fontSize": "13px"}),
            html.A(
                "Fichier détail Insee sur data.gouv.fr ↗",
                href="https://www.data.gouv.fr/datasets/recensement-de-la-population-fichiers-detail-individus-localises-au-canton-ou-ville",
                target="_blank",
                rel="noreferrer",
                style={"color": colors["blue"], "fontWeight": 600},
            ),
        ],
    )
