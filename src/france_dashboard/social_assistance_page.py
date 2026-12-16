"""Dash components for audited France-wide RSA indicators."""

from __future__ import annotations

import re

import pandas as pd
import plotly.graph_objects as go
from dash import dcc, html
from plotly.subplots import make_subplots

from .components import EMPTY_MESSAGE, graph, source_panel
from .figures import (
    COLORWAY, DASHES, NARROW_SPACE, PATTERN_STYLE, PATTERNS, SYMBOLS, add_line, add_top_space, base_figure, empty_figure, format_number,
    french_date, hover_template, number_token, status_lines, year_axis,
)

RSA_SHARE_INDICATOR = "rsa_covered_population_share"
RSA_COUNT_INDICATOR = "rsa_covered_population_count"
RSA_PROFILE_INDICATOR = "rsa_recipient_profile_share"
RSA_PRESENCE_INDICATOR = "rsa_minima_presence_years_10y_mean"
RSA_SENIORITY_INDICATOR = "rsa_minima_continuous_seniority_10y_mean"
RSA_EXIT_INDICATOR = "rsa_exit_share_1y"
RSA_TRAJECTORY_INDICATORS = (
    RSA_PRESENCE_INDICATOR,
    RSA_SENIORITY_INDICATOR,
    RSA_EXIT_INDICATOR,
)
RSA_PROFILE_DIMENSIONS = {
    "sex": "Sexe",
    "sex_and_family_configuration": "Sexe et configuration familiale",
}


def _indicator_rows(data: pd.DataFrame, indicator_id: str) -> pd.DataFrame:
    if data.empty or "indicator_id" not in data:
        return pd.DataFrame()
    rows = data[data["indicator_id"].eq(indicator_id)].copy()
    if "geography_id" in rows:
        rows = rows[rows["geography_id"].eq("FR")]
    return rows


def build_rsa_covered_figure(data: pd.DataFrame, indicators: dict, colors: dict):
    """Plot the post-break count of people covered by RSA beneficiary households."""
    del colors
    rows = _indicator_rows(data, RSA_COUNT_INDICATOR)
    title = indicators[RSA_COUNT_INDICATOR]["label"]
    if rows.empty:
        return empty_figure(title, EMPTY_MESSAGE)
    rows["_year"] = pd.to_numeric(rows["period"], errors="raise")
    rows = rows.sort_values("_year")
    figure = base_figure(title=title, subtitle="Allocataires, conjoints et personnes à charge, France")
    add_line(figure, rows, name="Population couverte par le RSA", unit="personnes", digits=0, period_name="Au 31 décembre")
    year_axis(figure, rows["_year"])
    figure.update_yaxes(title="Personnes couvertes", rangemode="tozero")
    return figure


def build_rsa_profile_figure(
    data: pd.DataFrame,
    profile_dimension: str,
    indicators: dict,
    colors: dict,
):
    """Plot one audited adult-beneficiary profile dimension without causal labels."""
    if profile_dimension not in RSA_PROFILE_DIMENSIONS:
        raise ValueError(f"Unknown RSA profile dimension: {profile_dimension}")
    rows = _indicator_rows(data, RSA_PROFILE_INDICATOR)
    if "profile_dimension" in rows:
        rows = rows[rows["profile_dimension"].eq(profile_dimension)].copy()
    else:
        rows = pd.DataFrame()
    title = (
        f"{indicators[RSA_PROFILE_INDICATOR]['label']} — "
        f"{RSA_PROFILE_DIMENSIONS[profile_dimension].lower()}"
    )
    if rows.empty:
        return empty_figure(title, "Profils RSA indisponibles pour cette ventilation.")
    rows["_year"] = pd.to_numeric(rows["period"], errors="raise")
    rows["_status"] = status_lines(rows)
    if profile_dimension == "sex":
        return _rsa_sex_figure(rows, title)
    return _rsa_family_figure(rows, title, colors)


def _profile_hover(label: str, value_field: str) -> str:
    """Describe one profile share with its count and denominator."""
    return hover_template(
        label,
        ("Au 31 décembre", "%{customdata[0]}"),
        ("Part", f"{number_token(value_field, 1)}{NARROW_SPACE}% des adultes bénéficiaires du RSA"),
        ("Effectif", number_token("customdata[1]", 0) + " adultes"),
        ("Ensemble des adultes bénéficiaires", number_token("customdata[2]", 0)),
        suffix="%{customdata[3]}",
    )


