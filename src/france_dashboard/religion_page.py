"""Dash components for the religion source and availability view."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
from dash import dcc, html

from .religion import build_religion_availability
from .religion_snapshot import ONS_SOURCE_URL, PEW_FACTS_URL, PEW_SOURCE_URL, PEW_TRANSLATION_DISCLAIMER, SOURCE_URL, UNIVERSE, ons_religion_rows, pew_no_religion_rows, teo2_affiliation_rows


CONSTRUCTS = (
    ("Affiliation déclarée", "Affiliation déclarée"),
    ("Contexte France (TeO2)", "Contexte France (TeO2)"),
    ("Infrastructures enregistrées", "Infrastructures enregistrées"),
    ("Infrastructures religieuses", "Infrastructures religieuses"),
)


def religion_layout(colors: dict[str, str]) -> html.Div:
    """Create the transparent religion-data dashboard tab."""
    return html.Div([
        html.H2("Religion : sources et disponibilité", style={"marginTop": 0}),
        html.P(
            "Cette vue ne fabrique pas de classement religieux. Elle distingue affiliation déclarée, croyance/pratique et infrastructures administratives. Une donnée non vérifiée reste explicitement indisponible.",
            style={"color": colors["muted"], "maxWidth": "980px", "lineHeight": "1.6"},
        ),
        html.Div([
            html.Div([
                html.Label("Construct"),
                dcc.Dropdown(
                    id="religion-construct",
                    options=[{"label": "Tous les construits", "value": "all"}] + [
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
                    options=[
                        {"label": "Tous les statuts", "value": "all"},
                        {"label": "Publié (instantané cité)", "value": "publié"},
                        {"label": "Indisponible / à vérifier", "value": "indisponible"},
                        {"label": "Contexte séparé", "value": "contexte"},
                    ],
                    value="all",
                    clearable=False,
                ),
            ]),
        ], style={"display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(240px, 1fr))", "gap": "14px", "maxWidth": "760px"}),
        html.Div(id="religion-summary", style={"marginTop": "16px"}),
        html.H3("France — affiliation déclarée (TeO2, 2019–2020)"),
        html.P(
            f"{UNIVERSE}. Pourcentages arrondis publiés par Ined–Insee, figure 2, ligne Ensemble. "
            "Sélection de quatre catégories uniquement : ne pas additionner pour reconstituer 100 %. "
            "1 % ont refusé la question ; effectif et incertitude propres à cette ligne non publiés. "
            "Ce résultat ne décrit ni tous les âges ni la pratique religieuse.",
            style={"color": colors["muted"], "maxWidth": "980px", "lineHeight": "1.6"},
        ),
        dcc.Graph(id="religion-teo2-chart", figure=teo2_figure(colors), config={"displaylogo": False}),
        html.P(["Source : Insee — enquête Ined–Insee TeO2 (publication du 30/03/2023), ",
                html.A("figure 2 et classeur", href=SOURCE_URL, target="_blank"),
                ". Licence Ouverte 2.0 (Insee, sauf mention contraire). Série publiée figée, non rafraîchie automatiquement."]),
        html.Button("Télécharger les chiffres TeO2 (CSV)", id="religion-teo2-download-button", n_clicks=0),
        dcc.Download(id="religion-teo2-download"),
        html.H3("Angleterre et pays de Galles — recensement 2021"),
        html.P(
            "Quatre catégories publiées par l'ONS : 46,2 % Christian, 37,2 % sans religion, "
            "6,5 % Muslim et 1,7 % Hindu. Les pourcentages sont calculés sur tous les résidents habituels, "
            "y compris les non-répondants; 94,0 % ont répondu à la question. Il s'agit d'une sélection, "
            "pas de la distribution complète. "
            "Le périmètre n'est pas le Royaume-Uni entier.",
            style={"color": colors["muted"], "maxWidth": "980px", "lineHeight": "1.6"},
        ),
        dcc.Graph(id="religion-ons-chart", figure=ons_figure(colors), config={"displaylogo": False}),
        html.P(["Contains public sector information licensed under the Open Government Licence v3.0. Source : Office for National Statistics, Census 2021, ",
                html.A("Religion, England and Wales", href=ONS_SOURCE_URL, target="_blank"), "."]),
        html.Button("Télécharger les chiffres ONS (CSV)", id="religion-ons-download-button", n_clicks=0),
        dcc.Download(id="religion-ons-download"),
        html.H3("Taïwan, Japon et Corée du Sud — affiliation sans religion (Pew, 2023)"),
        html.P(
            "Part des adultes interrogés déclarant n'avoir aucune religion : Taïwan 27 %, Japon 42 %, Corée du Sud 52 %. "
            "Enquête probabiliste par téléphone (juin–septembre 2023), pondérée sur des repères démographiques. "
            "Les effectifs par pays, bases de réponse et marges d'incertitude ne sont pas indiqués dans la synthèse citée. "
            "Affiliation déclarée ne signifie pas absence de croyance ou de pratique; les valeurs ne sont pas un classement.",
            style={"color": colors["muted"], "maxWidth": "980px", "lineHeight": "1.6"},
        ),
        dcc.Graph(id="religion-pew-chart", figure=pew_figure(colors), config={"displaylogo": False}),
        html.P(["Source : Pew Research Center, ‘Religion and Spirituality in East Asian Societies’ (17 juin 2024), ",
                html.A("rapport", href=PEW_SOURCE_URL, target="_blank"), " et ",
                html.A("six faits clés", href=PEW_FACTS_URL, target="_blank"), "."]),
        html.P(PEW_TRANSLATION_DISCLAIMER, style={"color": colors["muted"], "fontStyle": "italic"}),
        html.Button("Télécharger l'extrait Pew (CSV)", id="religion-pew-download-button", n_clicks=0),
        dcc.Download(id="religion-pew-download"),
        dcc.Graph(id="religion-chart", config={"displaylogo": False}),
        html.Div(id="religion-table", style={"overflowX": "auto"}),
        html.Div(id="religion-source-note", style={"fontSize": "14px", "lineHeight": "1.5", "color": colors["muted"], "marginTop": "14px"}),
        html.Button("Télécharger la matrice CSV", id="religion-download-button", n_clicks=0, style={"marginTop": "14px", "background": colors["blue"], "color": "white", "border": 0, "borderRadius": "8px", "padding": "11px 16px", "fontWeight": 600, "cursor": "pointer"}),
        dcc.Download(id="religion-download"),
    ])


def pew_figure(colors: dict[str, str]):
    """Show one Pew survey measure across its separately labelled societies."""
    rows = pew_no_religion_rows()
    figure = px.bar(
        rows, x="geography", y="value", text="value",
        labels={"geography": "Pays étudié", "value": "% des adultes (publié)"},
        color_discrete_sequence=[colors["gold"]],
    )
    figure.update_traces(texttemplate="%{text} %", textposition="outside")
    figure.update_layout(template="plotly_white", title="Déclare n'avoir aucune religion — enquête Pew 2023", yaxis_range=[0, 60])
    return figure


def ons_figure(colors: dict[str, str]):
    """Show selected ONS categories using the source's stated all-resident base."""
    rows = ons_religion_rows()
    figure = px.bar(
        rows, x="category", y="value", text="value",
        labels={"category": "Affiliation déclarée", "value": "% de tous les résidents (publié)"},
        color_discrete_sequence=[colors["teal"]],
    )
    figure.update_traces(texttemplate="%{text} %", textposition="outside")
    figure.update_layout(template="plotly_white", title="Angleterre et pays de Galles — Census 2021", yaxis_range=[0, 55])
    return figure


