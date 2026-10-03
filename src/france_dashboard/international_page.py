"""Dash layout helpers for international comparisons."""

from __future__ import annotations

import pandas as pd
from dash import dcc, html

from .countries import COUNTRY_GROUPS, display_source_entity
from .international import INTERNATIONAL_INDICATORS, INTERNATIONAL_SOURCES
from .international_view import (
    international_rows,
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
    return [key for key, indicator in INTERNATIONAL_INDICATORS.items() if key in available or indicator["area"] == "Demography"]


def international_layout(data: pd.DataFrame, panel, button_style: dict, colors: dict):
    """Build the international tab layout from the current gold snapshot."""
    indicator_ids = _available_indicators(data) or list(INTERNATIONAL_INDICATORS)
    default_indicator = indicator_ids[0]
    countries = default_country_codes(data, "all")
    options = period_options(data, default_indicator)
    selected_period = latest_period(data, default_indicator, countries)
    years = pd.to_numeric(data.get("period", pd.Series(dtype=str)), errors="coerce").dropna()
    first_year = min(2000, int(years.min())) if not years.empty else 2000
    last_year = max(2025, int(years.max())) if not years.empty else 2025
    region_options = [{"label": "Tous les pays disponibles", "value": "all"}]
    region_options.extend({"label": group, "value": group} for group in COUNTRY_GROUPS)
    return html.Div(
        [
            panel(
                [
                    html.H2("Comparaisons internationales", style={"marginTop": 0}),
                    html.P(
                        "Comparez la France avec des pays européens et asiatiques à partir de séries documentées, parfois multisources. "
                        "Chaque graphique conserve sa source, sa définition et ses limites de couverture.",
                        style={"color": colors["muted"], "maxWidth": "980px", "lineHeight": "1.55"},
                    ),
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Label("Section"),
                                    dcc.Dropdown(id="international-section", options=[{"label": "Économie, travail et éducation", "value": "existing"}, {"label": "Démographie — taux et volumes", "value": "demography"}], value="existing", clearable=False),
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
            panel([html.Label("Période des courbes et de l’export"), dcc.RangeSlider(id="international-years", min=first_year, max=last_year, value=[first_year, last_year], step=1, marks={2000: "2000", 2010: "2010", 2020: "2020", 2025: "2025"}, tooltip={"placement": "bottom", "always_visible": True})], marginTop="16px"),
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
    rows = international_rows(data, indicator_id, country_codes)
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
            ("Provenance réelle : " + "; ".join(
                f"{source_id} — {INTERNATIONAL_SOURCES.get(source_id, {}).get('publisher', source_id)}"
                for source_id in sorted(rows["source_id"].dropna().unique())
            ) + ". " if not rows.empty else "Aucune source disponible pour la sélection. ") +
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
    for source_id in sorted(rows["source_id"].dropna().unique()) if not rows.empty else []:
        source = INTERNATIONAL_SOURCES.get(source_id)
        if source:
            details.append(html.P([
                html.A(f"{source['publisher']} — {source['dataset_name']} ↗", href=source["dataset_url"],
                       target="_blank", rel="noreferrer", style={"color": colors["blue"]}),
                " — " + source["scope_note"],
            ]))
    if indicator["area"] == "Demography":
        details.append(html.P("Taux : WDI pour huit pays, source nationale pour Taiwan (ROC). Volumes : Eurostat pour six pays et source nationale TW ; Japon et Corée du Sud indisponibles. Le solde naturel exclut les migrations ; la natalité n’est pas la fécondité ; la mortalité brute n’est pas standardisée par âge."))
    return html.Div(details, style={"fontSize": "14px", "lineHeight": "1.5"})


def international_table(data: pd.DataFrame, indicator_id: str, country_codes: list[str] | None, period: str | None, format_number, colors: dict):
    """Render a latest-period comparison table."""
    period = period or latest_period(data, indicator_id, country_codes)
    rows = latest_comparison_rows(data, indicator_id, country_codes, period)
    missing = [option["label"] for option in country_options() if option["value"] in (country_codes or []) and option["value"] not in set(rows.get("geography_id", []))]
    missing_note = "Indisponible pour la période sélectionnée : " + ", ".join(missing) if missing else ""
    if rows.empty:
        return html.Div(
            html.P("Aucune année commune / observation disponible pour cette période. " + missing_note, style={"color": colors["muted"]}),
            style={"padding": "16px", "border": f"1px solid {colors['line']}", "borderRadius": "10px"},
        )
    indicator = INTERNATIONAL_INDICATORS[indicator_id]
    digits = 3 if indicator_id.endswith("rate") and indicator["area"] == "Demography" else (1 if "%" in indicator["unit"] else 0)
    header = html.Thead(html.Tr([html.Th(label, style={"textAlign": "left", "padding": "9px"}) for label in ("Pays", "Entité source", "Source", "Valeur", "Période", "Statut")]))
    body = html.Tbody(
        [
            html.Tr(
                [
                    html.Td(row["geography_name"], style={"padding": "9px"}),
                    html.Td("Taiwan (ROC)" if row["geography_id"] == "TW" else display_source_entity(row["geography_id"], row.get("source_entity", "")), style={"padding": "9px", "color": colors["muted"]}),
                    html.Td(row.get("source_id", ""), style={"padding": "9px"}),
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
            html.P(missing_note, style={"color": colors["muted"]}),
            html.Table([header, body], style={"width": "100%", "borderCollapse": "collapse", "background": colors["white"]}),
        ],
        style={"padding": "18px", "border": f"1px solid {colors['line']}", "borderRadius": "10px", "overflowX": "auto"},
    )


def section_indicator_options(section):
    """Keep existing families separate; default demography to published birth rates."""
    demographic = section == "demography"
    options = [{"label": indicator["label"] + " — " + indicator["unit"], "value": key}
               for key, indicator in INTERNATIONAL_INDICATORS.items()
               if (indicator["area"] == "Demography") == demographic]
    return options, "international_birth_rate" if demographic else options[0]["value"]
