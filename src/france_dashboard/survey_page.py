"""Dash components for France's recurring opinion-survey series."""

from __future__ import annotations

import pandas as pd
from dash import dcc, html

from .components import EMPTY_MESSAGE, graph, panel, source_panel
from .figures import add_line, base_figure, empty_figure, format_number, french_period

DREES_INDICATORS = (
    "survey_drees_inequality_past",
    "survey_drees_inequality_future",
    "survey_drees_poverty_past",
    "survey_drees_poverty_future",
)
SURVEY_INDICATORS = (
    "survey_consumer_confidence",
    "survey_price_expectations",
    "survey_unemployment_expectations",
) + DREES_INDICATORS

# Source metadata is stored in English; the CSV keeps it unchanged.
COLLECTION_MODES = {"telephone": "téléphone"}
COMMISSIONERS = {
    "European Commission; French implementation by Insee": "Commission européenne, mise en œuvre en France par l’Insee",
    "European Commission": "Commission européenne",
}


def survey_layout(indicators: dict, colors: dict):
    """Build the survey tab controls, chart and source metadata containers."""

    options = [
        {"label": indicators[indicator_id]["label"], "value": indicator_id}
        for indicator_id in SURVEY_INDICATORS
    ]
    return html.Div(
        [
            panel(
                [
                    html.H2("Opinions et confiance", style={"marginTop": 0}),
                    html.P(
                        "Camme : soldes d’opinion mensuels CVS, pas des pourcentages. "
                        "DREES : parts de réponses pondérées annuelles, 2024–2025 seulement ; "
                        "elles ne mesurent pas objectivement la pauvreté ou les inégalités.",
                        style={"color": colors["muted"], "maxWidth": "960px", "lineHeight": "1.55"},
                    ),
                    html.Label("Série Camme (Insee) ou Baromètre DREES"),
                    dcc.Dropdown(
                        id="survey-indicator",
                        options=options,
                        value=SURVEY_INDICATORS[0],
                        clearable=False,
                        style={"maxWidth": "520px"},
                    ),
                ]
            ),
            panel(graph("survey-chart"), marginTop="16px"),
            source_panel(
                html.Div(id="survey-source-note"),
                ("Télécharger la série (CSV)", "survey-download-button", "survey-download"),
            ),
        ]
    )


def _survey_rows(data: pd.DataFrame, indicator_id: str) -> pd.DataFrame:
    """Select one series from the survey that publishes it."""
    survey_id = "drees_barometer" if indicator_id in DREES_INDICATORS else "insee_camme"
    if data.empty or "survey_id" not in data:
        return pd.DataFrame()
    rows = data[data["indicator_id"].eq(indicator_id) & data["survey_id"].eq(survey_id)]
    return rows.sort_values("period").copy()


def build_survey_figure(data: pd.DataFrame, indicator_id: str, indicators: dict, colors: dict):
    """Plot the selected survey with its own period and unit semantics."""
    if indicator_id in DREES_INDICATORS:
        return build_drees_figure(data, indicator_id, indicators)
    rows = _survey_rows(data, indicator_id)
    indicator = indicators[indicator_id]
    if rows.empty:
        return empty_figure(indicator["label"], "Les données de l’enquête Camme ne sont pas disponibles dans cette version.")

    rows["_date"] = pd.to_datetime(rows["period"] + "-01", format="%Y-%m-%d", errors="raise")
    month_number = rows["_date"].dt.year * 12 + rows["_date"].dt.month
    gap = month_number.diff().gt(1)
    source_break = rows.get("break_id", pd.Series("", index=rows.index)).fillna("").astype(str).ne("")
    rows["_segment"] = (gap | source_break).cumsum()

    figure = base_figure(title=indicator["label"], subtitle="Solde d’opinion mensuel corrigé des variations saisonnières (Insee, Camme)")
    add_line(figure, rows, name=indicator["label"], unit="points (solde d’opinion)", digits=0,
             x="_date", segment="_segment", period_name="Mois", width=2)
    figure.update_xaxes(tickformat="%Y", hoverformat="%m/%Y")
    figure.update_yaxes(title=indicator["unit"], zeroline=True, zerolinecolor=colors["muted"])
    return figure


