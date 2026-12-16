"""Descriptive time-series comparisons; this module does not estimate causality."""

from __future__ import annotations

import pandas as pd

from .catalog import INDICATORS

DIFFERENT_DEFINITION = "définition différente"
SAFETY_INDICATOR = "recorded_safety"
HOMICIDE_CATEGORY = "Homicides"
HOMICIDE_RATE_INDICATOR = "homicide_victims_rate"
SAFETY_NATIONALITY_INDICATOR = "recorded_safety_nationality"
FOREIGN_POPULATION_INDICATOR = "foreign_population_share"
RESIDENT_POPULATION_LABEL = "Part des étrangers dans la population résidente (Insee)"
SAME_SERIES_MESSAGE = "Les séries A et B sont identiques : choisissez deux séries différentes pour les comparer."

_SERIES_COLUMNS = ("unit", "source_id", "source_release", "retrieved_at", "status", "break_id", "notes")


def definition_changes(rows: pd.DataFrame) -> pd.Series:
    """Flag where the source starts or stops reporting a different definition.

    Rows must be in chronological order. The first row never counts as a change.
    """
    if "status" not in rows:
        return pd.Series(False, index=rows.index)
    different = rows["status"].fillna("").astype(str).str.contains(DIFFERENT_DEFINITION)
    changes = different.ne(different.shift(fill_value=False))
    if len(changes):
        changes.iloc[0] = False
    return changes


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
    rows = rows.sort_values("period")
    rows["definition_change"] = definition_changes(rows)
    rows = rows[["period", "value", *_SERIES_COLUMNS, "definition_change"]]
    return rows.rename(columns={column: f"{prefix}_{column}" for column in ("value", *_SERIES_COLUMNS, "definition_change")}), label


def _first_break(rows: pd.DataFrame, prefix: str, first_common_year: int) -> tuple[int, str] | None:
    """Return the first break or definition change after the base year."""
    years = pd.to_numeric(rows["period"], errors="coerce")
    flagged = rows[f"{prefix}_break_id"].ne("")
    candidates = years[(flagged | rows[f"{prefix}_definition_change"]) & years.gt(first_common_year)]
    if candidates.empty:
        return None
    position = candidates.idxmin()
    return int(candidates[position]), "une rupture" if flagged[position] else "un changement de définition"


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
    or change of definition flagged by either series after the base year.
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
            (*found, label)
            for rows, prefix, label in ((rows_a, "series_a", labels[0]), (rows_b, "series_b", labels[1]))
            if (found := _first_break(rows, prefix, first_year)) is not None
        ]
        if breaks:
            limit = min(year for year, _, _ in breaks)
            overlap = overlap[overlap["_year"].lt(limit)]
            reasons = " et ".join(f"la série « {label} » signale {kind} en {year}" for year, kind, label in breaks)
            note = f"Comparaison limitée aux années antérieures à {limit}, car {reasons}."

    if len(overlap) < 2:
        message = "Moins de deux années communes : comparaison impossible."
        return empty, *labels, f"{message} {note}".strip()
    base_a = float(overlap["series_a_value"].iloc[0])
    base_b = float(overlap["series_b_value"].iloc[0])
    if base_a == 0 or base_b == 0:
        message = "La première valeur commune est nulle; l’index base 100 ne peut pas être calculé."
        return empty, *labels, f"{message} {note}".strip()

    overlap = overlap.drop(columns=["_year", "series_a_definition_change", "series_b_definition_change"]).reset_index(drop=True)
    overlap["series_a_index"] = overlap["series_a_value"] / base_a * 100
    overlap["series_b_index"] = overlap["series_b_value"] / base_b * 100
    overlap["series_a_label"], overlap["series_b_label"] = labels
    return overlap, *labels, note


