"""Dash components for audited France-wide RSA indicators."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
from dash import dcc, html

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


def _empty_figure(title: str, message: str, colors: dict):
    figure = px.line(title=title)
    figure.add_annotation(
        text=message,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font={"color": colors["muted"], "size": 15},
    )
    figure.update_xaxes(visible=False)
    figure.update_yaxes(visible=False)
    return _style_figure(figure, colors)


def _style_figure(figure, colors: dict):
    figure.update_layout(
        template="plotly_white",
        margin={"l": 16, "r": 20, "t": 54, "b": 24},
        font={"family": "Arial, sans-serif", "color": colors["ink"]},
        hovermode="x unified",
        legend={"orientation": "h", "y": 1.02, "x": 1, "xanchor": "right"},
    )
    figure.update_xaxes(showgrid=False, linecolor=colors["line"])
    figure.update_yaxes(gridcolor="#e7edf1", zeroline=False)
    return figure


def _format_integer(value) -> str:
    if pd.isna(value):
        return "indisponible"
    return f"{int(round(float(value))):,}".replace(",", " ")


def build_rsa_covered_figure(data: pd.DataFrame, indicators: dict, colors: dict):
    """Plot the post-break count of people covered by RSA beneficiary households."""
    rows = _indicator_rows(data, RSA_COUNT_INDICATOR)
    title = indicators[RSA_COUNT_INDICATOR]["label"]
    if rows.empty:
        return _empty_figure(
            title,
            "Données RSA absentes — récupérez les deux classeurs DREES puis régénérez les données.",
            colors,
        )
    rows["_year"] = pd.to_numeric(rows["period"], errors="raise")
    rows = rows.sort_values("_year")
    hover_columns = [
        column for column in ("reference_date", "source_release", "status") if column in rows
    ]
    figure = px.line(
        rows,
        x="_year",
        y="value",
        markers=True,
        title=title,
        hover_data=hover_columns,
        color_discrete_sequence=[colors["blue"]],
    )
    figure.update_traces(line={"width": 3}, marker={"size": 8})
    figure.update_xaxes(title="Année", tickformat=".0f")
    figure.update_yaxes(title="Personnes couvertes", rangemode="tozero")
    return _style_figure(figure, colors)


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
        return _empty_figure(title, "Profils RSA indisponibles pour cette dimension.", colors)
    rows["_year"] = pd.to_numeric(rows["period"], errors="raise")
    rows = rows.sort_values(["_year", "category"])
    hover_columns = [
        column
        for column in ("count", "denominator_value", "reference_date")
        if column in rows
    ]
    figure = px.bar(
        rows,
        x="_year",
        y="value",
        color="category",
        barmode="group",
        title=title,
        labels={"category": "Profil"},
        hover_data=hover_columns,
        color_discrete_sequence=[colors["blue"], colors["teal"], colors["gold"]],
    )
    figure.update_xaxes(title="Année", tickformat=".0f")
    figure.update_yaxes(title="% des adultes bénéficiaires du RSA", range=[0, 100])
    return _style_figure(figure, colors)


def rsa_covered_summary(data: pd.DataFrame, colors: dict):
    """Render the latest covered-person count and its exact stock semantics."""
    counts = _indicator_rows(data, RSA_COUNT_INDICATOR)
    shares = _indicator_rows(data, RSA_SHARE_INDICATOR)
    if counts.empty:
        return html.P("Aucun dénombrement RSA préparé localement.", style={"color": colors["muted"]})
    counts["_year"] = pd.to_numeric(counts["period"], errors="raise")
    latest = counts.sort_values("_year").iloc[-1]
    children = []
    if not shares.empty:
        shares["_year"] = pd.to_numeric(shares["period"], errors="raise")
        latest_share = shares.sort_values("_year").iloc[-1]
        children.extend([
            html.Div(
                f"{float(latest_share['value']):.2f} %".replace(".", ","),
                style={"fontSize": "30px", "fontWeight": 700, "color": colors["blue"]},
            ),
            html.Div("de la population résidente couverte", style={"fontWeight": 600}),
            html.P(
                f"{_format_integer(latest_share['count'])} personnes au 31 décembre "
                f"{latest_share['period']} / {_format_integer(latest_share['denominator_value'])} "
                f"résidents au {latest_share['denominator_reference_date']}.",
                style={"margin": "6px 0 10px", "fontSize": "13px", "color": colors["muted"]},
            ),
        ])
    children.extend([
        html.Div(_format_integer(latest["value"]), style={"fontSize": "22px", "fontWeight": 700}),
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
                "Indicateurs de trajectoire RSA non préparés localement.",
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
        value = f"{float(row['value']):.2f}".replace(".", ",")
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
        details = (
            "Aucune série RSA complète n’est préparée localement. Récupérez "
            "drees_rsa_eniacrams_trajectories, drees_rsa_national, drees_rsa_profiles et "
            "insee_population_monthly_rsa, puis exécutez make prepare-data."
        )
    else:
        latest_count = counts.sort_values("period").iloc[-1]
        latest_profile = profiles.sort_values("period").iloc[-1]
        details = (
            f"Période disponible : {counts['period'].min()}–{counts['period'].max()}, stocks au 31 décembre. "
            f"Dernière date de référence : {latest_count['reference_date']}. "
            f"Le profil « {RSA_PROFILE_DIMENSIONS[profile_dimension]} » porte sur "
            f"{_format_integer(latest_profile['denominator_value'])} adultes bénéficiaires "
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
                "observations de fin d’année; la configuration familiale décrit un profil des "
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
        style={
            "background": colors["white"],
            "border": f"1px solid {colors['line']}",
            "borderRadius": "12px",
            "padding": "18px",
            "fontSize": "14px",
            "lineHeight": "1.5",
        },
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
    button_style: dict,
    colors: dict,
    indicators: dict,
):
    """Build the France-only social-assistance tab."""
    has_rsa = not _indicator_rows(data, RSA_COUNT_INDICATOR).empty
    return html.Div(
        [
            html.P(
                "Données RSA non préparées localement."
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
            panel(dcc.Graph(id="rsa-covered-chart", config={"displaylogo": False}), marginTop="16px"),
            panel(dcc.Graph(id="rsa-profile-chart", config={"displaylogo": False}), marginTop="16px"),
            html.Div(id="rsa-source-note", style={"marginTop": "14px"}),
            html.Button(
                "Télécharger les données RSA CSV",
                id="rsa-download-button",
                n_clicks=0,
                style=button_style,
            ),
            dcc.Download(id="rsa-download"),
        ]
    )