def _rsa_sex_figure(rows: pd.DataFrame, title: str):
    """Compare women and men for every available year."""
    figure = base_figure(title=title, subtitle="Allocataires et conjoints, situation au 31 décembre")
    for index, (category, points) in enumerate(rows.sort_values("_year").groupby("category")):
        figure.add_trace(go.Bar(
            x=points["_year"], y=points["value"], name=category,
            marker={"color": COLORWAY[index], "pattern": {**PATTERN_STYLE, "shape": PATTERNS[index]}},
            customdata=points[["period", "count", "denominator_value", "_status"]].to_numpy(),
            hovertemplate=_profile_hover(category, "y"),
        ))
    figure.update_layout(barmode="group", showlegend=True)
    year_axis(figure, rows["_year"])
    figure.update_xaxes(dtick=1)
    figure.update_yaxes(title="% des adultes bénéficiaires du RSA", range=[0, 100])
    return figure


def _family_configuration(category: str) -> tuple[str, str]:
    """Split « femmes seules avec 1 personne à charge » into its group and size."""
    match = re.fullmatch(r"((?:femmes|hommes) (?:seule?s|en couple)) (sans|avec) (.+)", category)
    if not match:
        return "autres adultes", category
    return match[1], "0" if match[2] == "sans" else re.sub(r" personnes? à charge", "", match[3])


def _rsa_family_figure(rows: pd.DataFrame, title: str, colors: dict):
    """Draw every published year in one small multiple per sex and couple status."""
    rows = rows.assign(**dict(zip(("_group", "_size"), zip(*rows["category"].map(_family_configuration)))))
    groups = list(dict.fromkeys(rows["_group"]))
    sizes = [", ".join(dict.fromkeys(rows.loc[rows["_group"].eq(group), "_size"])) for group in groups]
    figure = make_subplots(
        rows=len(groups), cols=1, shared_xaxes=True, vertical_spacing=0.32 / len(groups) if len(groups) > 1 else 0,
        subplot_titles=[
            group.capitalize() if group == "autres adultes" else f"{group.capitalize()} ({size})"
            for group, size in zip(groups, sizes)
        ],
    )
    legend = set()
    for panel_row, group in enumerate(groups, start=1):
        group_rows = rows[rows["_group"].eq(group)]
        for index, (size, points) in enumerate(group_rows.groupby("_size", sort=False)):
            points = points.sort_values("_year")
            slot = int(size[0]) if size[0].isdigit() else index
            dependants = f"{slot} personne{'s' if slot > 1 else ''} à charge"
            name = {3: "3 (ou 3 et plus)", 4: "4 et plus", 2: "2 (ou 2 et plus)"}.get(slot, dependants)
            figure.add_trace(go.Scatter(
                x=points["_year"], y=points["value"], mode="lines+markers", connectgaps=False,
                name=name, legendgroup=name, showlegend=name not in legend, meta=points["category"].iloc[0],
                line={"color": COLORWAY[slot], "width": 2.5, "dash": DASHES[slot]},
                marker={"color": COLORWAY[slot], "symbol": SYMBOLS[slot], "size": 7},
                customdata=points[["period", "count", "denominator_value", "_status"]].to_numpy(),
                hovertemplate=_profile_hover(points["category"].iloc[0], "y"),
            ), row=panel_row, col=1)
            legend.add(name)
    years = sorted(rows["_year"].unique())
    base_figure(
        figure, title,
        f"Situation au 31 décembre, {years[0]}–{years[-1]}. Entre parenthèses\u202f: nombre de personnes à charge. "
        "Chaque graphique a sa propre échelle.",
        height=190 * len(groups) + 130,
    )
    add_top_space(figure, 24)
    figure.update_layout(legend={"y": -0.06})
    figure.update_annotations(font={"size": 13, "color": colors["ink"]}, x=0, xanchor="left")
    year_axis(figure, years)
    figure.update_xaxes(showticklabels=True, range=[years[0] - 0.4, years[-1] + 0.4])
    figure.update_yaxes(rangemode="tozero", ticksuffix=f"{NARROW_SPACE}%", nticks=5)
    return figure


