"""Dash components for France's recurring opinion-survey series."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
from dash import dcc, html

SURVEY_INDICATORS = (
    "survey_consumer_confidence",
    "survey_price_expectations",
    "survey_unemployment_expectations",
)


def survey_layout(indicators: dict, colors: dict, button_style: dict):
    """Build the survey tab controls, chart and source metadata containers."""

    options = [
        {"label": indicators[indicator_id]["label"], "value": indicator_id}
        for indicator_id in SURVEY_INDICATORS
    ]
    return html.Div(
        [
            html.Div(
                [
                    html.H2("Opinions et confiance", style={"marginTop": 0}),
                    html.P(
                        "Les soldes d’opinion décrivent les réponses des ménages ; ils ne sont ni des pourcentages "
                        "ni des mesures objectives de l’inflation ou du chômage. Les séries affichées sont corrigées "
                        "des variations saisonnières (CVS).",
                        style={"color": colors["muted"], "maxWidth": "960px", "lineHeight": "1.55"},
                    ),
                    html.Label("Série Camme de l’Insee"),
                    dcc.Dropdown(
                        id="survey-indicator",
                        options=options,
                        value=SURVEY_INDICATORS[0],
                        clearable=False,
                        style={"maxWidth": "520px"},
                    ),
                ],
                style={"background": colors["white"], "border": f"1px solid {colors['line']}",
                       "borderRadius": "12px", "padding": "20px"},
            ),
            html.Div(
                dcc.Graph(id="survey-chart", config={"displaylogo": False}),
                style={"background": colors["white"], "border": f"1px solid {colors['line']}",
                       "borderRadius": "12px", "padding": "12px 20px", "marginTop": "16px"},
            ),
            html.Div(id="survey-source-note", style={"marginTop": "14px"}),
            html.Button("Télécharger la série CSV", id="survey-download-button", n_clicks=0,
                        style=button_style),
            dcc.Download(id="survey-download"),
        ]
    )


def build_survey_figure(data: pd.DataFrame, indicator_id: str, indicators: dict, colors: dict):
    """Plot monthly balances as dates and break lines across missing months."""
    rows = data[
        data["indicator_id"].eq(indicator_id) & data["survey_id"].eq("insee_camme")
    ].copy() if not data.empty and "survey_id" in data else pd.DataFrame()
    indicator = indicators[indicator_id]
    if rows.empty:
        figure = px.line(title=indicator["label"])
        figure.add_annotation(
            text="Données Camme absentes — récupérez la source puis régénérez les données.",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
            font={"color": colors["muted"], "size": 15},
        )
        figure.update_xaxes(visible=False)
        figure.update_yaxes(visible=False)
        figure.update_layout(template="plotly_white", margin={"l": 16, "r": 20, "t": 54, "b": 20})
        return figure

    rows["_date"] = pd.to_datetime(rows["period"] + "-01", format="%Y-%m-%d", errors="raise")
    rows = rows.sort_values("_date")
    month_number = rows["_date"].dt.year * 12 + rows["_date"].dt.month
    gap = month_number.diff().gt(1)
    source_break = rows.get("break_id", pd.Series("", index=rows.index)).fillna("").astype(str).ne("")
    rows["_segment"] = (gap | source_break).cumsum()

    figure = px.line(
        rows,
        x="_date",
        y="value",
        line_group="_segment",
        markers=True,
        title=indicator["label"],
        hover_data={"period": True, "question_wording": True, "_date": False, "_segment": False},
        color_discrete_sequence=[colors["blue"]],
    )
    figure.update_traces(line={"color": colors["blue"], "width": 3}, marker={"size": 5})
    figure.update_layout(
        template="plotly_white",
        margin={"l": 16, "r": 20, "t": 54, "b": 24},
        font={"family": "Arial, sans-serif", "color": colors["ink"]},
        hovermode="x unified",
        showlegend=False,
    )
    figure.update_xaxes(title=None, showgrid=False, linecolor=colors["line"], tickformat="%Y")
    figure.update_yaxes(title=indicator["unit"], gridcolor="#e7edf1", zeroline=True, zerolinecolor=colors["muted"])
    return figure


def survey_source_note(data: pd.DataFrame, indicator_id: str, indicators: dict):
    """Show survey label, population and method alongside a survey chart."""

    rows = data[
        data["indicator_id"].eq(indicator_id) & data["survey_id"].eq("insee_camme")
    ] if not data.empty and "survey_id" in data else pd.DataFrame()
    indicator = indicators[indicator_id]
    if rows.empty:
        details = (
            "Aucune observation Camme n’est préparée localement. Exécutez "
            "« uv run --locked python scripts/fetch_data.py --source insee_camme », "
            "puis « make prepare-data », et redémarrez l’application."
        )
    else:
        latest = rows.sort_values("period").iloc[-1]
        first_period = rows["period"].min()
        last_period = rows["period"].max()
        details = (
            f"Question / libellé Insee : {latest['question_wording']} "
            f"Période disponible : {first_period}–{last_period}. "
            f"Population : {latest['population_group']}. "
            f"Mode : {latest['collection_mode']}. "
            f"Institut : {latest['survey_institute']}. "
            f"Commanditaire : {latest['commissioner']}. "
            "Taille d’échantillon : l’Insee indique environ 1 800 à 2 100 répondants par mois ; la taille d’échantillon exacte et les dates de terrain ne sont pas diffusées par observation dans cette série."
        )
    return html.Div(
        [
            html.P(indicator["description"], style={"margin": "0 0 6px"}),
            html.P(indicator["note"], style={"margin": "0 0 8px"}),
            html.P(details, style={"margin": "0 0 8px", "fontSize": "13px"}),
            html.A("Ouvrir la source officielle ↗", href=indicator["source_url"], target="_blank",
                   rel="noreferrer", style={"fontWeight": 600}),
        ],
        style={"background": "white", "border": "1px solid #d9e1e7", "borderRadius": "12px",
               "padding": "18px", "fontSize": "14px", "lineHeight": "1.5"},
    )
