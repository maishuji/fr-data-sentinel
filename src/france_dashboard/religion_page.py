"""Dash components for the religion source and availability view."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from dash import dcc, html

from .components import graph, panel, source_panel
from .figures import NARROW_SPACE, PATTERN_STYLE, PATTERNS, base_figure, french_dates, french_text, hover_template, number_token
from .religion import build_religion_availability
from .religion_snapshot import ONS_SOURCE_URL, PEW_FACTS_URL, PEW_SOURCE_URL, PEW_TRANSLATION_DISCLAIMER, SOURCE_URL, UNIVERSE, ons_religion_rows, pew_no_religion_rows, teo2_affiliation_rows


# The ONS labels stay unchanged in the CSV export and are quoted in the note.
ONS_DISPLAY_LABELS = {"Christian": "Chrétiens", "Muslim": "Musulmans", "Hindu": "Hindous"}
STATUS_LABELS = {
    "publié": "Publié (instantané cité)",
    "contexte": "Contexte séparé",
    "indisponible": "Indisponible / à vérifier",
}
CONSTRUCTS = (
    ("Affiliation déclarée", "Affiliation déclarée"),
    ("Contexte France (TeO2)", "Contexte France (TeO2)"),
    ("Infrastructures enregistrées", "Infrastructures enregistrées"),
    ("Infrastructures religieuses", "Infrastructures religieuses"),
)


def religion_layout(colors: dict[str, str]) -> html.Div:
    """Create the transparent religion-data dashboard tab."""
    text_style = {"color": colors["muted"], "maxWidth": "980px", "lineHeight": "1.6"}
    return html.Div([
        panel([
            html.H2("Religion : sources et disponibilité", style={"marginTop": 0}),
            html.P(
                "Cette vue ne fabrique pas de classement religieux. Elle distingue affiliation déclarée, croyance/pratique et infrastructures administratives. Une donnée non vérifiée reste explicitement indisponible.",
                style=text_style,
            ),
            html.Div([
                html.Div([
                    html.Label("Dimension mesurée"),
                    dcc.Dropdown(
                        id="religion-construct",
                        options=[{"label": "Toutes les dimensions", "value": "all"}] + [
                            {"label": label, "value": value} for value, label in CONSTRUCTS
                        ],
                        value="all",
                        clearable=False,
                    ),
                ]),
                html.Div([
                    html.Label("Statut"),
                    dcc.Dropdown(
                        id="religion-status",
                        options=[{"label": "Tous les statuts", "value": "all"}] + [
                            {"label": label, "value": value} for value, label in STATUS_LABELS.items()
                        ],
                        value="all",
                        clearable=False,
                    ),
                ]),
            ], style={"display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(240px, 1fr))", "gap": "14px", "maxWidth": "760px"}),
        ]),
        html.Div(id="religion-summary", style={"marginTop": "16px"}),
        html.H3("France — affiliation déclarée (TeO2, 2019–2020)", className="fdv-section"),
        html.P(
            f"{UNIVERSE}. Pourcentages arrondis publiés par Ined–Insee, figure 2, ligne Ensemble. "
            "Sélection de quatre catégories uniquement : ne pas additionner pour reconstituer 100 %. "
            "1 % ont refusé la question ; effectif et incertitude propres à cette ligne non publiés. "
            "Ce résultat ne décrit ni tous les âges ni la pratique religieuse.",
            style=text_style,
        ),
        panel(graph("religion-teo2-chart", teo2_figure(colors))),
        source_panel(
            html.P(["Source : Insee — enquête Ined–Insee TeO2 (publication du 30/03/2023), ",
                    html.A("figure 2 et classeur", href=SOURCE_URL, target="_blank", rel="noreferrer"),
                    ". Licence Ouverte 2.0 (Insee, sauf mention contraire). Série publiée figée, non rafraîchie automatiquement."]),
            ("Télécharger les chiffres TeO2 (CSV)", "religion-teo2-download-button", "religion-teo2-download"),
        ),
        html.H3("Angleterre et pays de Galles — recensement 2021", className="fdv-section"),
        html.P(
            "Quatre catégories publiées par l'ONS : 46,2 % de chrétiens, 37,2 % sans religion, "
            "6,5 % de musulmans et 1,7 % d'hindous (libellés de la source : Christian, No religion, Muslim, Hindu). "
            "Les pourcentages sont calculés sur tous les résidents habituels, "
            "y compris les non-répondants ; 94,0 % ont répondu à la question. Il s'agit d'une sélection, "
            "pas de la distribution complète. "
            "Le périmètre n'est pas le Royaume-Uni entier.",
            style=text_style,
        ),
        panel(graph("religion-ons-chart", ons_figure(colors))),
        source_panel(
            html.P(["Contains public sector information licensed under the Open Government Licence v3.0. Source : Office for National Statistics, Census 2021, ",
                    html.A("Religion, England and Wales", href=ONS_SOURCE_URL, target="_blank", rel="noreferrer"), "."]),
            ("Télécharger les chiffres ONS (CSV)", "religion-ons-download-button", "religion-ons-download"),
        ),
        html.H3("Taïwan, Japon et Corée du Sud — affiliation sans religion (Pew, 2023)", className="fdv-section"),
        html.P(
            "Part des adultes interrogés déclarant n'avoir aucune religion : Taïwan 27 %, Japon 42 %, Corée du Sud 52 %. "
            "Enquête probabiliste par téléphone (juin–septembre 2023), pondérée sur des repères démographiques. "
            "Les effectifs par pays, bases de réponse et marges d'incertitude ne sont pas indiqués dans la synthèse citée. "
            "Affiliation déclarée ne signifie pas absence de croyance ou de pratique ; les valeurs ne sont pas un classement.",
            style=text_style,
        ),
        panel(graph("religion-pew-chart", pew_figure(colors))),
        source_panel(
            html.Div([
                html.P(["Source : Pew Research Center, ‘Religion and Spirituality in East Asian Societies’ (17 juin 2024), ",
                        html.A("rapport", href=PEW_SOURCE_URL, target="_blank", rel="noreferrer"), " et ",
                        html.A("six faits clés", href=PEW_FACTS_URL, target="_blank", rel="noreferrer"), "."]),
                html.P(PEW_TRANSLATION_DISCLAIMER, style={"color": colors["muted"], "fontStyle": "italic"}),
            ]),
            ("Télécharger l'extrait Pew (CSV)", "religion-pew-download-button", "religion-pew-download"),
        ),
        html.H3("État des sources examinées", className="fdv-section"),
        panel(graph("religion-chart")),
        panel(html.Div(id="religion-table", className="fdv-scroll"), marginTop="16px"),
        source_panel(
            html.Div(id="religion-source-note", style={"color": colors["muted"]}),
            ("Télécharger la matrice des sources (CSV)", "religion-download-button", "religion-download"),
        ),
    ])


def _share_figure(rows: pd.DataFrame, names, title: str, subtitle: str, axis_title: str, color: str, digits: int, period: str):
    """Draw published shares of one source with their value above each bar."""
    figure = go.Figure(go.Bar(
        x=names, y=rows["value"], marker={"color": color}, name=title, width=0.6,
        text=rows["value"], texttemplate=f"%{{text:,.{digits}f}}{NARROW_SPACE}%", textposition="outside", cliponaxis=False,
        hovertemplate=hover_template("%{x}", ("Période", period), ("Part", f"{number_token('y', digits)}{NARROW_SPACE}{axis_title}")),
    ))
    base_figure(figure, title, subtitle, height=400)
    figure.update_yaxes(title=axis_title, range=[0, 60])
    return figure


def pew_figure(colors: dict[str, str]):
    """Show one Pew survey measure, in the source's order: this is not a ranking."""
    rows = pew_no_religion_rows()
    figure = _share_figure(
        rows, rows["geography"], "Adultes déclarant n’avoir aucune religion", "Enquête Pew, juin–septembre 2023",
        "% des adultes (publié)", colors["blue"], 0, "juin–septembre 2023",
    )
    figure.update_xaxes(title="Pays étudié")
    return figure