def rsa_covered_summary(data: pd.DataFrame, colors: dict):
    """Render the latest covered-person count and its exact stock semantics."""
    counts = _indicator_rows(data, RSA_COUNT_INDICATOR)
    shares = _indicator_rows(data, RSA_SHARE_INDICATOR)
    if counts.empty:
        return html.P("Aucun dénombrement RSA disponible dans cette version du tableau de bord.", style={"color": colors["muted"]})
    counts["_year"] = pd.to_numeric(counts["period"], errors="raise")
    latest = counts.sort_values("_year").iloc[-1]
    children = []
    if not shares.empty:
        shares["_year"] = pd.to_numeric(shares["period"], errors="raise")
        latest_share = shares.sort_values("_year").iloc[-1]
        children.extend([
            html.Div(
                f"{format_number(float(latest_share['value']), 2)} %",
                style={"fontSize": "30px", "fontWeight": 700, "color": colors["blue"]},
            ),
            html.Div("de la population résidente couverte", style={"fontWeight": 600}),
            html.P(
                f"{format_number(latest_share['count'])} personnes au 31 décembre "
                f"{latest_share['period']} / {format_number(latest_share['denominator_value'])} "
                f"résidents au {french_date(latest_share['denominator_reference_date'])}.",
                style={"margin": "6px 0 10px", "fontSize": "13px", "color": colors["muted"]},
            ),
        ])
    children.extend([
        html.Div(format_number(latest["value"]), style={"fontSize": "22px", "fontWeight": 700}),
        html.Div("personnes couvertes", style={"fontWeight": 600}),
        html.P(
            f"Stock au 31 décembre {latest['period']} — allocataire, conjoint et personnes à charge.",
            style={"margin": "6px 0 0", "fontSize": "13px", "color": colors["muted"]},
        ),
    ])
    return html.Div(children)


def rsa_trajectory_summary(data: pd.DataFrame, indicators: dict, colors: dict):
    """Render latest annual trajectory proxies without implying episode duration."""
    latest = {}
    for indicator_id in RSA_TRAJECTORY_INDICATORS:
        rows = _indicator_rows(data, indicator_id)
        if rows.empty:
            return html.P(
                "Indicateurs de trajectoire RSA indisponibles dans cette version du tableau de bord.",
                style={"color": colors["muted"]},
            )
        rows["_year"] = pd.to_numeric(rows["period"], errors="raise")
        latest[indicator_id] = rows.sort_values("_year").iloc[-1]

    cards = []
    for indicator_id, suffix in (
        (RSA_PRESENCE_INDICATOR, "fins d’année sur 10"),
        (RSA_SENIORITY_INDICATOR, "fins d’année consécutives sur 10 max."),
        (RSA_EXIT_INDICATOR, "% sortis du RSA entre deux 31 décembre"),
    ):
        row = latest[indicator_id]
        value = format_number(float(row["value"]), 2)
        cards.append(html.Div([
            html.Div(value, style={"fontSize": "28px", "fontWeight": 700, "color": colors["blue"]}),
            html.Div(suffix, style={"fontWeight": 600}),
            html.P(
                f"{indicators[indicator_id]['label']} — {row['period']}",
                style={"margin": "6px 0 0", "fontSize": "13px", "color": colors["muted"]},
            ),
        ]))
    return html.Div([
        html.H3("Persistance et trajectoires", style={"marginTop": 0}),
        html.Div(
            cards,
            style={
                "display": "grid",
                "gridTemplateColumns": "repeat(auto-fit, minmax(210px, 1fr))",
                "gap": "18px",
            },
        ),
        html.P(
            "Observations annuelles aux 31 décembre : les deux premiers indicateurs concernent "
            "les 35–64 ans et peuvent inclure un autre minimum social lors des années antérieures. "
            "Ils ne mesurent ni une durée mensuelle complète ni une durée continue complète au RSA.",
            style={"margin": "16px 0 0", "fontSize": "13px", "fontWeight": 600},
        ),
    ])