def teo2_figure(colors: dict[str, str]):
    """Show a single source's published affiliation shares, never a country ranking."""
    rows = teo2_affiliation_rows()
    figure = px.bar(
        rows, x="category", y="value", text="value",
        labels={"category": "Affiliation déclarée", "value": "% des 18–59 ans (arrondi)"},
        color_discrete_sequence=[colors["blue"]],
    )
    figure.update_traces(texttemplate="%{text} %", textposition="outside")
    figure.update_layout(template="plotly_white", title="France métropolitaine — TeO2 2019–2020", yaxis_range=[0, 60])
    return figure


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
    rows = filtered_religion_rows(construct, status)
    counts = rows.groupby(["availability_status"], as_index=False).size()
    labels = {"publié": "Publié (instantané cité)", "indisponible": "Indisponible / à vérifier", "contexte": "Contexte séparé"}
    counts["label"] = counts["availability_status"].map(labels).fillna(counts["availability_status"])
    figure = px.bar(counts, x="label", y="size", labels={"label": "État de la source", "size": "Nombre de fiches"}, color_discrete_sequence=[colors["blue"]], text="size")
    figure.update_layout(template="plotly_white", title="État des sources — aucun taux religieux n’est inféré", margin={"l": 20, "r": 20, "t": 54, "b": 20})
    return figure