def ons_figure(colors: dict[str, str]):
    """Show selected ONS categories using the source's stated all-resident base."""
    rows = ons_religion_rows().sort_values("value", ascending=False)
    return _share_figure(
        rows, rows["category"].replace(ONS_DISPLAY_LABELS), "Religion déclarée en Angleterre et au pays de Galles",
        "Recensement du 21 mars 2021, quatre catégories sélectionnées", "% de tous les résidents (publié)",
        colors["blue"], 1, "21 mars 2021",
    )


def teo2_figure(colors: dict[str, str]):
    """Show a single source's published affiliation shares, never a country ranking."""
    rows = teo2_affiliation_rows().sort_values("value", ascending=False)
    return _share_figure(
        rows, rows["category"], "Religion déclarée en France métropolitaine",
        "Enquête TeO2 2019–2020, 18–59 ans, quatre catégories sélectionnées", "% des 18–59 ans (arrondi)",
        colors["blue"], 0, "2019–2020",
    )


def filtered_religion_rows(construct: str | None = "all", status: str | None = "all") -> pd.DataFrame:
    """Filter the source contract without dropping unavailable rows."""
    rows = build_religion_availability()
    if construct and construct != "all":
        rows = rows[rows["construct"].eq(construct)]
    if status and status != "all":
        rows = rows[rows["availability_status"].eq(status)]
    return rows.reset_index(drop=True)


