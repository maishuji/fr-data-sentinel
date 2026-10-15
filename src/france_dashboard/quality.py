"""Validation rules for silver and gold observation tables."""

from __future__ import annotations

import math
import re

import pandas as pd

from .countries import COUNTRIES, display_country_name
from .international import ADDICTION_INDICATORS, INTERNATIONAL_INDICATORS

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
KEY_COLUMNS = ["indicator_id", "period", "geography_id", "category", "population_group", "nationality", "question_id"]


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

    validate_survey_observations(frame)


def validate_survey_observations(frame: pd.DataFrame) -> None:
    """Validate survey-specific lineage and monthly period semantics."""
    if "survey_id" not in frame:
        return
    rows = frame[frame["survey_id"].fillna("").astype(str).str.strip().ne("")]
    if rows.empty:
        return
    required = {
        "survey_id", "question_id", "question_wording", "collection_mode",
        "survey_institute", "commissioner", "response_basis", "unit",
    }
    missing = sorted(required.difference(rows.columns))
    if missing:
        raise ValueError("Survey observations are missing columns: " + ", ".join(missing))
    for column in required:
        if rows[column].fillna("").astype(str).str.strip().eq("").any():
            raise ValueError(f"Survey observations contain an empty {column}.")
    if not rows["survey_id"].eq("insee_camme").all() or not rows["geography_id"].eq("FR").all():
        raise ValueError("Survey observations contain an unsupported survey or geography.")
    if not rows["period"].astype(str).str.fullmatch(r"\d{4}-(0[1-9]|1[0-2])").all():
        raise ValueError("Survey observations must use monthly period YYYY-MM.")
    if not rows["response_basis"].eq("balance").all():
        raise ValueError("Camme observations must retain the published opinion balance basis.")
    if not rows["collection_mode"].eq("telephone").all():
        raise ValueError("Camme observations must retain the documented telephone mode.")
    if not rows["unit"].eq("solde d’opinion (points)").all():
        raise ValueError("Camme observations contain an incompatible unit.")


def validate_international_observations(frame: pd.DataFrame) -> None:
    """Validate the stricter country-level contract used by the international view."""
    if "comparison_group" not in frame:
        return
    rows = frame[frame["comparison_group"].eq("international")].copy()
    if rows.empty:
        return

    required_columns = {"source_entity", "comparability", "reference_type"}
    missing_columns = sorted(required_columns.difference(rows.columns))
    if missing_columns:
        raise ValueError(f"International observations are missing required columns: {', '.join(missing_columns)}")

    for column in ("source_entity", "comparability", "reference_type"):
        if rows[column].fillna("").astype(str).str.strip().eq("").any():
            raise ValueError(f"International observations contain an empty {column}.")

    unknown_countries = sorted(set(rows["geography_id"].astype(str)) - set(COUNTRIES))
    if unknown_countries:
        raise ValueError(f"International observations contain unknown countries: {', '.join(unknown_countries)}")

    duplicate_columns = ["indicator_id", "period", "geography_id"]
    if rows.duplicated(duplicate_columns).any():
        duplicate = rows.loc[rows.duplicated(duplicate_columns, keep=False), duplicate_columns].iloc[0].to_dict()
        raise ValueError(f"International observations contain a duplicate key: {duplicate}")

    invalid_comparability = set(rows["comparability"].astype(str)) - {"comparable", "limited", "not_comparable"}
    if invalid_comparability:
        raise ValueError(f"International observations contain invalid comparability values: {sorted(invalid_comparability)}")

    for _, row in rows.iterrows():
        indicator_id = str(row["indicator_id"])
        indicator = INTERNATIONAL_INDICATORS.get(indicator_id)
        if indicator is None:
            raise ValueError(f"International observations contain an unknown indicator: {indicator_id}")
        if str(row["unit"]) != indicator["unit"]:
            raise ValueError(f"International observation has the wrong unit for {indicator_id}.")
        expected_name = display_country_name(str(row["geography_id"]), str(row["source_entity"]))
        if str(row["geography_name"]) != expected_name:
            raise ValueError(f"International observation has an inconsistent country label for {indicator_id}.")
        if indicator_id in ADDICTION_INDICATORS:
            _validate_addiction_observation(row, ADDICTION_INDICATORS[indicator_id])
        value = pd.to_numeric(pd.Series([row["value"]]), errors="coerce").iloc[0]
        if pd.isna(value):
            continue
        if indicator_id not in {
                    "international_gdp_growth", "international_inflation",
                    "international_natural_change", "international_natural_change_rate",
                } and value < 0:
            raise ValueError(f"International observation contains a negative value for {indicator_id}.")


def _addiction_number(value, percentage):
    if value is None or (not isinstance(value, str) and pd.isna(value)) or value == "":
        return None
    if isinstance(value, bool):
        raise ValueError("Addiction observations cannot contain boolean measures.")
    try:
        numeric = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError("Addiction observations contain an invalid numeric measure.") from error
    if not math.isfinite(numeric) or numeric < 0 or (percentage and numeric > 100):
        raise ValueError("Addiction observations contain an out-of-range measure.")
    return numeric


def _validate_addiction_observation(row, indicator):
    """Reject incompatible health populations, sources and uncertainty bounds."""
    for field in ("denominator", "population_group", "reference_type", "source_id", "comparability", "measure_type"):
        if row.get(field) != indicator[field]:
            raise ValueError(f"Addiction observation has an incompatible {field}.")
    if "geographies" in indicator:
        if row["geography_id"] not in indicator["geographies"]:
            raise ValueError("Addiction observation has an incompatible country/source profile.")
    else:
        taiwan_context = indicator["source_id"] == "taiwan_hpa_smoking"
        if (row["geography_id"] == "TW") != taiwan_context:
            raise ValueError("Addiction observation has an incompatible country/source profile.")
    if re.fullmatch(r"20\d{2}", str(row["period"])) is None:
        raise ValueError("Addiction observation must have a reference year since 2000.")
    if re.search(r"project|forecast", str(row.get("status", "")), flags=re.IGNORECASE):
        raise ValueError("Addiction projections cannot enter the historical view.")
    percentage = indicator["measure_type"] == "percentage"
    value, lower, upper = (
        _addiction_number(row.get(field), percentage)
        for field in ("value", "value_lower", "value_upper")
    )
    if lower is not None and upper is not None and lower > upper:
        raise ValueError("Addiction uncertainty bounds must be ordered.")
    if value is not None and ((lower is not None and lower > value) or (upper is not None and value > upper)):
        raise ValueError("Addiction uncertainty bounds must enclose the estimate.")
