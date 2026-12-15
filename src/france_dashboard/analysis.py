"""Descriptive time-series comparisons; this module does not estimate causality."""

from __future__ import annotations

import pandas as pd

from .catalog import INDICATORS

SAFETY_INDICATOR = "recorded_safety"
SAME_SERIES_MESSAGE = "Les séries A et B sont identiques : choisissez deux séries différentes pour les comparer."

_SERIES_COLUMNS = ("unit", "source_id", "source_release", "retrieved_at", "status", "break_id", "notes")


def _select_series(
    indicators: pd.DataFrame,
    indicator_id: str,
    prefix: str,
    crime_category: str,
    geography_id: str,
    crime_measure: str,
) -> tuple[pd.DataFrame, str]:
    """Select one annual series and prefix its columns, whichever side it is on."""
    rows = indicators[indicators["indicator_id"].eq(indicator_id)].copy()
    label = INDICATORS[indicator_id]["label"]
    if indicator_id == SAFETY_INDICATOR:
        rows = rows[rows["category"].eq(crime_category) & rows["geography_id"].eq(geography_id)]
        label = crime_category
        if crime_measure == "count":
            rows["value"] = rows["count"]
            rows["unit"] = rows["count_unit"]
        if not rows.empty:
            if geography_id != "FR" and "geography_name" in rows:
                label = f"{label} — {rows['geography_name'].iloc[0]}"
            label = f"{label} — {rows['unit'].iloc[0]}"
    else:
        rows = rows[rows["geography_id"].eq("FR")]
    if "break_id" not in rows:
        rows["break_id"] = ""
    rows["break_id"] = rows["break_id"].fillna("").astype(str)
    rows["period"] = rows["period"].astype(str)
    rows = rows[["period", "value", *_SERIES_COLUMNS]]
    return rows.rename(columns={column: f"{prefix}_{column}" for column in ("value", *_SERIES_COLUMNS)}), label


def _first_break_year(rows: pd.DataFrame, prefix: str, first_common_year: int) -> int | None:
    """Return the first flagged break after the base year of the comparison."""
    years = pd.to_numeric(rows.loc[rows[f"{prefix}_break_id"].ne(""), "period"], errors="coerce").dropna()
    years = years[years.gt(first_common_year)]
    return None if years.empty else int(years.min())


def build_comparison_frame(
    indicators: pd.DataFrame,
    series_a: str,
    series_b: str,
    crime_category: str = "Homicides",
    geography_id: str = "FR",
    crime_measure: str = "rate",
) -> tuple[pd.DataFrame, str, str, str]:
    """Return exact-year overlaps of two series indexed to 100 at the first common year.

    Both sides are treated identically. The safety options apply to whichever
    side is the recorded-safety series. Comparisons stop before the first break
    flagged by either series after the base year.
    """
    empty = pd.DataFrame()
    labels = [INDICATORS[series_a]["label"], INDICATORS[series_b]["label"]]
    if series_a == series_b:
        return empty, *labels, SAME_SERIES_MESSAGE
    if indicators.empty or "indicator_id" not in indicators:
        return empty, *labels, "Aucune donnée locale préparée."

    options = (crime_category, geography_id, crime_measure)
    rows_a, labels[0] = _select_series(indicators, series_a, "series_a", *options)
    rows_b, labels[1] = _select_series(indicators, series_b, "series_b", *options)
    if rows_a.empty or rows_b.empty:
        return empty, *labels, "Une des deux séries n’est pas disponible."

    overlap = rows_a.merge(rows_b, on="period", how="inner", validate="one_to_one")
    overlap["_year"] = pd.to_numeric(overlap["period"], errors="coerce")
    overlap = overlap.dropna(subset=["_year", "series_a_value", "series_b_value"]).sort_values("_year")

    note = ""
    if not overlap.empty:
        first_year = int(overlap["_year"].iloc[0])
        breaks = [
            (year, label)
            for rows, prefix, label in ((rows_a, "series_a", labels[0]), (rows_b, "series_b", labels[1]))
            if (year := _first_break_year(rows, prefix, first_year)) is not None
        ]
        if breaks:
            limit = min(year for year, _ in breaks)
            overlap = overlap[overlap["_year"].lt(limit)]
            reasons = " et ".join(f"la série « {label} » signale une rupture en {year}" for year, label in breaks)
            note = f"Comparaison limitée aux années antérieures à {limit}, car {reasons}."

    if len(overlap) < 2:
        message = "Moins de deux années communes : comparaison impossible."
        return empty, *labels, f"{message} {note}".strip()
    base_a = float(overlap["series_a_value"].iloc[0])
    base_b = float(overlap["series_b_value"].iloc[0])
    if base_a == 0 or base_b == 0:
        message = "La première valeur commune est nulle; l’index base 100 ne peut pas être calculé."
        return empty, *labels, f"{message} {note}".strip()

    overlap = overlap.drop(columns="_year").reset_index(drop=True)
    overlap["series_a_index"] = overlap["series_a_value"] / base_a * 100
    overlap["series_b_index"] = overlap["series_b_value"] / base_b * 100
    overlap["series_a_label"], overlap["series_b_label"] = labels
    return overlap, *labels, note