def build_drees_figure(data: pd.DataFrame, indicator_id: str, indicators: dict):
    """Show only audited annual response shares, never Camme monthly balances."""
    rows = _survey_rows(data, indicator_id)
    indicator = indicators[indicator_id]
    if rows.empty:
        return empty_figure(indicator["label"], "Les données du baromètre DREES ne sont pas disponibles dans cette version.")
    rows["_sample"] = [format_number(value) for value in pd.to_numeric(rows["sample_size"], errors="coerce")]
    figure = base_figure(title=indicator["label"], subtitle="Baromètre d’opinion de la DREES, vagues 2024 et 2025 uniquement")
    add_line(figure, rows, name=indicator["label"], unit="% de réponses pondérées", digits=1,
             x="period", period_name="Vague", extra=(("Réponse", "category"), ("Base brute (répondants)", "_sample")))
    figure.update_xaxes(title="Vague annuelle", type="category")
    figure.update_yaxes(title=indicator["unit"], range=[0, 100])
    return figure


def survey_source_note(data: pd.DataFrame, indicator_id: str, indicators: dict):
    """Show survey label, population and method alongside a survey chart."""
    if indicator_id in DREES_INDICATORS:
        return drees_source_note(data, indicator_id, indicators)

    rows = _survey_rows(data, indicator_id)
    indicator = indicators[indicator_id]
    if rows.empty:
        details = EMPTY_MESSAGE
    else:
        latest = rows.sort_values("period").iloc[-1]
        first_period = french_period(rows["period"].min())
        last_period = french_period(rows["period"].max())
        details = (
            f"Question / libellé Insee : {latest['question_wording'].rstrip('.')}. "
            f"Période disponible : {first_period} à {last_period}. "
            f"Population : {latest['population_group']}. "
            f"Mode : {COLLECTION_MODES.get(latest['collection_mode'], latest['collection_mode'])}. "
            f"Institut : {latest['survey_institute']}. "
            f"Commanditaire : {COMMISSIONERS.get(latest['commissioner'], latest['commissioner'])}. "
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
    )


def drees_source_note(data: pd.DataFrame, indicator_id: str, indicators: dict):
    """Explain the audited scope and method limits of an annual DREES share."""
    rows = _survey_rows(data, indicator_id)
    indicator = indicators[indicator_id]
    if rows.empty:
        details = EMPTY_MESSAGE
    else:
        latest = rows.sort_values("period").iloc[-1]
        details = (
            f"Question DREES : {latest['question_wording']} "
            "Vagues affichées : 2024–2025 uniquement ; les années historiques ne sont pas auditées "
            "pour ce pilote. Base brute par question indiquée dans le CSV ; "
            "le pourcentage est pondéré et n’est pas un taux de pauvreté. "
            "Enquête par quotas, en face à face, en France métropolitaine (description générale DREES). "
            "Pour 2025 seulement : Ipsos bva, 4 002 personnes de 18 ans ou plus, "
            "terrain du 13 octobre au 18 décembre. "
            "Institut, dates de terrain et âge détaillé de 2024 : non renseignés par la note 2025. "
            "Source : Baromètre d'opinion Drees, 2024 - 2025."
        )
    return html.Div([
        html.P(indicator["description"], style={"margin": "0 0 6px"}),
        html.P(indicator["note"], style={"margin": "0 0 8px"}),
        html.P(details, style={"margin": "0 0 8px", "fontSize": "13px"}),
        html.A("Ouvrir le catalogue officiel ↗", href=indicator["source_url"], target="_blank",
               rel="noreferrer", style={"fontWeight": 600}),
    ])
