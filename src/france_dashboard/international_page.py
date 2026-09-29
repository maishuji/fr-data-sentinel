"""Dash layout helpers for international comparisons."""

from __future__ import annotations

import pandas as pd
from dash import dcc, html

from .countries import COUNTRY_GROUPS, display_source_entity
from .international import INTERNATIONAL_INDICATORS, INTERNATIONAL_SOURCES
from .international_view import (
    country_options,
    default_country_codes,
    latest_comparison_rows,
    latest_period,
    period_options,
)


def _available_indicators(data: pd.DataFrame) -> list[str]:
    if data.empty or "comparison_group" not in data:
        return list(INTERNATIONAL_INDICATORS)
    available = set(data.loc[data["comparison_group"].eq("international"), "indicator_id"])
    return [indicator_id for indicator_id in INTERNATIONAL_INDICATORS if indicator_id in available]


def international_layout(data: pd.DataFrame, panel, button_style: dict, colors: dict):
    """Build the international tab layout from the current gold snapshot."""
    indicator_ids = _available_indicators(data) or list(INTERNATIONAL_INDICATORS)
    default_indicator = indicator_ids[0]
    countries = default_country_codes(data, "all")
    options = period_options(data, default_indicator)
    selected_period = latest_period(data, default_indicator)
    region_options = [{"label": "Tous les pays disponibles", "value": "all"}]
    region_options.extend({"label": group, "value": group} for group in COUNTRY_GROUPS)
    return html.Div(
        [
            panel(
                [
                    html.H2("Comparaisons internationales", style={"marginTop": 0}),
                    html.P(
                        "Comparez la France avec des pays européens et asiatiques à partir de séries harmonisées. "
                        "Chaque graphique conserve sa source, sa définition et ses limites de couverture.",
                        style={"color": colors["muted"], "maxWidth": "980px", "lineHeight": "1.55"},
                    ),
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Label("Famille géographique"),
                                    dcc.Dropdown(id="international-region", options=region_options, value="all", clearable=False),
                                ]
                            ),
                            html.Div(
                                [
                                    html.Label("Pays"),
                                    dcc.Dropdown(
                                        id="international-countries",
                                        options=country_options("all"),
                                        value=countries,
                                        multi=True,
                                        clearable=False,
                                    ),
                                ]
                            ),
                            html.Div(
                                [
                                    html.Label("Indicateur"),
                                    dcc.Dropdown(
                                        id="international-indicator",
                                        options=[
                                            {"label": INTERNATIONAL_INDICATORS[indicator_id]["label"], "value": indicator_id}
                                            for indicator_id in indicator_ids
                                        ],
                                        value=default_indicator,
                                        clearable=False,
                                    ),
                                ]
                            ),
                            html.Div(
                                [
                                    html.Label("Période affichée dans le tableau"),
                                    dcc.Dropdown(
                                        id="international-period",
                                        options=options,
                                        value=selected_period,
                                        clearable=False,
                                    ),
                                ]
                            ),
                        ],
                        style={"display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(220px, 1fr))", "gap": "14px"},
                    ),
                ]
            ),
            panel(dcc.Graph(id="international-chart", config={"displaylogo": False}), marginTop="16px"),
            html.Div(id="international-table", style={"marginTop": "16px"}),
            html.Div(id="international-source-note", style={"marginTop": "14px"}),
            html.Button("Télécharger les données internationales CSV", id="international-download-button", n_clicks=0, style=button_style),
            dcc.Download(id="international-download"),
        ]
    )


def international_source_note(data: pd.DataFrame, indicator_id: str, country_codes: list[str] | None, colors: dict):
    """Render source and comparability notes for the current selection."""
    indicator = INTERNATIONAL_INDICATORS[indicator_id]
    source = INTERNATIONAL_SOURCES[indicator["source_id"]]
    rows = data[
        data["indicator_id"].eq(indicator_id)
        & data.get("comparison_group", pd.Series(index=data.index)).eq("international")
    ].copy() if not data.empty else data
    if country_codes and not rows.empty:
        rows = rows[rows["geography_id"].isin(country_codes)]
    periods = sorted(rows["period"].astype(str).unique()) if not rows.empty else []
    statuses = sorted(rows["status"].astype(str).unique()) if not rows.empty else []
    details = [
        html.P(indicator["definition"], style={"margin": "0 0 6px"}),
        html.P(
            f"Unité : {indicator['unit']}. Dénominateur : {indicator['denominator']}. "
            f"Fréquence : {'annuelle' if indicator['frequency'] == 'annual' else 'cycle d’évaluation'}.",
            style={"margin": "0 0 6px", "color": colors["muted"]},
        ),
        html.P(indicator["coverage_note"], style={"margin": "0 0 6px", "color": colors["muted"]}),
        html.P(
            f"Source : {source['publisher']} — {source['dataset_name']}. "
            f"Périodes disponibles pour la sélection : {', '.join(periods[-5:]) if periods else 'aucune'}.",
            style={"margin": "0 0 6px", "color": colors["muted"], "fontSize": "13px"},
        ),
    ]
    if statuses:
        details.append(
            html.P(
                "Statuts présents : " + "; ".join(statuses) + ".",
                style={"margin": "0 0 8px", "color": colors["muted"], "fontSize": "13px"},
            )
        )
    details.append(
        html.A(
            "Ouvrir la source officielle ↗",
            href=source["dataset_url"],
            target="_blank",
            rel="noreferrer",
            style={"color": colors["blue"], "fontWeight": 600},
        )
    )
    return html.Div(details, style={"fontSize": "14px", "lineHeight": "1.5"})


def international_table(data: pd.DataFrame, indicator_id: str, country_codes: list[str] | None, period: str | None, format_number, colors: dict):
    """Render a latest-period comparison table."""
    rows = latest_comparison_rows(data, indicator_id, country_codes, period)
    if rows.empty:
        return html.Div(
            html.P("Aucune observation disponible pour cette période.", style={"color": colors["muted"]}),
            style={"padding": "16px", "border": f"1px solid {colors['line']}", "borderRadius": "10px"},
        )
    indicator = INTERNATIONAL_INDICATORS[indicator_id]
    digits = 1 if "%" in indicator["unit"] else 0
    header = html.Thead(html.Tr([html.Th(label, style={"textAlign": "left", "padding": "9px"}) for label in ("Pays", "Entité source", "Valeur", "Période", "Statut")]))
    body = html.Tbody(
        [
            html.Tr(
                [
                    html.Td(row["geography_name"], style={"padding": "9px"}),
                    html.Td(display_source_entity(row["geography_id"], row.get("source_entity", "")), style={"padding": "9px", "color": colors["muted"]}),
                    html.Td(f"{format_number(row['value'], digits)} {indicator['unit']}", style={"padding": "9px"}),
                    html.Td(str(row["period"]), style={"padding": "9px"}),
                    html.Td(str(row.get("status", "")), style={"padding": "9px", "color": colors["muted"]}),
                ],
                style={"borderTop": f"1px solid {colors['line']}"},
            )
            for _, row in rows.iterrows()
        ]
    )
    return html.Div(
        [
            html.H3(f"Comparaison au {period or 'dernier millésime disponible'}", style={"marginTop": 0}),
            html.Table([header, body], style={"width": "100%", "borderCollapse": "collapse", "background": colors["white"]}),
        ],
        style={"padding": "18px", "border": f"1px solid {colors['line']}", "borderRadius": "10px", "overflowX": "auto"},
    )
