"""Pure data helpers for the international comparison dashboard view."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from .countries import COUNTRIES, COUNTRY_GROUPS, display_country_name, display_source_entity
from .figures import (
    COLORWAY, NARROW_SPACE, add_line, base_figure, empty_figure, format_number, hover_template,
    number_token, status_lines, unit_digits, year_axis,
)
from .international import INTERNATIONAL_INDICATORS, INTERNATIONAL_SOURCES

DEMOGRAPHY_COUNTRIES = ("FR", "DE", "NL", "SE", "DK", "GB", "JP", "KR", "TW")
ADDICTION_DEFAULT_COUNTRIES = ("FR", "JP", "KR", "TW", "DE", "GB", "NL", "SE", "DK", "ES", "IT")
TAIWAN_SMOKING_INDICATOR = "addiction_taiwan_current_cigarette_smoking_share"
# A country keeps the same colour, symbol and dash whatever the selection. The
# first eight are the default selection and use distinct colours.
COUNTRY_STYLE_ORDER = ("FR", "DE", "ES", "IT", "JP", "KR", "TW", "CN", "GB", "NL", "SE", "DK", "BE", "CH", "PL")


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
    # Gold keeps the names written at preparation time; show the current French ones.
    rows["geography_name"] = [
        display_country_name(code, name) if str(code).upper() in COUNTRIES else name
        for code, name in zip(rows["geography_id"], rows["geography_name"])
    ]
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


def section_indicators(section: str) -> list[str]:
    """Return the indicators of one international family, whatever the dataset contains."""
    area = {"demography": "Demography", "addiction": "Addictions"}.get(section)
    return [
        key for key, indicator in INTERNATIONAL_INDICATORS.items()
        if (indicator["area"] == area if area else indicator["area"] not in {"Demography", "Addictions"})
    ]


def available_indicators(data: pd.DataFrame, section: str) -> list[str]:
    """Return the indicators of one family that have observations in the loaded dataset."""
    if data.empty or "comparison_group" not in data:
        return []
    present = set(data.loc[data["comparison_group"].eq("international"), "indicator_id"])
    return [key for key in section_indicators(section) if key in present]


def _covered_countries(data: pd.DataFrame, indicator_id: str) -> set[str]:
    """Return the countries with at least one observation for an indicator."""
    rows = international_rows(data, indicator_id)
    return set(rows["geography_id"]) if "geography_id" in rows else set()


def default_country_codes(data: pd.DataFrame, region: str = "all") -> list[str]:
    """Select available countries for a region, preferring a readable default set."""
    # GDP per capita has the widest coverage. A partial dataset without it uses
    # the first indicator it does contain, so that the view never opens empty.
    candidates = ("international_gdp_per_capita_ppp", *available_indicators(data, "existing"))
    available = next((codes for key in candidates if (codes := _covered_countries(data, key))), set())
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
        covered = set().union(*(_covered_countries(data, key) for key in available_indicators(data, section)))
        options = [
            option for option in options
            if option["value"] in DEMOGRAPHY_COUNTRIES and (not covered or option["value"] in covered)
        ]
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


def _country_style(code: str) -> int:
    """Return the stable style slot of a country."""
    return COUNTRY_STYLE_ORDER.index(code) if code in COUNTRY_STYLE_ORDER else len(COUNTRY_STYLE_ORDER)


def source_name(source_id: str) -> str:
    """Name a publisher instead of showing its internal identifier."""
    if source_id == "taiwan_dgbas_sector_shares":
        source_id = "taiwan_dgbas_unemployment"  # Same publisher, another dataset.
    return INTERNATIONAL_SOURCES.get(source_id, {}).get("publisher", "source non précisée")


def _source_names(rows: pd.DataFrame) -> list[str]:
    """Return the publisher of each observation."""
    return [source_name(source_id) for source_id in rows.get("source_id", pd.Series("", index=rows.index))]


def _international_subtitle(indicator_id: str) -> str:
    """State the reading limits that must stay attached to the chart."""
    indicator = INTERNATIONAL_INDICATORS[indicator_id]
    interrupted = "Lacunes et ruptures : lignes interrompues."
    text = f"Séries annuelles. {interrupted}"
    if indicator_id == TAIWAN_SMOKING_INDICATOR:
        text = "Contexte national Taiwan (ROC), 18+ : non comparable aux séries WHO 15+."
    elif indicator["source_id"] == "who_gho_smoking":
        text = "WHO 15+ : estimations modélisées standardisées par âge, points irréguliers sans interpolation."
    elif is_addiction_indicator(indicator_id) and indicator["frequency"] == "irregular":
        text = "Estimations modélisées, taux bruts pour les années de référence, sans interpolation."
    elif is_addiction_indicator(indicator_id):
        mortality = indicator["measure_type"] == "mortality"
        text = f"{'Décès enregistrés, taux standardisé par âge' if mortality else 'Consommation enregistrée, 15+'}. {interrupted}"
    elif indicator["area"] == "Demography":
        rate = indicator_id.endswith("rate")
        text = f"{'Taux bruts non standardisés par âge' if rate else 'Nombres annuels'}. {interrupted}"
    elif indicator["frequency"] == "assessment_cycle":
        text = "Élèves de 15 ans, dernier cycle d’évaluation. Incertitude d’échantillonnage non affichée."
    return text


def _assessment_figure(rows: pd.DataFrame, title: str, subtitle: str, unit: str):
    """Show one assessment cycle as horizontal bars, with France emphasised."""
    rows = rows.sort_values(["value"], ascending=True)
    digits = unit_digits(unit)
    suffix = f"{NARROW_SPACE}%" if unit == "%" else ""
    figure = go.Figure(go.Bar(
        x=rows["value"], y=rows["geography_name"], orientation="h", name=title,
        marker={"color": [COLORWAY[0] if code == "FR" else "#8fa6b5" for code in rows["geography_id"]]},
        text=rows["value"], texttemplate=number_token("text", digits) + suffix, textposition="outside", cliponaxis=False,
        customdata=list(zip(rows["period"], status_lines(rows), _source_names(rows))),
        hovertemplate=hover_template(
            "%{y}", ("Cycle", "%{customdata[0]}"), ("Valeur", f"{number_token('x', digits)} {unit}"),
            ("Source", "%{customdata[2]}"), suffix="%{customdata[1]}",
        ),
    ))
    base_figure(figure, title, subtitle, value_axis="x", height=max(340, 30 * len(rows) + 150))
    figure.update_xaxes(title=unit, range=[0, float(rows["value"].max()) * 1.12], showgrid=True, gridcolor="#e7edf1")
    figure.update_yaxes(title="Pays", showgrid=False)
    return figure


def _uncertainty(country: pd.DataFrame) -> tuple[dict, pd.Series]:
    """Return asymmetric error bars and their display text when the source gives bounds."""
    missing = pd.Series(float("nan"), index=country.index)
    lower, upper = country.get("value_lower", missing), country.get("value_upper", missing)
    below = (country["value"] - lower).where(lower.le(country["value"]))
    above = (upper - country["value"]).where(upper.ge(country["value"]))
    if below.isna().all() and above.isna().all():
        return {}, pd.Series("non fourni", index=country.index)
    text = pd.Series([
        f"{format_number(low, 1)} à {format_number(high, 1)}" if pd.notna(low) and pd.notna(high) else "non fourni"
        for low, high in zip(lower, upper)
    ], index=country.index)
    return {"type": "data", "symmetric": False, "array": above, "arrayminus": below, "thickness": 1.2}, text


def build_international_figure(
    data: pd.DataFrame,
    indicator_id: str,
    country_codes: list[str] | tuple[str, ...] | None = None,
    year_range=None,
):
    """Build the international trend figure with the shared dashboard style."""
    rows = international_rows(data, indicator_id, country_codes)
    indicator = INTERNATIONAL_INDICATORS[indicator_id]
    title = indicator["label"]
    if year_range and not rows.empty:
        rows = rows[rows["_year"].between(*year_range)]
    if rows.empty:
        return empty_figure(f"Aucune donnée disponible — {title}")
    unit = indicator.get("display_unit", indicator["unit"])
    subtitle = _international_subtitle(indicator_id)
    if indicator["frequency"] == "assessment_cycle":
        # Cycles are never mixed: each bar belongs to the latest one available.
        return _assessment_figure(rows[rows["_year"].eq(rows["_year"].max())], title, subtitle, unit)

    irregular = is_addiction_indicator(indicator_id) and indicator["frequency"] == "irregular"
    digits = unit_digits(indicator["unit"])
    countries = sorted(rows.groupby("geography_id", sort=False), key=lambda item: _country_style(item[0]))
    figure = base_figure(title=title, subtitle=subtitle, height=460 + 8 * len(countries))
    for code, country in countries:
        country = country.sort_values("_year").copy()
        country["_source"] = _source_names(country)
        extra = [("Source", "_source")]
        error = {}
        if irregular:
            error, country["_interval"] = _uncertainty(country)
            extra.insert(0, ("Intervalle source", "_interval"))
            country["_segment"] = 0
        else:
            breaks = country.get("break_id", pd.Series("", index=country.index)).fillna("").ne("")
            country["_segment"] = (country["_year"].diff().gt(1) | breaks).cumsum()
        first_trace = len(figure.data)
        add_line(
            figure, country, name=str(country["geography_name"].iloc[-1]), unit=unit, digits=digits,
            style=_country_style(code), segment="_segment", legend=True, extra=tuple(extra),
            width=3.5 if code == "FR" else 2,
        )
        for trace in figure.data[first_trace:]:
            trace.marker.size = 7
            if irregular:
                trace.update(mode="markers", error_y=error)
    year_axis(figure, rows["_year"])
    figure.update_yaxes(title=unit)
    if "natural_change" in indicator_id:
        figure.add_hline(y=0, line_dash="dot", line_color="#586b7c")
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
