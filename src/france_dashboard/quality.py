"""Validation rules for silver and gold observation tables."""

from __future__ import annotations

import math

import pandas as pd

REQUIRED_COLUMNS = {
    "indicator_id",
    "period",
    "geography_id",
    "geography_name",
    "value",
    "unit",
    "source_id",
    "source_release",
    "retrieved_at",
    "status",
    "break_id",
    "notes",
}
KEY_COLUMNS = ["indicator_id", "period", "geography_id", "category", "population_group", "nationality"]


def validate_observations(frame: pd.DataFrame) -> None:
    """Raise ``ValueError`` when an observation table violates its contract.

    Missing values are allowed for measures where the publisher suppresses or
    does not report a value. Structural lineage fields and negative counts or
    denominators are rejected because they make the row impossible to interpret.
    """
    missing_columns = sorted(REQUIRED_COLUMNS.difference(frame.columns))
    if missing_columns:
        raise ValueError(f"Observation table is missing required columns: {', '.join(missing_columns)}")

    for column in ("indicator_id", "period", "geography_id", "source_id"):
        if frame[column].fillna("").astype(str).str.strip().eq("").any():
            raise ValueError(f"Observation table contains an empty {column}.")

    duplicate_key_columns = [column for column in KEY_COLUMNS if column in frame.columns]
    if frame.duplicated(duplicate_key_columns).any():
        duplicate = frame.loc[frame.duplicated(duplicate_key_columns, keep=False), duplicate_key_columns].iloc[0].to_dict()
        raise ValueError(f"Observation table contains a duplicate key: {duplicate}")

    for column in ("value", "count", "denominator_value"):
        if column not in frame:
            continue
        numeric = pd.to_numeric(frame[column], errors="coerce").dropna()
        if not numeric.map(math.isfinite).all():
            raise ValueError(f"Observation table contains a non-finite {column}.")
        if column in {"count", "denominator_value"} and (numeric < 0).any():
            raise ValueError(f"Observation table contains a negative {column}.")