def recorded_safety_rows(indicators: pd.DataFrame, category: str, geography_id: str, measure: str) -> pd.DataFrame:
    """Return the rows shared by the recorded-crime chart and its CSV export.

    Homicide rates are per 100,000 inhabitants. France uses the national series
    with its own population denominator; a regional rate, published per 1,000, is
    multiplied by 100 and keeps the published value in ``source_value``.
    """
    if indicators.empty or "indicator_id" not in indicators:
        return pd.DataFrame()
    homicide_rate = category == HOMICIDE_CATEGORY and measure == "rate"
    if homicide_rate and geography_id == "FR":
        national = indicators[indicators["indicator_id"].eq(HOMICIDE_RATE_INDICATOR) & indicators["geography_id"].eq("FR")]
        if not national.empty:
            return national.sort_values("period").assign(category=category)
    rows = indicators[
        indicators["indicator_id"].eq(SAFETY_INDICATOR)
        & indicators["category"].eq(category)
        & indicators["geography_id"].eq(geography_id)
    ].sort_values("period").copy()
    if measure == "count":
        rows["value"], rows["unit"] = rows["count"], rows["count_unit"]
    elif homicide_rate:
        rows["source_value"], rows["source_unit"] = rows["value"], rows["unit"]
        rows["value"] = (rows["value"] * 100).round(10)
        rows["unit"] = rows["unit"].str.replace("pour 1 000 ", "pour 100 000 ", regex=False)
    return rows


def safety_nationality_rows(
    indicators: pd.DataFrame, category: str, population_group: str | None = None
) -> pd.DataFrame:
    """Return national counts by nationality; ``None`` keeps both population groups.

    Values of cells that the source does not release stay missing.
    """
    if indicators.empty or "indicator_id" not in indicators:
        return pd.DataFrame()
    rows = indicators[
        indicators["indicator_id"].eq(SAFETY_NATIONALITY_INDICATOR)
        & indicators["category"].eq(category)
        & indicators["geography_id"].eq("FR")
    ].copy()
    if population_group is not None:
        rows = rows[rows["population_group"].eq(population_group)]
    withheld = rows["status"].ne("published")
    rows.loc[withheld, [column for column in ("value", "count") if column in rows]] = float("nan")
    rows["_year"] = pd.to_numeric(rows["period"], errors="coerce")
    return rows.sort_values(["population_group", "nationality", "_year"]).reset_index(drop=True)


def foreign_share_rows(
    indicators: pd.DataFrame, category: str, population_group: str | None = None
) -> pd.DataFrame:
    """Return foreign / (French + foreign) shares plus the resident-population context.

    A share exists only when both counts are published for the same year,
    category and population group. Context values are exact-year matches: years
    without an Insee value have no context row.
    """
    counts = safety_nationality_rows(indicators, category, population_group)
    if counts.empty:
        return pd.DataFrame()
    years = sorted(counts["period"].unique())
    records = []
    for group, group_rows in counts.groupby("population_group"):
        by_cell = group_rows.set_index(["period", "nationality"])["value"]
        source = group_rows.iloc[-1]
        for period in years:
            french = by_cell.get((period, "Française"), float("nan"))
            foreign = by_cell.get((period, "Étrangère"), float("nan"))
            total = french + foreign
            available = pd.notna(total) and total > 0
            records.append(
                {
                    "period": period,
                    "geography_id": "FR",
                    "geography_name": "France",
                    "category": category,
                    "population_group": group,
                    "measure": "Part des personnes étrangères",
                    "value": foreign / total * 100 if available else float("nan"),
                    "unit": "%",
                    "foreign_count": foreign,
                    "french_count": french,
                    "denominator": "personnes françaises + étrangères",
                    "denominator_value": total if available else float("nan"),
                    "source_id": source["source_id"],
                    "source_release": source["source_release"],
                    "retrieved_at": source["retrieved_at"],
                    "status": "calculé" if available else "non calculé : valeur non publiée ou total nul",
                    "break_id": "",
                    "notes": source["notes"],
                }
            )
    context = indicators[
        indicators["indicator_id"].eq(FOREIGN_POPULATION_INDICATOR)
        & indicators["geography_id"].eq("FR")
        & indicators["period"].astype(str).isin(years)
    ]
    for _, row in context.sort_values("period").iterrows():
        records.append(
            {
                "period": str(row["period"]),
                "geography_id": "FR",
                "geography_name": "France",
                "category": "",
                "population_group": RESIDENT_POPULATION_LABEL,
                "measure": INDICATORS[FOREIGN_POPULATION_INDICATOR]["label"],
                "value": row["value"],
                "unit": "%",
                "denominator": "population résidente",
                "source_id": row["source_id"],
                "source_release": row["source_release"],
                "retrieved_at": row["retrieved_at"],
                "status": row["status"],
                "break_id": row.get("break_id", ""),
                "notes": row["notes"],
            }
        )
    shares = pd.DataFrame(records)
    shares["break_id"] = shares["break_id"].fillna("")
    return shares
