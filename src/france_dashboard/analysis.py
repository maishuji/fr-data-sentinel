"""Descriptive time-series comparisons; this module does not estimate causality."""

from __future__ import annotations

import pandas as pd

from .catalog import INDICATORS


def build_comparison_frame(
    indicators: pd.DataFrame,
    migration_indicator: str,
    outcome_indicator: str,
    crime_category: str = "Homicides",
    geography_id: str = "FR",
    crime_measure: str = "rate",
) -> tuple[pd.DataFrame, str, str, str]:
    """Return exact-year overlaps indexed to 100 at the first common observation."""
    empty = pd.DataFrame()
    migration_label = INDICATORS[migration_indicator]["label"]
    if outcome_indicator == "recorded_safety":
        outcome_label = crime_category
    else:
        outcome_label = INDICATORS[outcome_indicator]["label"]
    if indicators.empty or "indicator_id" not in indicators:
        return empty, migration_label, outcome_label, "Aucune donnée locale préparée."

    migration = indicators[
        indicators["indicator_id"].eq(migration_indicator) & indicators["geography_id"].eq("FR")
    ].copy()
    if "break_id" not in migration:
        migration["break_id"] = ""
    migration = migration[
        ["period", "value", "unit", "source_id", "source_release", "retrieved_at", "status", "break_id", "notes"]
    ]
    migration = migration.rename(
        columns={
            "value": "migration_value",
            "unit": "migration_unit",
            "source_id": "migration_source_id",
            "source_release": "migration_source_release",
            "retrieved_at": "migration_retrieved_at",
            "status": "migration_status",
            "break_id": "migration_break_id",
            "notes": "migration_notes",
        }
    )
    migration["period"] = migration["period"].astype(str)
    break_rows = migration[migration["migration_break_id"].fillna("").astype(str).ne("")].copy()
    break_note = ""
    if not break_rows.empty:
        break_years = pd.to_numeric(break_rows["period"], errors="coerce").dropna()
        if not break_years.empty:
            break_start = int(break_years.min())
            migration = migration[pd.to_numeric(migration["period"], errors="coerce").lt(break_start)]
            break_note = (
                f"Comparaison limitée aux années antérieures à {break_start}, "
                f"car la série « {migration_label} » signale une rupture en {break_start}."
            )

    outcome_rows = indicators[indicators["indicator_id"].eq(outcome_indicator)].copy()
    if outcome_indicator == "recorded_safety":
        outcome_rows = outcome_rows[
            outcome_rows["category"].eq(crime_category) & outcome_rows["geography_id"].eq(geography_id)
        ]
        if crime_measure == "count":
            outcome_rows["outcome_value"] = outcome_rows["count"]
            outcome_rows["outcome_unit"] = outcome_rows["count_unit"]
        else:
            outcome_rows["outcome_value"] = outcome_rows["value"]
            outcome_rows["outcome_unit"] = outcome_rows["unit"]
    else:
        outcome_rows = outcome_rows[outcome_rows["geography_id"].eq("FR")]
        outcome_rows["outcome_value"] = outcome_rows["value"]
        outcome_rows["outcome_unit"] = outcome_rows["unit"]
    outcome = outcome_rows[
        ["period", "outcome_value", "outcome_unit", "source_id", "source_release", "retrieved_at", "status", "notes"]
    ].copy()
    outcome = outcome.rename(
        columns={
            "source_id": "outcome_source_id",
            "source_release": "outcome_source_release",
            "retrieved_at": "outcome_retrieved_at",
            "status": "outcome_status",
            "notes": "outcome_notes",
        }
    )

    if migration.empty or outcome.empty:
        return empty, migration_label, outcome_label, "Une des deux séries n’est pas disponible."
    outcome["period"] = outcome["period"].astype(str)
    overlap = migration.merge(outcome, on="period", how="inner", validate="one_to_one")
    overlap["_sort_year"] = pd.to_numeric(overlap["period"], errors="coerce")
    overlap = overlap.dropna(subset=["_sort_year"]).sort_values("_sort_year").drop(columns="_sort_year")
    overlap = overlap.dropna(subset=["migration_value", "outcome_value"])
    if len(overlap) < 2:
        message = "Moins de deux années communes : comparaison impossible."
        if break_note:
            message = f"{message} {break_note}"
        return empty, migration_label, outcome_label, message

    migration_base = float(overlap["migration_value"].iloc[0])
    outcome_base = float(overlap["outcome_value"].iloc[0])
    if migration_base == 0 or outcome_base == 0:
        message = "La première valeur commune est nulle; l’index base 100 ne peut pas être calculé."
        if break_note:
            message = f"{message} {break_note}"
        return empty, migration_label, outcome_label, message

    overlap["migration_index"] = overlap["migration_value"] / migration_base * 100
    overlap["outcome_index"] = overlap["outcome_value"] / outcome_base * 100
    overlap["migration_label"] = migration_label
    if outcome_indicator == "recorded_safety":
        overlap["outcome_label"] = f"{outcome_label} — {overlap['outcome_unit'].iloc[0]}"
    else:
        overlap["outcome_label"] = outcome_label
    return overlap.reset_index(drop=True), migration_label, str(overlap["outcome_label"].iloc[0]), break_note