def religion_summary(construct: str | None, status: str | None, colors: dict[str, str]):
    """Summarize the selected contract rows and its publication boundary."""
    rows = filtered_religion_rows(construct, status)
    unavailable = int(rows["availability_status"].eq("indisponible").sum())
    context = int(rows["availability_status"].eq("contexte").sum())
    published = int(rows["availability_status"].eq("publié").sum())
    return html.Div([
        html.Div("Périmètre religion", style={"fontSize": "13px", "color": colors["muted"]}),
        html.Div(f"{published} fiche(s) publiée(s) · {context} contexte(s) séparé(s) · {unavailable} indisponible(s)", style={"fontSize": "24px", "fontWeight": 700, "color": colors["blue"], "margin": "5px 0"}),
        html.Div("Les fiches publiées sont des instantanés cités, distincts des données automatiquement rafraîchies; les sources non validées restent indisponibles.", style={"color": colors["muted"]}),
    ], style={"background": "white", "border": f"1px solid {colors['line']}", "borderRadius": "10px", "padding": "16px"})


def religion_table(construct: str | None, status: str | None):
    """Render source-contract rows with their limitations visible."""
    rows = filtered_religion_rows(construct, status)
    columns = ["country_name", "construct", "source_label", "reference_period", "availability_status", "limitation"]
    labels = {
        "country_name": "Pays", "construct": "Construct", "source_label": "Source",
        "reference_period": "Période", "availability_status": "Statut", "limitation": "Limite",
    }
    header = html.Tr([html.Th(labels[column], style={"padding": "8px", "textAlign": "left"}) for column in columns])
    body = [html.Tr([html.Td(str(row[column]), style={"padding": "8px", "verticalAlign": "top"}) for column in columns]) for _, row in rows.iterrows()]
    return html.Table([html.Thead(header), html.Tbody(body)], style={"width": "100%", "background": "white", "borderCollapse": "collapse", "fontSize": "13px"})


def religion_source_note():
    """Return source and privacy notes for the religion view."""
    return html.Div([
        html.P("Instantanés chiffrés distincts : Ined–Insee TeO2 (France métropolitaine, 18–59 ans), ONS (Angleterre et pays de Galles) et Pew (Taïwan, Japon, Corée du Sud). Ils sont cités mais ne sont pas rafraîchis automatiquement."),
        html.P("Les temples, organisations, personnes morales et adhérents déclarés ne mesurent pas le nombre de croyants. Aucune religion n’est déduite de la nationalité, de l’origine, du nom ou du lieu de résidence."),
        html.P("Les autres lignes ESS, ISSP/TSCS, Taiwan MOI, Japan ACA/e-Stat et KOSIS DT_1PM1502 restent indisponibles ou en contexte séparé. La matrice détaillée et les décisions de périmètre sont conservées dans docs/religion-source-matrix.md et docs/religion-source-audit.md."),
    ])


def religion_export_rows(construct: str | None = "all", status: str | None = "all") -> pd.DataFrame:
    """Return the exact rows displayed by the source matrix export."""
    return filtered_religion_rows(construct, status)
