"""Dash layout helpers for international comparisons."""

from __future__ import annotations

import json

import pandas as pd
from dash import dcc, html

from .components import graph, panel as card, source_panel
from .countries import COUNTRY_GROUPS, display_source_entity
from .figures import describe_status, unit_digits
from .international import INTERNATIONAL_INDICATORS, INTERNATIONAL_SOURCES
from .international_view import (
    international_rows,
    country_options,
    default_country_codes,
    latest_comparison_rows,
    latest_period,
    period_options,
    is_addiction_indicator,
    source_name,
    TAIWAN_SMOKING_INDICATOR,
)

COMPARABILITY_LABELS = {
    "comparable": "comparable", "limited": "comparabilité limitée", "not_comparable": "non comparable",
}


def _available_indicators(data: pd.DataFrame) -> list[str]:
    existing = [key for key, indicator in INTERNATIONAL_INDICATORS.items()
                if indicator["area"] not in {"Demography", "Addictions"}]
    if data.empty or "comparison_group" not in data:
        return existing
    available = set(data.loc[data["comparison_group"].eq("international"), "indicator_id"])
    return [key for key in existing if key in available]


def international_layout(data: pd.DataFrame, panel, colors: dict):
    """Build the international tab layout from the current gold snapshot."""
    indicator_ids = _available_indicators(data) or [option["value"] for option in section_indicator_options("existing")[0]]
    default_indicator = indicator_ids[0]
    countries = default_country_codes(data, "all")
    options = period_options(data, default_indicator)
    selected_period = latest_period(data, default_indicator, countries)
    international = data[data["comparison_group"].eq("international")] if "comparison_group" in data else data
    years = pd.to_numeric(international.get("period", pd.Series(dtype=str)), errors="coerce").dropna()
    first_year = min(2000, int(years.min())) if not years.empty else 2000
    last_year = max(2025, int(years.max())) if not years.empty else 2025
    region_options = [{"label": "Tous les pays disponibles", "value": "all", "title": "Tous les pays disponibles"}]
    region_options.extend({"label": group, "value": group, "title": group} for group in COUNTRY_GROUPS)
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
                                    dcc.Dropdown(id="international-section", options=[{"label": "Économie, travail et éducation", "value": "existing", "title": "Économie, travail et éducation"}, {"label": "Démographie — taux et volumes", "value": "demography", "title": "Démographie — taux et volumes"}, {"label": "Addictions — usages et conséquences", "value": "addiction", "title": "Addictions — usages et conséquences"}], value="existing", clearable=False),
                                    html.Label("Famille géographique"),
                                    dcc.Dropdown(id="international-region", options=region_options, value="all", clearable=False),
                                ]
                            ),
                            html.Div(
                                [
                                    html.Label("Pays"),
                                    dcc.Dropdown(
                                        id="international-countries",
                                        placeholder="Choisir",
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
                                            {"label": INTERNATIONAL_INDICATORS[indicator_id]["label"], "value": indicator_id, "title": INTERNATIONAL_INDICATORS[indicator_id]["label"]}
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
                                        placeholder="Choisir",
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
            panel([html.Label("Période des courbes et de l’export"), dcc.RangeSlider(id="international-years", min=first_year, max=last_year, value=[first_year, last_year], step=1, marks={year: str(year) for year in range(1920, 2061, 20) if first_year <= year <= last_year}, tooltip={"placement": "bottom", "always_visible": True})], marginTop="16px"),
            panel(graph("international-chart"), marginTop="16px"),
            html.Div(id="international-table", style={"marginTop": "16px"}),
            source_panel(
                html.Div(id="international-source-note"),
                ("Télécharger les données internationales (CSV)", "international-download-button", "international-download"),
            ),
            dcc.Store(id="international-country-selection", data={"section": "existing"}),
        ]
    )


def international_source_note(data: pd.DataFrame, indicator_id: str, country_codes: list[str] | None, colors: dict):
    """Render source and comparability notes for the current selection."""
    indicator = INTERNATIONAL_INDICATORS[indicator_id]
    rows = international_rows(data, indicator_id, country_codes)
    periods = sorted(rows["period"].astype(str).unique()) if not rows.empty else []
    statuses = sorted({describe_status(status) for status in rows["status"]} - {""}) if not rows.empty else []
    details = [
        html.P(indicator["definition"], style={"margin": "0 0 6px"}),
        html.P(
            f"Unité : {indicator.get('display_unit', indicator['unit'])}. Dénominateur : {indicator['denominator']}. "
            f"Fréquence : { ('années de référence sélectionnées, sans interpolation' if indicator.get('reference_type') == 'modelled cause-specific crude mortality rate' else {'annual': 'annuelle', 'irregular': 'points irréguliers / enquêtes, sans interpolation', 'assessment_cycle': 'cycle d’évaluation'}.get(indicator['frequency'], indicator['frequency'])) }.",
            style={"margin": "0 0 6px", "color": colors["muted"]},
        ),
        html.P(indicator["coverage_note"], style={"margin": "0 0 6px", "color": colors["muted"]}),
        html.P(
            ("Provenance réelle : " + " ; ".join(
                f"{source_name(source_id)} ({source_id})"
                for source_id in sorted(rows["source_id"].dropna().unique())
            ) + ". " if not rows.empty else "Aucune source disponible pour la sélection. ") +
            f"Périodes disponibles pour la sélection : {', '.join(periods[-5:]) if periods else 'aucune'}.",
            style={"margin": "0 0 6px", "color": colors["muted"], "fontSize": "13px"},
        ),
    ]
    if statuses:
        details.append(
            html.P(
                "Statuts présents : " + " ; ".join(statuses) + ".",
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
    if is_addiction_indicator(indicator_id):
        details.extend([
            html.H3("Addictions — usages et conséquences"),
            html.P("La consommation n’est pas la dépendance : ces indicateurs ne mesurent ni les diagnostics de dépendance ni l’ensemble des conséquences sanitaires. Les projections sont exclues."),
            html.P("WHO : tabac fumé actuel, 15+, estimations modélisées standardisées par âge ; ce ne sont pas des observations directes d’enquête. Alcool : litres d’alcool pur enregistrés par adulte de 15+, série annuelle ; l’alcool non enregistré est exclu."),
            html.P("Taiwan (ROC) est indisponible dans ces séries WHO. HPA : cigarettes actuelles, enquête nationale ajustée, 18+ ; contexte séparé non comparable, jamais superposé à la définition WHO 15+."),
            html.P("Eurostat : taux standardisé de décès enregistrés pour dépendance aux drogues/toxicomanie (ICD-10 F11–F16, F18–F19), cohorte européenne limitée. Ce n’est pas le taux de tous les décès induits par les drogues ni une mesure de prévalence ; les drapeaux de définition source sont conservés."),
            html.P("OMS — estimations GHE : taux brut modélisé de décès attribués aux troubles liés à l’usage d’alcool (cause 860) ou de drogues (cause 870), années de référence discontinues. Ce ne sont ni la prévalence des troubles, ni la consommation, ni le taux standardisé Eurostat, ni le décompte direct des décès induits par les drogues ; Taiwan (ROC) est hors du fichier source."),
            html.P(f"Population : {indicator.get('population_group', indicator['denominator'])}. "
                   f"Référence : {indicator.get('reference_type', 'voir les statuts source')}. "
                   f"Mesure : {indicator.get('measure_type', indicator['definition'])}."),
        ])
        if indicator_id == TAIWAN_SMOKING_INDICATOR:
            details.append(html.P("Attention : graphique et valeurs limités à Taiwan (ROC), contexte national non comparable aux autres pays."))
        details.append(_addiction_provenance(rows))
        details.append(addiction_availability_matrix(data, colors))
    if indicator["area"] == "Demography":
        details.append(html.P("Taux : WDI pour huit pays, source nationale pour Taiwan (ROC). Volumes : Eurostat pour six pays et source nationale TW ; Japon et Corée du Sud indisponibles. Le solde naturel exclut les migrations ; la natalité n’est pas la fécondité ; la mortalité brute n’est pas standardisée par âge."))
    return html.Div(details, style={"fontSize": "14px", "lineHeight": "1.5"})


def _bounded_provenance(value, limit=600):
    if value is None or pd.isna(value) or not str(value).strip():
        return "Non fourni"
    text = str(value).strip()
    return text if len(text) <= limit else text[:limit] + "… (voir CSV)"


def _source_comment(note):
    """Read the comment object embedded between source qualifiers and lineage JSON."""
    if note is None or pd.isna(note):
        return "Non fourni"
    text = str(note).strip()
    start = text.find("{")
    if start == -1:
        return _bounded_provenance(text)
    try:
        document, _ = json.JSONDecoder().raw_decode(text[start:])
    except json.JSONDecodeError:
        return _bounded_provenance(text)
    parts = [_bounded_provenance(text[:start])] if text[:start].strip() else []
    if isinstance(document, dict):
        for key, label in (("Comments", "Commentaire source"), ("comments", "Commentaire source"),
                           ("source_specific_qualifier", "Qualification source"), ("source_qualifier", "Qualification source"),
                           ("Date", "Mise à jour API (pas une date de publication)")):
            if isinstance(document.get(key), str) and document[key].strip():
                parts.append(label + " : " + _bounded_provenance(document[key]))
    return " · ".join(parts) if parts else "Non fourni"


def _addiction_provenance(rows):
    """Bound rendered provenance by countries, not observations; retain full CSV notes."""
    latest = rows.sort_values("_year").drop_duplicates("geography_id", keep="last") if not rows.empty else rows
    header = html.Thead(html.Tr([html.Th(label, style={"textAlign": "left", "padding": "9px"})
                                for label in ("Pays", "Dernière période", "Source", "Version / extraction source", "Récupéré le", "Commentaires / limites source")]))
    body = []
    for _, row in latest.iterrows():
        values = [row["geography_name"], str(row["period"]), _bounded_provenance(row.get("source_id")),
                  _bounded_provenance(row.get("source_release")), _bounded_provenance(row.get("retrieved_at")),
                  _source_comment(row.get("notes"))]
        body.append(html.Tr([html.Td(value, style={"padding": "9px", "verticalAlign": "top"}) for value in values]))
    return html.Details([
        html.Summary(f"Provenance et commentaires — dernière observation utilisable par pays ({len(latest)})"),
        html.P("Affichage limité à la dernière observation utilisable de chaque pays dans la plage sélectionnée. Ces périodes peuvent différer : ce n’est pas une comparaison à année commune. Le CSV conserve la provenance complète de chaque observation, les commentaires non abrégés et le manifeste source."),
        html.Table([header, html.Tbody(body)], style={"width": "100%", "borderCollapse": "collapse"}),
    ], open=False, style={"overflowX": "auto", "marginTop": "12px"})


def international_table(data: pd.DataFrame, indicator_id: str, country_codes: list[str] | None, period: str | None, format_number, colors: dict):
    """Render a latest-period comparison table."""
    period = period or latest_period(data, indicator_id, country_codes)
    rows = latest_comparison_rows(data, indicator_id, country_codes, period)
    missing = [option["label"] for option in country_options() if option["value"] in (country_codes or []) and option["value"] not in set(rows.get("geography_id", []))]
    missing_note = "Indisponible pour la période sélectionnée : " + ", ".join(missing) if missing else ""
    if is_addiction_indicator(indicator_id):
        return _addiction_table(rows, indicator_id, country_codes, period, format_number, colors)
    if rows.empty:
        return card(
            html.P("Aucune année commune / observation disponible pour cette période. " + missing_note, style={"color": colors["muted"]}),
        )
    indicator = INTERNATIONAL_INDICATORS[indicator_id]
    digits = unit_digits(indicator["unit"])
    header = html.Thead(html.Tr([html.Th(label, style={"textAlign": "left", "padding": "9px"}) for label in ("Pays", "Entité source", "Source", "Valeur", "Période", "Statut")]))
    body = html.Tbody(
        [
            html.Tr(
                [
                    html.Td(row["geography_name"], style={"padding": "9px"}),
                    html.Td("Taiwan (ROC)" if row["geography_id"] == "TW" else display_source_entity(row["geography_id"], row.get("source_entity", "")), style={"padding": "9px", "color": colors["muted"]}),
                    html.Td(source_name(row.get("source_id", "")), title=row.get("source_id", ""), style={"padding": "9px"}),
                    html.Td(f"{format_number(row['value'], digits)} {indicator.get('display_unit', indicator['unit'])}", style={"padding": "9px"}),
                    html.Td(str(row["period"]), style={"padding": "9px"}),
                    html.Td(describe_status(row.get("status", "")), style={"padding": "9px", "color": colors["muted"]}),
                ],
                style={"borderTop": f"1px solid {colors['line']}"},
            )
            for _, row in rows.iterrows()
        ]
    )
    return card(
        [
            html.H3(f"Comparaison — {period or 'dernier millésime disponible'}", style={"marginTop": 0}),
            html.P(missing_note, style={"color": colors["muted"]}),
            html.Table([header, body], style={"width": "100%", "borderCollapse": "collapse", "background": colors["white"]}),
        ],
        overflowX="auto",
    )


def section_indicator_options(section):
    """Route each family separately, independently of snapshot availability."""
    area = {"demography": "Demography", "addiction": "Addictions"}.get(section)
    options = [{"label": indicator["label"], "value": key, "title": indicator["label"]}
               for key, indicator in INTERNATIONAL_INDICATORS.items()
               if (indicator["area"] == area if area else indicator["area"] not in {"Demography", "Addictions"})]
    default = {"demography": "international_birth_rate", "addiction": "addiction_current_smoking_share"}.get(section)
    return options, default or options[0]["value"]


def addiction_availability_matrix(data: pd.DataFrame, colors: dict):
    """Show actual usable gold coverage for all countries and addiction profiles."""
    indicators = [(key, indicator) for key, indicator in INTERNATIONAL_INDICATORS.items()
                  if is_addiction_indicator(key)]
    coverage = {key: international_rows(data, key) for key, _ in indicators}
    header = html.Thead(html.Tr([html.Th("Pays")] + [
        html.Th(f"{indicator['label']} — {indicator.get('display_unit', indicator['unit'])} — "
                + ("18+ national" if key == TAIWAN_SMOKING_INDICATOR
                   else indicator.get("cohort_label", "WHO 15+") if "geographies" in indicator
                   else "WHO 15+"))
        for key, indicator in indicators
    ]))
    body = []
    for option in country_options():
        cells = [html.Td(option["label"], style={"padding": "9px"})]
        for key, indicator in indicators:
            rows = coverage[key]
            country = rows[rows["geography_id"].eq(option["value"])] if not rows.empty else rows
            if country.empty:
                label = "Indisponible — aucune observation utilisable dans les données affichées"
                if key == TAIWAN_SMOKING_INDICATOR and option["value"] != "TW":
                    label = "Indisponible — hors contexte national Taiwan (ROC), 18+"
                elif "geographies" in indicator and option["value"] not in indicator["geographies"]:
                    label = "Indisponible — " + indicator.get("cohort_outside_note", "hors cohorte sélectionnée")
                elif key != TAIWAN_SMOKING_INDICATOR and option["value"] == "TW":
                    label = "Indisponible — Taiwan (ROC) hors WHO pour ces séries"
            else:
                first, last = int(country["_year"].min()), int(country["_year"].max())
                span = str(first) if first == last else f"{first}–{last}"
                frequency = (
                    "années de référence sélectionnées, non annuelles"
                    if indicator.get("reference_type") == "modelled cause-specific crude mortality rate"
                    else "annuelle, lacunes possibles" if indicator["frequency"] == "annual"
                    else "points irréguliers / enquête"
                )
                limitation = (
                    "national 18+, non comparable" if key == TAIWAN_SMOKING_INDICATOR
                    else indicator.get("cohort_label", "selected-country cohort") + "; see source definition" if "geographies" in indicator
                    else "WHO 15+"
                )
                label = f"Disponible : {span} · {country['period'].nunique()} périodes · {frequency} · {limitation}"
            cells.append(html.Td(label, style={"padding": "9px", "color": colors["muted"]}))
        body.append(html.Tr(cells, style={"borderTop": f"1px solid {colors['line']}"}))
    return html.Div([
        html.H3("Disponibilité par pays et par indicateur"),
        html.P("Couverture réelle dans la plage d’années affichée, valeurs finies hors projections. Une disponibilité ne garantit pas une année commune ; aucune valeur antérieure n’est reportée."),
        html.Table([header, html.Tbody(body)], style={"width": "100%", "borderCollapse": "collapse"}),
    ], style={"overflowX": "auto"})


def _addiction_value(row, indicator, digits, format_number):
    if row is None:
        return "Indisponible"
    return f"{format_number(row['value'], digits)} {indicator.get('display_unit', indicator['unit'])}"


def _addiction_interval(row, digits, format_number):
    if row is None:
        return "Indisponible"
    lower, upper = row.get("value_lower"), row.get("value_upper")
    if pd.isna(lower) or pd.isna(upper) or not lower <= row["value"] <= upper:
        return "Non fourni"
    return f"[{format_number(lower, digits)} ; {format_number(upper, digits)}]"


def _addiction_table(rows, indicator_id, country_codes, period, format_number, colors):
    """Keep every selected country visible, including incompatible/missing profiles."""
    indicator = INTERNATIONAL_INDICATORS[indicator_id]
    digits = unit_digits(indicator["unit"])
    countries = [option for option in country_options() if country_codes is None or option["value"] in country_codes]
    available = {row["geography_id"]: row for _, row in rows.iterrows()}
    header = html.Thead(html.Tr([html.Th(label, style={"textAlign": "left", "padding": "9px"})
                                for label in ("Pays", "Entité source", "Source", "Valeur", "Intervalle source", "Période", "Statut / comparabilité")]))
    body = []
    for option in countries:
        row = available.get(option["value"])
        status = "Indisponible pour la période sélectionnée" if period else "Indisponible — aucune année commune"
        if row is not None:
            comparability = row.get("comparability", indicator["comparability"])
            status = f"{describe_status(row.get('status', ''))} / {COMPARABILITY_LABELS.get(comparability, comparability)}"
        elif indicator_id == TAIWAN_SMOKING_INDICATOR and option["value"] != "TW":
            status += " — hors contexte national Taiwan (ROC), non comparable"
        elif indicator_id != TAIWAN_SMOKING_INDICATOR and option["value"] == "TW":
            status += " — hors WHO"
        values = [option["label"], display_source_entity(option["value"], row.get("source_entity", "") if row is not None else ""),
                  source_name(row.get("source_id", "")) if row is not None else "Indisponible",
                  _addiction_value(row, indicator, digits, format_number),
                  _addiction_interval(row, digits, format_number), str(period) if period else "—", status]
        body.append(html.Tr([html.Td(value, style={"padding": "9px"}) for value in values],
                            style={"borderTop": f"1px solid {colors['line']}"}))
    details = [html.H3(f"Comparaison — {period or 'aucune année commune'}", style={"marginTop": 0})]
    if period is None or rows.empty:
        details.append(html.P("Aucune année commune / observation disponible pour cette période. Choisissez une période explicite ; aucune dernière valeur n’est reportée.", style={"color": colors["muted"]}))
    if not countries:
        details.append(html.P("Aucun pays sélectionné."))
    if indicator_id == TAIWAN_SMOKING_INDICATOR:
        details.append(html.P("Contexte national Taiwan (ROC), 18+ : non comparable aux séries WHO 15+."))
    if country_codes is not None and "FR" in country_codes:
        details.extend([html.H3("Focus France — même jeu de données et même période"),
                        html.P(_addiction_value(available.get("FR"), indicator, digits, format_number))])
    details.append(html.Table([header, html.Tbody(body)], style={"width": "100%", "borderCollapse": "collapse", "background": colors["white"]}))
    return card(details, overflowX="auto")
