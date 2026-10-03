"""Pure data helpers for the international comparison dashboard view."""

from __future__ import annotations

import pandas as pd
import plotly.express as px

from .countries import COUNTRIES, COUNTRY_GROUPS, display_source_entity
from .international import INTERNATIONAL_INDICATORS

DEMOGRAPHY_COUNTRIES = ("FR", "DE", "NL", "SE", "DK", "GB", "JP", "KR", "TW")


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
        {"label": COUNTRIES[code]["display_name"], "value": code}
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


def period_options(data: pd.DataFrame, indicator_id: str, country_codes=None, year_range=None) -> list[dict[str, str]]:
    """Return sorted period options for an international indicator."""
    rows = international_rows(data, indicator_id, country_codes)
    if year_range and not rows.empty:
        rows = rows[rows["_year"].between(*year_range)]
    if rows.empty:
        return []
    periods = sorted(rows["period"].dropna().astype(str).unique(), reverse=True)
    return [{"label": period, "value": period} for period in periods]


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
        return px.line(title=f"Aucune donnée disponible — {indicator['label']}")
    hover_columns = [
        column
        for column in ("source_entity", "source_id", "status", "source_release", "comparability", "break_id")
        if column in rows
    ]
    labels = {"geography_name": "Country", "source_entity": "Entité source"}
    if indicator["frequency"] == "assessment_cycle":
        ranking_rows = rows.sort_values("value", ascending=True)
        figure = px.bar(
            ranking_rows,
            x="value",
            y="geography_name",
            orientation="h",
            text="value",
            title=indicator["label"],
            labels={**labels, "value": indicator["unit"]},
            hover_data=hover_columns,
        )
        figure.update_traces(texttemplate="%{text:.0f}", textposition="outside", cliponaxis=False)
        figure.update_xaxes(title=indicator["unit"], rangemode="tozero")
        figure.update_yaxes(title="Country", automargin=True)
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
                    "value": ":.3f" if indicator["area"] == "Demography" and indicator_id.endswith("rate") else True},
    )
    figure.update_traces(connectgaps=False)
    if indicator["area"] == "Demography":
        figure.update_yaxes(tickformat=".3f" if indicator_id.endswith("rate") else ",.0f")
        figure.add_annotation(text="Lacunes et ruptures : lignes interrompues. Taux bruts non standardisés par âge.",
                              x=0, y=1.12, xref="paper", yref="paper", showarrow=False)
        if "natural_change" in indicator_id:
            figure.add_hline(y=0, line_dash="dot")
    figure.update_yaxes(title=indicator["unit"])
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
