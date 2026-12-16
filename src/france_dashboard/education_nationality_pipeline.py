"""Aggregate Insee census nationality data into school-age proxy indicators."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from .catalog import REGIONS

SOURCE_ID = "insee_rp2021_individuals"
SOURCE_URL = "https://static.data.gouv.fr/resources/recensement-de-la-population-fichiers-detail-individus-localises-au-canton-ou-ville-2020-1/20250211-164757/rp2021-indcvi.parquet"
SOURCE_DATASET_URL = "https://www.data.gouv.fr/datasets/recensement-de-la-population-fichiers-detail-individus-localises-au-canton-ou-ville"
SOURCE_RELEASE = "Recensement de la population 2021"
REQUIRED_COLUMNS = {"INATC", "ETUD", "AGEREV", "IPONDI", "REGION"}
AGE_GROUPS = {
    "education_primary_age_foreign_share": (6, 10, "Âge du primaire (6–10 ans)"),
    "education_lower_secondary_age_foreign_share": (11, 14, "Âge du collège (11–14 ans)"),
}
NOTES = (
    "Proxy d'âge calculé avec le recensement Insee 2021 : le fichier ne précise pas le niveau scolaire. "
    "La nationalité est actuelle (française/étrangère), et la géographie est celle du domicile, non de l'école. "
    "Le fichier couvre 17 régions, sans Mayotte. "
    "Instantané 2021, pas une série annuelle; aucune origine ethnique, langue ou nationalité détaillée n'est déduite."
)


def _number_column(frame: pd.DataFrame, name: str) -> pd.Series:
    """Parse a required numeric source column without silently accepting bad values."""
    values = pd.to_numeric(frame[name], errors="coerce")
    invalid = frame[name].notna() & values.isna()
    if invalid.any():
        raise ValueError(f"Insee census column {name} contains non-numeric values.")
    return values


def _geography_code(values: pd.Series) -> pd.Series:
    """Normalize numeric region codes without discarding missing values."""
    codes = values.astype("string").str.strip().str.replace(r"\.0$", "", regex=True)
    numeric = codes.str.fullmatch(r"\d+").fillna(False)
    return codes.where(~numeric, codes.str.zfill(2))


def _read_source_path(raw_root: Path) -> tuple[Path | None, dict[str, Any]]:
    manifest_path = raw_root / "manifest.json"
    if not manifest_path.exists():
        return None, {}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    metadata = manifest.get("sources", {}).get(SOURCE_ID, {})
    relative_path = metadata.get("path")
    if not relative_path:
        return None, metadata
    path = raw_root / relative_path
    return (path, metadata) if path.is_file() else (None, metadata)


def _aggregate_group(
    group: pd.DataFrame,
    indicator_id: str,
    label: str,
    geography_id: str,
    geography_name: str,
    metadata: dict[str, Any],
) -> dict[str, Any] | None:
    if group.empty:
        return None
    denominator = float(group["_weight"].sum())
    if denominator <= 0:
        return None
    numerator = float(group.loc[group["_foreign"], "_weight"].sum())
    return {
        "indicator_id": indicator_id,
        "period": "2021",
        "geography_id": geography_id,
        "geography_name": geography_name,
        "value": numerator / denominator * 100,
        "unit": "% des enfants scolarisés du groupe d'âge",
        "denominator": "population pondérée scolarisée du groupe d'âge",
        "denominator_year": "2021",
        "denominator_value": denominator,
        "population_group": label,
        "source_id": SOURCE_ID,
        "source_release": metadata.get("source_release", SOURCE_RELEASE),
        "retrieved_at": metadata.get("retrieved_at", "not recorded"),
        "status": "proxy d'âge; géographie de résidence",
        "break_id": "",
        "notes": NOTES,
        "count": numerator,
        "count_unit": "population pondérée de nationalité étrangère",
    }


def aggregate_education_nationality(frame: pd.DataFrame) -> pd.DataFrame:
    """Return national and regional weighted age-proxy shares.

    Input is a small DataFrame with the five required source columns. This pure function
    enables tests without downloading or retaining individual-level records.
    """
    missing = REQUIRED_COLUMNS.difference(frame.columns)
    if missing:
        raise ValueError("Insee census file is missing columns: " + ", ".join(sorted(missing)))
    values = frame[list(REQUIRED_COLUMNS)].copy()
    for column in ("INATC", "ETUD", "AGEREV", "IPONDI"):
        values[column] = _number_column(values, column)
    if (values["IPONDI"].dropna() < 0).any():
        raise ValueError("Insee census weights IPONDI must not be negative.")
    if not values["INATC"].dropna().isin([1, 2]).all():
        raise ValueError("Unexpected INATC modality; expected 1 (French) or 2 (foreign).")
    if not values["ETUD"].dropna().isin([1, 2]).all():
        raise ValueError("Unexpected ETUD modality; expected 1 (yes) or 2 (no).")

    values = values[
        values["ETUD"].eq(1)
        & values["AGEREV"].notna()
        & values["IPONDI"].notna()
    ].copy()
    values["_weight"] = values["IPONDI"]
    values["_foreign"] = values["INATC"].eq(2)
    values["_region"] = _geography_code(values["REGION"])

    records: list[dict[str, Any]] = []
    for indicator_id, (minimum_age, maximum_age, label) in AGE_GROUPS.items():
        age_rows = values[values["AGEREV"].between(minimum_age, maximum_age)]
        national = _aggregate_group(age_rows, indicator_id, label, "FR", "France", {})
        if national:
            records.append(national)
        for region_id, group in age_rows.groupby("_region", sort=True):
            if region_id in {"<NA>", "00"}:
                continue
            record = _aggregate_group(
                group, indicator_id, label, "REG-" + region_id,
                REGIONS.get(region_id, f"Région {region_id}"), {},
            )
            if record:
                records.append(record)

    return pd.DataFrame(records)


def load_education_nationality_series(raw_root: Path = Path("data/bronze")) -> list[pd.DataFrame]:
    """Read only required Parquet columns, then retain aggregated observations."""
    path, metadata = _read_source_path(raw_root)
    if path is None:
        return []
    frame = pd.read_parquet(path, columns=sorted(REQUIRED_COLUMNS))
    result = aggregate_education_nationality(frame)
    if result.empty:
        raise ValueError("Insee census file produced no enrolled children in the target age groups.")
    result["source_release"] = metadata.get("source_release", SOURCE_RELEASE)
    result["retrieved_at"] = metadata.get("retrieved_at", "not recorded")
    return [result]
