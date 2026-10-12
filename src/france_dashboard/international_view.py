"""Pure data helpers for the international comparison dashboard view."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from .countries import COUNTRIES, COUNTRY_GROUPS, display_source_entity
from .international import INTERNATIONAL_INDICATORS

DEMOGRAPHY_COUNTRIES = ("FR", "DE", "NL", "SE", "DK", "GB", "JP", "KR", "TW")
ADDICTION_DEFAULT_COUNTRIES = ("FR", "JP", "KR", "TW", "DE", "GB", "NL", "SE", "DK", "ES", "IT")
TAIWAN_SMOKING_INDICATOR = "addiction_taiwan_current_cigarette_smoking_share"


def is_addiction_indicator(indicator_id: str) -> bool:
    """Identify addiction contracts without depending on gold coverage."""
    return INTERNATIONAL_INDICATORS.get(indicator_id, {}).get("area") == "Addictions"


def _usable_addiction_rows(rows: pd.DataFrame, indicator_id: str) -> pd.DataFrame:
    """Keep finite historical values and isolate the incompatible national profile."""
    rows = rows.copy()
    rows["value"] = pd.to_numeric(rows["value"], errors="coerce").replace([float("inf"), float("-inf")], float("nan"))
    rows = rows.dropna(subset=["value"])
    for column in ("status", "reference_type", "measure_type"):
        if column in rows:
            projected = rows[column].fillna("").astype(str).str.contains("project|forecast", case=False, regex=True)
            rows = rows[~projected]
    if indicator_id == TAIWAN_SMOKING_INDICATOR:
        rows = rows[rows["geography_id"].eq("TW")]
    else:
        rows = rows[~rows["geography_id"].eq("TW")]
        if "comparability" in rows:
            rows = rows[~rows["comparability"].eq("not_comparable")]
    for column in ("value_lower", "value_upper"):
        if column in rows:
            rows[column] = pd.to_numeric(rows[column], errors="coerce").replace([float("inf"), float("-inf")], float("nan"))
    return rows


def international_rows(
    data: pd.DataFrame,
    indicator_id: str,
    country_codes: list[str] | tuple[str, ...] | None = None,
) -> pd.DataFrame:
    """Return international rows for an indicator and optional country set."""
    if data.empty or "indicator_id" not in data or "comparison_group" not in data:
        return pd.DataFrame()
    rows = data[
        data["indicator_id"].eq(indicator_id)
        & data["comparison_group"].eq("international")
    ].copy()
    if country_codes is not None:
        rows = rows[rows["geography_id"].isin(country_codes)].copy()
    if is_addiction_indicator(indicator_id) and not rows.empty:
        rows = _usable_addiction_rows(rows, indicator_id)
    if rows.empty:
        return rows
    rows.loc[rows["geography_id"].eq("TW"), "geography_name"] = "Taiwan (ROC)"
    if "source_entity" in rows:
        rows["source_entity"] = [
            display_source_entity(code, label) if code != "TW" else "Taiwan (ROC)"
            for code, label in zip(rows["geography_id"], rows["source_entity"])
        ]
    rows["_year"] = pd.to_numeric(rows["period"], errors="coerce")
    return rows.dropna(subset=["_year"]).sort_values(["_year", "geography_name"])


def country_options(region: str = "all") -> list[dict[str, str]]:
    """Return country selector options in stable regional order."""
    codes = COUNTRY_GROUPS.get(region, tuple(COUNTRIES))
    return [
        {"label": COUNTRIES[code]["display_name"], "value": code, "title": COUNTRIES[code]["display_name"]}
        for code in codes
    ]


def default_country_codes(data: pd.DataFrame, region: str = "all") -> list[str]:
    """Select available countries for a region, preferring a readable default set."""
    rows = international_rows(data, next(iter(INTERNATIONAL_INDICATORS)))
    available = set(rows["geography_id"]) if "geography_id" in rows else set()
    options = [option["value"] for option in country_options(region) if option["value"] in available]
    preferred = ["FR", "DE", "ES", "IT", "JP", "KR", "TW", "CN"]
    selected = [code for code in preferred if code in options]
    return selected or options


def country_selection_for_section(data: pd.DataFrame, region="all", section="existing", selected_codes=None):
    """Preserve explicit choices, including an empty selection, within valid options."""
    options = country_options(region or "all")
    if section == "addiction":
        preferred = ADDICTION_DEFAULT_COUNTRIES
    elif section == "demography":
        options = [option for option in options if option["value"] in DEMOGRAPHY_COUNTRIES]
        preferred = [option["value"] for option in options]
    else:
        available = set()
        if not data.empty and "comparison_group" in data:
            available = set(data.loc[data["comparison_group"].eq("international"), "geography_id"].astype(str))
        options = [option for option in options if option["value"] in available]
        preferred = default_country_codes(data, region or "all")
    allowed = {option["value"] for option in options}
    selection = preferred if selected_codes is None else selected_codes
    return options, [code for code in selection if code in allowed]


def country_selection_with_state(data, region, section, selected_codes, selection_state):
    """Apply addiction defaults once, then retain its explicit choices on re-entry."""
    state = dict(selection_state or {"section": "existing"})
    previous_section = state.get("section", "existing")
    if previous_section == "addiction" and selected_codes is not None:
        state["addiction"] = list(selected_codes)
    selection = selected_codes
    if section == "addiction" and previous_section != "addiction":
        selection = state.get("addiction")
    options, selected = country_selection_for_section(data, region, section, selection)
    if section == "addiction":
        state["addiction"] = selected
    state["section"] = section
    return options, selected, state


def period_options(data: pd.DataFrame, indicator_id: str, country_codes=None, year_range=None) -> list[dict[str, str]]:
    """Return sorted period options for an international indicator."""
    rows = international_rows(data, indicator_id, country_codes)
    if year_range and not rows.empty:
        rows = rows[rows["_year"].between(*year_range)]
    if rows.empty:
        return []
    periods = sorted(rows["period"].dropna().astype(str).unique(), reverse=True)
    return [{"label": period, "value": period, "title": period} for period in periods]


def latest_period(data: pd.DataFrame, indicator_id: str, country_codes=None, year_range=None) -> str | None:
    """Return the latest non-null period shared by every selected country."""
    rows = international_rows(data, indicator_id, country_codes)
    if rows.empty:
        return None
    if year_range:
        rows = rows[rows["_year"].between(*year_range)]
    codes = list(country_codes) if country_codes is not None else list(rows["geography_id"].unique())
    if not codes:
        return None
    years = [set(rows.loc[rows["geography_id"].eq(code) & rows["value"].notna(), "period"].astype(str)) for code in codes]
    common = set.intersection(*years)
    return max(common, key=float) if common else None


def build_international_figure(
    data: pd.DataFrame,
    indicator_id: str,
    country_codes: list[str] | tuple[str, ...] | None = None,
    year_range=None,
):
    """Build the international trend figure without applying dashboard styling."""
    rows = international_rows(data, indicator_id, country_codes)
    indicator = INTERNATIONAL_INDICATORS[indicator_id]
    if year_range and not rows.empty:
        rows = rows[rows["_year"].between(*year_range)]
    if rows.empty:
        if is_addiction_indicator(indicator_id):
            return go.Figure(layout={"title": f"Aucune donnée disponible — {indicator['label']}"})
        return px.line(title=f"Aucune donnée disponible — {indicator['label']}")
    hover_columns = [
        column
        for column in ("source_entity", "source_id", "status", "source_release", "comparability", "break_id")
        if column in rows
    ]
    labels = {"geography_name": "Pays", "source_entity": "Entité source"}
    precise_value = (
        (indicator["area"] == "Demography" and indicator_id.endswith("rate"))
        or is_addiction_indicator(indicator_id)
    )
    value_format = ".3f" if precise_value else ".2f"
    value_unit = indicator.get("display_unit", indicator["unit"])
    point_hovertemplate = (
        f"<b>%{{fullData.name}}</b><br>Valeur : "
        f"%{{y:{value_format}}} {value_unit}<extra></extra>"
    )
    if is_addiction_indicator(indicator_id) and indicator["frequency"] == "irregular":
        uncertainty = {}
        if "value_upper" in rows:
            rows["_error_upper"] = (rows["value_upper"] - rows["value"]).where(rows["value_upper"].ge(rows["value"]))
            uncertainty["error_y"] = "_error_upper"
        if "value_lower" in rows:
            rows["_error_lower"] = (rows["value"] - rows["value_lower"]).where(rows["value_lower"].le(rows["value"]))
            uncertainty["error_y_minus"] = "_error_lower"
        figure = px.scatter(
            rows, x="_year", y="value", color="geography_name", title=indicator["label"],
            labels=labels, hover_data=hover_columns + [column for column in ("value_lower", "value_upper") if column in rows],
            **uncertainty,
        )
        note = ("Contexte national Taiwan (ROC), 18+ : non comparable aux séries WHO 15+."
                if indicator_id == TAIWAN_SMOKING_INDICATOR
                else "WHO 15+ : estimations modélisées standardisées par âge, points irréguliers sans interpolation.")
        figure.add_annotation(text=note, x=0, y=1.12, xref="paper", yref="paper", showarrow=False)
        figure.update_traces(hovertemplate=point_hovertemplate)
        figure.update_yaxes(title=value_unit)
        figure.update_xaxes(title="Année", tickformat=".0f")
        return figure
    if indicator["frequency"] == "assessment_cycle":
        ranking_rows = rows.sort_values("value", ascending=True)
        figure = px.bar(
            ranking_rows,
            x="value",
            y="geography_name",
            orientation="h",
            text="value",
            title=indicator["label"],
            labels={**labels, "value": indicator.get("display_unit", indicator["unit"])},
            hover_data=hover_columns,
        )
        figure.update_traces(
            texttemplate="%{text:.0f}",
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                f"<b>%{{y}}</b><br>Valeur : "
                f"%{{x:{value_format}}} {value_unit}<extra></extra>"
            ),
        )
        figure.update_xaxes(title=indicator.get("display_unit", indicator["unit"]), rangemode="tozero")
        figure.update_yaxes(title="Pays", automargin=True)
        return figure

    segments = []
    for _, country in rows.groupby("geography_id", sort=False):
        gap = country["_year"].diff().gt(1)
        breaks = country.get("break_id", pd.Series("", index=country.index)).fillna("").ne("")
        country = country.copy()
        country["_segment"] = (gap | breaks).cumsum().astype(str)
        segments.append(country)
    rows = pd.concat(segments)
    figure = px.line(
        rows,
        x="_year",
        y="value",
        color="geography_name",
        line_group="_segment",
        markers=True,
        title=indicator["label"],
        labels=labels,
        hover_data={**{column: True for column in hover_columns},
                    "value": ":.3f" if (indicator["area"] == "Demography" and indicator_id.endswith("rate")) or is_addiction_indicator(indicator_id) else True},
    )
    figure.update_traces(connectgaps=False, hovertemplate=point_hovertemplate)
    if indicator["area"] == "Demography":
        figure.update_yaxes(tickformat=".3f" if indicator_id.endswith("rate") else ",.0f")
        figure.add_annotation(text="Lacunes et ruptures : lignes interrompues. Taux bruts non standardisés par âge.",
                              x=0, y=1.12, xref="paper", yref="paper", showarrow=False)
        if "natural_change" in indicator_id:
            figure.add_hline(y=0, line_dash="dot")
    if is_addiction_indicator(indicator_id):
        figure.update_yaxes(tickformat=".3f")
        note = ("Contexte national Taiwan (ROC), 18+ : non comparable aux séries WHO 15+."
                if indicator_id == TAIWAN_SMOKING_INDICATOR
                else "Consommation enregistrée, 15+ ; lacunes et ruptures : lignes interrompues.")
        figure.add_annotation(text=note,
                              x=0, y=1.12, xref="paper", yref="paper", showarrow=False)
    figure.update_yaxes(title=value_unit)
    figure.update_xaxes(title="Année", tickformat=".0f")
    return figure


def latest_comparison_rows(
    data: pd.DataFrame,
    indicator_id: str,
    country_codes: list[str] | tuple[str, ...] | None,
    period: str | None,
) -> pd.DataFrame:
    """Return one comparable-period row per selected country."""
    rows = international_rows(data, indicator_id, country_codes)
    if rows.empty:
        return rows
    period = period or latest_period(data, indicator_id, country_codes)
    if period is None:
        return rows.iloc[0:0]
    rows = rows[rows["period"].astype(str).eq(str(period))].copy()
    return rows.dropna(subset=["value"]).sort_values("value", ascending=False)