def build_religion_figure(construct: str | None, status: str | None, colors: dict[str, str]):
    """Show counts of availability states, never a fabricated prevalence chart."""
    counts = filtered_religion_rows(construct, status)["availability_status"].value_counts()
    order = [key for key in STATUS_LABELS if key in counts]
    figure = go.Figure(go.Bar(
        x=[STATUS_LABELS[key] for key in order],
        y=[int(counts[key]) for key in order],
        name="Nombre de fiches", width=0.6,
        marker={"color": colors["blue"], "pattern": {**PATTERN_STYLE, "shape": [PATTERNS[list(STATUS_LABELS).index(key)] for key in order]}},
        text=[int(counts[key]) for key in order], textposition="outside", cliponaxis=False,
        hovertemplate=hover_template("%{x}", ("Nombre de fiches", number_token("y", 0))),
    ))
    base_figure(figure, "État des sources — aucun taux religieux n’est inféré", height=380)
    figure.update_yaxes(title="Nombre de fiches", rangemode="tozero")
    return figure


def religion_summary(construct: str | None, status: str | None, colors: dict[str, str]):
    """Summarize the selected contract rows and its publication boundary."""
    rows = filtered_religion_rows(construct, status)
    unavailable = int(rows["availability_status"].eq("indisponible").sum())
    context = int(rows["availability_status"].eq("contexte").sum())
    published = int(rows["availability_status"].eq("publié").sum())
    return panel([
        html.Div("Périmètre religion", style={"fontSize": "13px", "color": colors["muted"]}),
        html.Div(f"{published} fiche(s) publiée(s) · {context} contexte(s) séparé(s) · {unavailable} indisponible(s)", style={"fontSize": "24px", "fontWeight": 700, "color": colors["blue"], "margin": "5px 0"}),
        html.Div("Les fiches publiées sont des instantanés cités, distincts des données automatiquement rafraîchies ; les sources non validées restent indisponibles.", style={"color": colors["muted"]}),
    ])


def religion_table(construct: str | None, status: str | None):
    """Render source-contract rows with their limitations visible."""
    rows = filtered_religion_rows(construct, status)
    columns = ["country_name", "construct", "source_label", "reference_period", "availability_status", "limitation"]
    labels = {
        "country_name": "Pays", "construct": "Dimension mesurée", "source_label": "Source",
        "reference_period": "Période", "availability_status": "Statut", "limitation": "Limite",
    }
    header = html.Tr([html.Th(labels[column], style={"padding": "8px", "textAlign": "left"}) for column in columns])
    body = [html.Tr([html.Td(french_text(french_dates(row[column])).replace("2019-2020", "2019–2020"), style={"padding": "8px", "verticalAlign": "top"}) for column in columns]) for _, row in rows.iterrows()]
    return html.Table([html.Thead(header), html.Tbody(body)], style={"width": "100%", "background": "white", "borderCollapse": "collapse", "fontSize": "13px"})


def religion_source_note():
    """Return source and privacy notes for the religion view."""
    return html.Div([
        html.P("Instantanés chiffrés distincts : Ined–Insee TeO2 (France métropolitaine, 18–59 ans), ONS (Angleterre et pays de Galles) et Pew (Taïwan, Japon, Corée du Sud). Ils sont cités mais ne sont pas rafraîchis automatiquement."),
        html.P("Les temples, organisations, personnes morales et adhérents déclarés ne mesurent pas le nombre de croyants. Aucune religion n’est déduite de la nationalité, de l’origine, du nom ou du lieu de résidence."),
        html.P("Les autres lignes ESS, ISSP/TSCS, Taiwan MOI, Japan ACA/e-Stat et KOSIS restent indisponibles ou en contexte séparé. La matrice téléchargeable détaille chaque source et ses limites."),
    ])


def religion_export_rows(construct: str | None = "all", status: str | None = "all") -> pd.DataFrame:
    """Return the exact rows displayed by the source matrix export."""
    return filtered_religion_rows(construct, status)
