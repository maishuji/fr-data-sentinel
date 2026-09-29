"""Pure data helpers for the international comparison dashboard view."""

from __future__ import annotations

import pandas as pd
import plotly.express as px

from .countries import COUNTRIES, COUNTRY_GROUPS, display_source_entity
from .international import INTERNATIONAL_INDICATORS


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
    if country_codes:
        rows = rows[rows["geography_id"].isin(country_codes)].copy()
    if rows.empty:
        return rows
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


def period_options(data: pd.DataFrame, indicator_id: str) -> list[dict[str, str]]:
    """Return sorted period options for an international indicator."""
    rows = international_rows(data, indicator_id)
    if rows.empty:
        return []
    periods = sorted(rows["period"].dropna().astype(str).unique(), reverse=True)
    return [{"label": period, "value": period} for period in periods]


def latest_period(data: pd.DataFrame, indicator_id: str) -> str | None:
    """Return the latest period available for an indicator."""
    options = period_options(data, indicator_id)
    return options[0]["value"] if options else None


def build_international_figure(
    data: pd.DataFrame,
    indicator_id: str,
    country_codes: list[str] | tuple[str, ...] | None = None,
):
    """Build the international trend figure without applying dashboard styling."""
    rows = international_rows(data, indicator_id, country_codes)
    indicator = INTERNATIONAL_INDICATORS[indicator_id]
    if rows.empty:
        return px.line(title=f"Aucune donnée disponible — {indicator['label']}")
    if "source_entity" in rows:
        rows["source_entity"] = [
            display_source_entity(country_code, source_label)
            for country_code, source_label in zip(rows["geography_id"], rows["source_entity"])
        ]
    hover_columns = [
        column
        for column in ("source_entity", "status", "source_release", "comparability")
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

    figure = px.line(
        rows,
        x="_year",
        y="value",
        color="geography_name",
        markers=True,
        title=indicator["label"],
        labels=labels,
        hover_data=hover_columns,
    )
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
    if period:
        rows = rows[rows["period"].eq(str(period))].copy()
    else:
        rows = rows.sort_values("_year").groupby("geography_id", as_index=False).tail(1)
    return rows.sort_values("value", ascending=False)
