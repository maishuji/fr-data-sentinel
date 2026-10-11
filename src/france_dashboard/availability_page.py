"""Dash components for the reviewed data-availability comparison."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
from dash import dcc, html

from .availability import (
    ASIAN_AVAILABILITY_REVIEWED_AT,
    AVAILABILITY_AREAS,
    AVAILABILITY_DIMENSIONS,
    AVAILABILITY_REVIEWED_AT,
    AVAILABILITY_SOURCES,
    AVAILABILITY_STATUSES,
    availability_area_options,
    availability_country_options,
    availability_dimension_options,
    availability_rows,
    availability_status_counts,
    default_availability_country_codes,
)


def availability_layout(panel, button_style: dict, colors: dict):
    """Build the static layout for the availability tab."""
    region_options = [
        {"label": "Tous les pays du catalogue", "value": "all", "title": "Tous les pays du catalogue"},
        {"label": "Europe — pays examinés", "value": "Europe", "title": "Europe — pays examinés"},
        {"label": "Asie — revue partielle", "value": "Asia", "title": "Asie — revue partielle"},
    ]
    return html.Div(
        [
            panel(
                [
                    html.H2("Disponibilité des données par pays", style={"marginTop": 0}),
                    html.P(
                        "Cette vue compare les sorties statistiques publiques disponibles, pas les taux de délinquance. "
                        "Elle rend visible la différence entre nationalité, pays de naissance, génération et appariement individuel.",
                        style={"color": colors["muted"], "maxWidth": "980px", "lineHeight": "1.55"},
                    ),
                    html.P(
                        f"Revue des sources européennes : {AVAILABILITY_REVIEWED_AT}. « Non identifié publiquement » signifie qu’aucun output officiel n’a été trouvé dans la revue actuelle; cela ne prouve pas que l’information n’est jamais collectée.",
                        style={"color": colors["muted"], "fontSize": "13px", "maxWidth": "980px", "lineHeight": "1.5"},
                    ),
                    html.P(
                        f"Revue partielle des sources asiatiques : {ASIAN_AVAILABILITY_REVIEWED_AT}. Taiwan (ROC), le Japon, la Corée du Sud et la Chine ont quelques publications ou proxys documentés ; les autres dimensions restent « Non examiné », sans présumer de leur indisponibilité. Les définitions nationales et les dénominateurs limitent la comparaison.",
                        style={"color": colors["muted"], "fontSize": "13px", "maxWidth": "980px", "lineHeight": "1.5"},
                    ),
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Label("Périmètre géographique"),
                                    dcc.Dropdown(id="availability-region", options=region_options, value="all", clearable=False),
                                ]
                            ),
                            html.Div(
                                [
                                    html.Label("Pays"),
                                    dcc.Dropdown(
                                        id="availability-countries",
                                        options=availability_country_options("all"),
                                        value=default_availability_country_codes("all"),
                                        multi=True,
                                        clearable=False,
                                    ),
                                ]
                            ),
                            html.Div(
                                [
                                    html.Label("Famille de KPI"),
                                    dcc.Dropdown(
                                        id="availability-area",
                                        options=availability_area_options(),
                                        value="crime_and_linkage",
                                        clearable=False,
                                    ),
                                ]
                            ),
                            html.Div(
                                [
                                    html.Label("Focus détaillé"),
                                    dcc.Dropdown(
                                        id="availability-focus",
                                        options=availability_dimension_options("crime_and_linkage"),
                                        value="crime_migration_background",
                                        clearable=False,
                                    ),
                                ]
                            ),
                        ],
                        style={"display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(230px, 1fr))", "gap": "14px"},
                    ),
                ]
            ),
            html.Div(id="availability-summary", style={"display": "flex", "gap": "12px", "flexWrap": "wrap", "marginTop": "16px"}),
            panel(dcc.Graph(id="availability-chart", config={"displaylogo": False}), marginTop="16px"),
            html.Div(id="availability-matrix", style={"marginTop": "16px"}),
            html.Div(id="availability-details", style={"marginTop": "16px"}),
            html.Div(
                [
                    html.H3("Légende", style={"margin": "0 0 10px"}),
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Span(
                                        status["label"],
                                        style={
                                            "display": "inline-block",
                                            "padding": "5px 8px",
                                            "borderRadius": "999px",
                                            "background": status["background"],
                                            "color": status["color"],
                                            "fontWeight": 700,
                                            "fontSize": "12px",
                                        },
                                    ),
                                    html.Span(f" — {status['description']}", style={"color": colors["muted"], "fontSize": "13px"}),
                                ],
                                style={"marginBottom": "7px"},
                            )
                            for status in AVAILABILITY_STATUSES.values()
                        ]
                    ),
                ],
                style={
                    "background": colors["white"],
                    "border": f"1px solid {colors['line']}",
                    "borderRadius": "12px",
                    "padding": "18px",
                    "marginTop": "16px",
                },
            ),
            html.Button("Télécharger l’inventaire de disponibilité CSV", id="availability-download-button", n_clicks=0, style=button_style),
            dcc.Download(id="availability-download"),
        ]
    )


def build_availability_figure(country_codes, colors: dict, area_id: str | None = None):
    """Build a stacked count chart without implying a quality score."""
    counts = availability_status_counts(country_codes, area_id=area_id)
    area_label = AVAILABILITY_AREAS.get(area_id, {}).get("label") if area_id else None
    if counts.empty:
        figure = px.bar(title="Aucun pays sélectionné")
    else:
        status_order = list(AVAILABILITY_STATUSES)
        counts["status_label"] = pd.Categorical(
            counts["status_label"],
            categories=[AVAILABILITY_STATUSES[status]["label"] for status in status_order],
            ordered=True,
        )
        figure = px.bar(
            counts,
            x="country_name",
            y="count",
            color="status_label",
            category_orders={"status_label": [AVAILABILITY_STATUSES[status]["label"] for status in status_order]},
            title=f"Surface statistique publique par pays — {area_label or 'toutes les familles'}",
            labels={"country_name": "Pays", "count": "Nombre de dimensions", "status_label": "Statut"},
            color_discrete_map={
                AVAILABILITY_STATUSES[status]["label"]: AVAILABILITY_STATUSES[status]["color"]
                for status in status_order
            },
        )
        figure.update_layout(barmode="stack")
    figure.update_layout(font={"color": colors["ink"]})
    figure.update_yaxes(dtick=1, rangemode="tozero")
    figure.update_xaxes(categoryorder="array", categoryarray=[option["label"] for option in availability_country_options("all")])
    return figure


def _status_badge(status: str):
    definition = AVAILABILITY_STATUSES[status]
    return html.Span(
        definition["label"],
        style={
            "display": "inline-block",
            "padding": "5px 8px",
            "borderRadius": "999px",
            "background": definition["background"],
            "color": definition["color"],
            "fontWeight": 700,
            "fontSize": "12px",
            "whiteSpace": "nowrap",
        },
    )


def render_availability_summary(country_codes, focus: str, colors: dict):
    rows = availability_rows(country_codes, focus)
    if rows.empty:
        return html.Div()
    public_count = int(rows["status"].isin({"public", "public_limited"}).sum())
    reviewed_count = int(rows["status"].ne("not_reviewed").sum())
    not_reviewed_count = int(rows["status"].eq("not_reviewed").sum())
    france = rows[rows["country_code"].eq("FR")]
    france_status = france.iloc[0]["status"] if not france.empty else None
    cards = [
        ("Pays sélectionnés", str(rows["country_code"].nunique())),
        ("Publié ou limité", f"{public_count}/{reviewed_count}"),
        ("Non examinés", str(not_reviewed_count)),
    ]
    if france_status:
        cards.append(("France", AVAILABILITY_STATUSES[france_status]["label"]))
    return html.Div(
        [
            html.Div(
                [
                    html.Div(label, style={"fontSize": "12px", "color": colors["muted"]}),
                    html.Div(value, style={"fontSize": "22px", "fontWeight": 700, "marginTop": "6px"}),
                ],
                style={
                    "background": colors["white"],
                    "border": f"1px solid {colors['line']}",
                    "borderRadius": "10px",
                    "padding": "14px 16px",
                    "minWidth": "150px",
                },
            )
            for label, value in cards
        ]
    )


def render_availability_matrix(country_codes, colors: dict, area_id: str | None = None):
    rows = availability_rows(country_codes, area_id=area_id)
    if rows.empty:
        return html.Div("Aucun pays sélectionné.", style={"color": colors["muted"]})
    pivot = rows.pivot(index="country_code", columns="dimension_id", values="status")
    dimension_ids = [dimension_id for dimension_id in AVAILABILITY_DIMENSIONS if dimension_id in pivot.columns]
    country_names = {row["country_code"]: row["country_name"] for _, row in rows.drop_duplicates("country_code").iterrows()}
    header = html.Thead(
        html.Tr(
            [
                html.Th("Pays", style={"textAlign": "left", "padding": "10px", "minWidth": "130px"}),
                *[
                    html.Th(
                        AVAILABILITY_DIMENSIONS[dimension_id]["short_label"],
                        style={"textAlign": "left", "padding": "10px", "minWidth": "135px"},
                    )
                    for dimension_id in dimension_ids
                ],
            ]
        )
    )
    body = html.Tbody(
        [
            html.Tr(
                [
                    html.Td(country_names[country_code], style={"padding": "10px", "fontWeight": 700}),
                    *[
                        html.Td(_status_badge(pivot.loc[country_code, dimension_id]), style={"padding": "10px", "verticalAlign": "top"})
                        for dimension_id in dimension_ids
                    ],
                ],
                style={"borderTop": f"1px solid {colors['line']}"},
            )
            for country_code in pivot.index
        ]
    )
    return html.Div(
        [
            html.H3(
                f"Matrice de disponibilité — {AVAILABILITY_AREAS[area_id]['label']}" if area_id else "Matrice de disponibilité",
                style={"marginTop": 0},
            ),
            html.P(
                "Les couleurs indiquent la nature de la sortie publique, pas un niveau de criminalité ni une note de performance.",
                style={"color": colors["muted"], "fontSize": "13px"},
            ),
            html.Table([header, body], style={"width": "100%", "borderCollapse": "collapse", "background": colors["white"]}),
        ],
        style={"padding": "18px", "border": f"1px solid {colors['line']}", "borderRadius": "10px", "overflowX": "auto"},
    )


def render_availability_details(country_codes, focus: str, colors: dict):
    rows = availability_rows(country_codes, focus)
    dimension = AVAILABILITY_DIMENSIONS[focus]
    if rows.empty:
        return html.Div("Aucun pays sélectionné.", style={"color": colors["muted"]})
    body_rows = []
    for _, row in rows.iterrows():
        source_links = []
        for source_id in filter(None, str(row["source_ids"]).split(";")):
            source = AVAILABILITY_SOURCES[source_id]
            source_links.append(
                html.A(
                    source["label"],
                    href=source["url"],
                    target="_blank",
                    rel="noreferrer",
                    style={"color": colors["blue"], "display": "block", "marginBottom": "4px"},
                )
            )
        if not source_links:
            source_links.append("Aucune source retenue : revue à poursuivre.")
        body_rows.append(
            html.Tr(
                [
                    html.Td(row["country_name"], style={"padding": "10px", "fontWeight": 700}),
                    html.Td(_status_badge(row["status"]), style={"padding": "10px", "verticalAlign": "top"}),
                    html.Td(row["detail"], style={"padding": "10px", "lineHeight": "1.45", "minWidth": "300px"}),
                    html.Td(source_links, style={"padding": "10px", "fontSize": "12px", "minWidth": "200px"}),
                ],
                style={"borderTop": f"1px solid {colors['line']}"},
            )
        )
    return html.Div(
        [
            html.H3(dimension["label"], style={"marginTop": 0}),
            html.P(dimension["description"], style={"color": colors["muted"], "fontSize": "13px"}),
            html.Table(
                [
                    html.Thead(html.Tr([html.Th(label, style={"textAlign": "left", "padding": "10px"}) for label in ("Pays", "Statut", "Ce que la revue a trouvé", "Sources")])),
                    html.Tbody(body_rows),
                ],
                style={"width": "100%", "borderCollapse": "collapse", "background": colors["white"]},
            ),
        ],
        style={"padding": "18px", "border": f"1px solid {colors['line']}", "borderRadius": "10px", "overflowX": "auto"},
    )