def rsa_source_note(
    data: pd.DataFrame,
    profile_dimension: str,
    indicators: dict,
    colors: dict,
):
    """Explain RSA population concepts, provenance, and methodological limits."""
    if profile_dimension not in RSA_PROFILE_DIMENSIONS:
        raise ValueError(f"Unknown RSA profile dimension: {profile_dimension}")
    counts = _indicator_rows(data, RSA_COUNT_INDICATOR)
    profiles = _indicator_rows(data, RSA_PROFILE_INDICATOR)
    if "profile_dimension" in profiles:
        profiles = profiles[profiles["profile_dimension"].eq(profile_dimension)]
    if counts.empty or profiles.empty:
        details = EMPTY_MESSAGE
    else:
        latest_count = counts.sort_values("period").iloc[-1]
        latest_profile = profiles.sort_values("period").iloc[-1]
        details = (
            f"Période disponible : {counts['period'].min()}–{counts['period'].max()}, stocks au 31 décembre. "
            f"Dernière date de référence : {french_date(latest_count['reference_date'])}. "
            f"Le profil « {RSA_PROFILE_DIMENSIONS[profile_dimension]} » porte sur "
            f"{format_number(latest_profile['denominator_value'])} adultes bénéficiaires "
            "(allocataires et conjoints), et non sur toutes les personnes couvertes. "
            f"Licence : {latest_count['license']}."
        )
    return html.Div(
        [
            html.P(indicators[RSA_COUNT_INDICATOR]["description"], style={"margin": "0 0 6px"}),
            html.P(indicators[RSA_PROFILE_INDICATOR]["description"], style={"margin": "0 0 8px"}),
            html.P(details, style={"margin": "0 0 8px", "fontSize": "13px"}),
            html.P(
                "Le taux rapporte le stock DREES au 31 décembre N à la population résidente "
                "Insee au 1er janvier N+1. Les dénominateurs 2023–2025 sont provisoires dans "
                "le millésime Insee du 28 novembre 2025.",
                style={"margin": "0 0 8px", "fontSize": "13px", "fontWeight": 600},
            ),
            html.P(
                "La durée mensuelle moyenne complète au RSA et les raisons d’entrée restent "
                "indisponibles. Les indicateurs de trajectoire approchent la persistance par des "
                "observations de fin d’année ; la configuration familiale décrit un profil des "
                "bénéficiaires et ne constitue pas une cause.",
                style={"margin": "0 0 8px", "fontSize": "13px", "fontWeight": 600},
            ),
            html.P(
                "Rupture du système de production CNAF en 2016 : seules les années 2017–2024 "
                "post-rupture sont affichées.",
                style={"margin": "0 0 8px", "fontSize": "13px", "color": colors["muted"]},
            ),
            html.A(
                "Ouvrir le catalogue DREES officiel ↗",
                href=indicators[RSA_COUNT_INDICATOR]["source_url"],
                target="_blank",
                rel="noreferrer",
                style={"fontWeight": 600},
            ),
        ],
    )


def social_assistance_rows(
    data: pd.DataFrame,
    profile_dimension: str,
) -> pd.DataFrame:
    """Return coverage, trajectories, and the selected profile dimension for export."""
    if profile_dimension not in RSA_PROFILE_DIMENSIONS:
        raise ValueError(f"Unknown RSA profile dimension: {profile_dimension}")
    counts = _indicator_rows(data, RSA_COUNT_INDICATOR)
    shares = _indicator_rows(data, RSA_SHARE_INDICATOR)
    profiles = _indicator_rows(data, RSA_PROFILE_INDICATOR)
    if "profile_dimension" in profiles:
        profiles = profiles[profiles["profile_dimension"].eq(profile_dimension)]
    else:
        profiles = pd.DataFrame()
    trajectories = [_indicator_rows(data, indicator_id) for indicator_id in RSA_TRAJECTORY_INDICATORS]
    rows = pd.concat([shares, counts, *trajectories, profiles], ignore_index=True, sort=False)
    if rows.empty:
        return rows
    return rows.sort_values(["indicator_id", "period", "category"], na_position="first")


def social_assistance_layout(
    data: pd.DataFrame,
    panel,
    colors: dict,
    indicators: dict,
):
    """Build the France-only social-assistance tab."""
    has_rsa = not _indicator_rows(data, RSA_COUNT_INDICATOR).empty
    return html.Div(
        [
            html.P(
                "Données RSA indisponibles dans cette version du tableau de bord."
                if not has_rsa else "Données nationales France — DREES, CNAF et MSA.",
                style={"color": colors["muted"], "fontSize": "13px"},
            ),
            panel(
                [
                    html.H2("Aides sociales — RSA", style={"marginTop": 0}),
                    html.P(
                        "Cette vue distingue le nombre de personnes couvertes du profil des adultes "
                        "bénéficiaires. Elle ne transforme pas une configuration familiale en raison "
                        "d’entrée dans le RSA.",
                        style={"color": colors["muted"], "maxWidth": "960px", "lineHeight": "1.55"},
                    ),
                    html.Label("Ventilation du profil des adultes bénéficiaires"),
                    dcc.Dropdown(
                        id="rsa-profile-dimension",
                        options=[
                            {"label": label, "value": value}
                            for value, label in RSA_PROFILE_DIMENSIONS.items()
                        ],
                        value="sex",
                        clearable=False,
                        style={"maxWidth": "520px"},
                    ),
                ]
            ),
            panel(html.Div(id="rsa-covered-summary"), marginTop="16px"),
            panel(rsa_trajectory_summary(data, indicators, colors), marginTop="16px"),
            panel(graph("rsa-covered-chart"), marginTop="16px"),
            panel(graph("rsa-profile-chart"), marginTop="16px"),
            source_panel(
                html.Div(id="rsa-source-note"),
                ("Télécharger les données RSA (CSV)", "rsa-download-button", "rsa-download"),
            ),
        ]
    )
