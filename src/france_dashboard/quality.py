"""Validation rules for silver and gold observation tables."""

from __future__ import annotations

import math
import re

import pandas as pd

from .catalog import INDICATORS
from .countries import COUNTRIES, display_country_name
from .drees_pipeline import DREES_QUESTIONS
from .eurostat import MISSING_LABELS, explains_missing
from .international import ADDICTION_INDICATORS, INTERNATIONAL_INDICATORS
from .rsa_pipeline import RSA_YEARS
from .sector_pipeline import CAR_PRODUCTION_INDEX, SECTOR_INDICATORS, SECTOR_PARTITION, SECTOR_SHARE
from .sources import EUROSTAT_CONTEXT_SERIES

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
KEY_COLUMNS = [
    "indicator_id", "period", "geography_id", "category", "profile_dimension",
    "population_group", "nationality", "question_id",
]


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
    validate_rsa_observations(frame)


def validate_rsa_observations(frame: pd.DataFrame) -> None:
    """Validate France-only RSA coverage, profiles, trajectories, and provenance."""
    legacy_indicator_ids = {
        "rsa_covered_population_count",
        "rsa_covered_population_share",
        "rsa_recipient_profile_share",
    }
    trajectory_indicator_ids = {
        "rsa_minima_presence_years_10y_mean",
        "rsa_minima_continuous_seniority_10y_mean",
        "rsa_exit_share_1y",
    }
    indicator_ids = legacy_indicator_ids | trajectory_indicator_ids
    rows = frame[frame["indicator_id"].isin(indicator_ids)].copy()
    if rows.empty:
        return
    required = {
        "comparison_group", "source_entity", "comparability", "reference_type",
        "reference_date", "license", "measure_type", "population_group",
        "denominator", "denominator_year", "nationality", "count", "count_unit",
        "denominator_value", "profile_dimension", "category", "window_start",
        "window_end", "age_group", "source_series_id", "source_maturity",
    }
    missing = sorted(required.difference(rows.columns))
    if missing:
        raise ValueError("RSA observations are missing columns: " + ", ".join(missing))

    expected_common = (
        rows["geography_id"].eq("FR").all(),
        rows["geography_name"].eq("France").all(),
        rows["comparison_group"].eq("france").all(),
        rows["source_entity"].eq("France").all(),
        rows["comparability"].eq("national").all(),
        rows["nationality"].eq("all").all(),
        rows["status"].eq("published").all(),
        rows["license"].eq("Licence Ouverte v2.0 (Etalab)").all(),
        rows.apply(lambda row: row["reference_date"] == f"{row['period']}-12-31", axis=1).all(),
    )
    if not all(expected_common):
        raise ValueError("RSA observations have incompatible scope or provenance.")
    legacy = rows[rows["indicator_id"].isin(legacy_indicator_ids)]
    if (not legacy["reference_type"].eq("stock_31_december").all()
            or not legacy["period"].astype(str).isin(RSA_YEARS).all()):
        raise ValueError("RSA legacy observations have incompatible reference periods.")
    first_year = legacy["period"].astype(str).eq("2017")
    if (legacy.loc[first_year, "break_id"].ne("rsa_cnaf_2016_production_change").any()
            or legacy.loc[~first_year, "break_id"].fillna("").ne("").any()):
        raise ValueError("RSA observations do not preserve the 2016 CNAF break.")

    counts = rows[rows["indicator_id"].eq("rsa_covered_population_count")]
    expected_counts = (
        set(counts["period"].astype(str)) == set(RSA_YEARS),
        len(counts) == len(RSA_YEARS),
        counts["source_id"].eq("drees_rsa_national").all(),
        counts["unit"].eq("personnes couvertes").all(),
        counts["measure_type"].eq("count").all(),
        counts["population_group"].eq(
            "Allocataire, conjoint et personnes à charge couverts par le RSA"
        ).all(),
        counts["denominator"].eq("Aucun; dénombrement de personnes couvertes").all(),
        counts["denominator_value"].isna().all(),
        counts["profile_dimension"].fillna("").eq("").all(),
        counts["category"].fillna("").eq("").all(),
        counts["count_unit"].eq("personnes").all(),
    )
    count_values = pd.to_numeric(counts["value"], errors="coerce")
    count_copy = pd.to_numeric(counts["count"], errors="coerce")
    if (not all(expected_counts) or count_values.isna().any()
            or count_copy.isna().any() or not count_values.eq(count_copy).all()):
        raise ValueError("RSA covered-population observations have incompatible semantics.")

    shares = rows[rows["indicator_id"].eq("rsa_covered_population_share")]
    expected_shares = (
        set(shares["period"].astype(str)) == set(RSA_YEARS),
        len(shares) == len(RSA_YEARS),
        shares["source_id"].eq("drees_rsa_national").all(),
        shares["unit"].eq("% de la population résidente").all(),
        shares["measure_type"].eq("percentage").all(),
        shares["denominator_source_id"].eq("insee_population_monthly_rsa").all(),
        shares["denominator_year"].astype(str).eq(
            shares["period"].astype(int).add(1).astype(str)
        ).all(),
        shares.apply(
            lambda row: row["denominator_reference_date"]
            == f"{int(row['period']) + 1}-01-01",
            axis=1,
        ).all(),
    )
    share_values = pd.to_numeric(shares["value"], errors="coerce")
    share_counts = pd.to_numeric(shares["count"], errors="coerce")
    share_denominators = pd.to_numeric(shares["denominator_value"], errors="coerce")
    count_by_year = counts.set_index(counts["period"].astype(str))["value"]
    matching_counts = shares["period"].astype(str).map(count_by_year)
    shares_invalid = (
        share_values.isna().any()
        or share_counts.isna().any()
        or share_denominators.isna().any()
        or not share_values.between(0, 100).all()
        or not share_denominators.gt(0).all()
        or not share_counts.eq(pd.to_numeric(matching_counts, errors="coerce")).all()
        or ((share_counts / share_denominators * 100 - share_values).abs() > 1e-9).any()
        or shares["denominator_source_release"].fillna("").eq("").any()
        or shares["denominator_retrieved_at"].fillna("").eq("").any()
        or shares["denominator_status"].fillna("").eq("").any()
    )
    if not all(expected_shares) or shares_invalid:
        raise ValueError("RSA population-share observations have incompatible semantics.")

    profiles = rows[rows["indicator_id"].eq("rsa_recipient_profile_share")]
    expected_profiles = (
        set(profiles["period"].astype(str)) == set(RSA_YEARS),
        profiles["source_id"].eq("drees_rsa_profiles").all(),
        profiles["unit"].eq("% des adultes bénéficiaires du RSA").all(),
        profiles["measure_type"].eq("percentage").all(),
        profiles["population_group"].eq(
            "Adultes bénéficiaires du RSA (allocataires et conjoints)"
        ).all(),
        profiles["denominator"].eq(
            "Adultes bénéficiaires du RSA (allocataires et conjoints)"
        ).all(),
        profiles["denominator_year"].astype(str).eq(profiles["period"].astype(str)).all(),
        profiles["profile_dimension"].isin({"sex", "sex_and_family_configuration"}).all(),
        profiles["category"].fillna("").astype(str).str.strip().ne("").all(),
        profiles["count_unit"].eq("personnes").all(),
    )
    values = pd.to_numeric(profiles["value"], errors="coerce")
    profile_counts = pd.to_numeric(profiles["count"], errors="coerce")
    denominators = pd.to_numeric(profiles["denominator_value"], errors="coerce")
    numbers_invalid = (
        values.isna().any()
        or profile_counts.isna().any()
        or denominators.isna().any()
    )
    ranges_invalid = (
        not values.between(0, 100).all()
        or not denominators.gt(0).all()
    )
    ratios_invalid = (
        (profile_counts / denominators * 100 - values).abs() > 0.05
    ).any()
    if not all(expected_profiles) or numbers_invalid or ranges_invalid or ratios_invalid:
        raise ValueError("RSA profile observations have incompatible semantics.")

    expected_groups = {(year, dimension) for year in RSA_YEARS
                       for dimension in ("sex", "sex_and_family_configuration")}
    actual_groups = set()
    for (period, dimension), group in profiles.groupby(["period", "profile_dimension"]):
        actual_groups.add((str(period), str(dimension)))
        group_values = pd.to_numeric(group["value"], errors="coerce")
        group_counts = pd.to_numeric(group["count"], errors="coerce")
        group_denominators = pd.to_numeric(group["denominator_value"], errors="coerce")
        if (group_denominators.nunique() != 1 or abs(group_values.sum() - 100) > 0.05
                or abs(group_counts.sum() - group_denominators.iloc[0]) > 1000):
            raise ValueError("RSA profile categories do not form a complete distribution.")
    if actual_groups != expected_groups:
        raise ValueError("RSA profile observations are missing a year or dimension.")

    trajectories = rows[rows["indicator_id"].isin(trajectory_indicator_ids)]
    expected_series = {
        "rsa_minima_presence_years_10y_mean": (
            "traj05", "35-64 ans", "retrospective_year_end_window",
            "fins d'année moyennes avec un minimum social sur 10",
            "mean_year_end_count", tuple(str(year) for year in range(2016, 2025)), 10.0,
        ),
        "rsa_minima_continuous_seniority_10y_mean": (
            "traj06", "35-64 ans", "retrospective_year_end_window",
            "fins d'année consécutives moyennes avec un minimum social, maximum 10",
            "mean_year_end_count", tuple(str(year) for year in range(2016, 2025)), 10.0,
        ),
        "rsa_exit_share_1y": (
            "sor02", "17 ans et plus", "year_end_transition",
            "% des bénéficiaires du RSA à la fin de l'année précédente", "percentage",
            tuple(str(year) for year in range(2018, 2025)), 100.0,
        ),
    }
    for indicator_id, contract in expected_series.items():
        series_id, age_group, reference_type, unit, measure_type, years, maximum = contract
        series = trajectories[trajectories["indicator_id"].eq(indicator_id)]
        values = pd.to_numeric(series["value"], errors="coerce")
        is_exit = indicator_id == "rsa_exit_share_1y"
        starts = series["period"].astype(int).sub(1 if is_exit else 10).astype(str) + "-12-31"
        ends = series["period"].astype(int).sub(0 if is_exit else 1).astype(str) + "-12-31"
        population_group = (
            "Bénéficiaires du RSA âgés de 17 ans et plus au 31 décembre de l'année n-1"
            if is_exit else
            "Bénéficiaires du RSA âgés de 35 à 64 ans au 31 décembre de l'année n"
        )
        denominator_years = series["period"].astype(int).sub(1 if is_exit else 0).astype(str)
        expected_maturities = pd.Series(
            "fr6" if is_exit else "fr2_fr6", index=series.index
        )
        if not is_exit:
            expected_maturities.loc[series["period"].astype(str).eq("2016")] = "fr2"
        expected = (
            len(series) == len(years),
            set(series["period"].astype(str)) == set(years),
            series["source_id"].eq("drees_rsa_eniacrams_trajectories").all(),
            series["source_series_id"].eq(series_id).all(),
            series["age_group"].eq(age_group).all(),
            series["source_maturity"].eq(expected_maturities).all(),
            series["reference_type"].eq(reference_type).all(),
            series["unit"].eq(unit).all(),
            series["measure_type"].eq(measure_type).all(),
            series["window_start"].eq(starts).all(),
            series["window_end"].eq(ends).all(),
            series["population_group"].eq(population_group).all(),
            series["denominator"].eq(population_group).all(),
            series["denominator_year"].astype(str).eq(denominator_years).all(),
            series["notes"].fillna("").astype(str).str.strip().ne("").all(),
            series["break_id"].fillna("").eq("").all(),
        )
        if (not all(expected) or values.isna().any()
                or not values.between(0, maximum).all()):
            raise ValueError(f"RSA trajectory observations have incompatible semantics: {indicator_id}.")


def validate_survey_observations(frame: pd.DataFrame) -> None:
    """Validate source-specific survey lineage, periods, units and scope."""
    if "survey_id" not in frame:
        return
    rows = frame[frame["survey_id"].fillna("").astype(str).str.strip().ne("")]
    if rows.empty:
        return
    required = {
        "survey_id", "question_id", "question_wording", "collection_mode",
        "survey_institute", "commissioner", "response_basis", "unit",
    }
    drees_fields = {"fieldwork_start", "fieldwork_end", "sample_size"} if rows["survey_id"].eq("drees_barometer").any() else set()
    missing = sorted((required | drees_fields).difference(rows.columns))
    if missing:
        raise ValueError("Survey observations are missing columns: " + ", ".join(missing))
    for column in required - {"survey_institute"}:
        if rows[column].fillna("").astype(str).str.strip().eq("").any():
            raise ValueError(f"Survey observations contain an empty {column}.")
    if not rows["survey_id"].isin({"insee_camme", "drees_barometer"}).all() or not rows["geography_id"].eq("FR").all():
        raise ValueError("Survey observations contain an unsupported survey or geography.")
    camme = rows[rows["survey_id"].eq("insee_camme")]
    if not camme.empty:
        if camme["survey_institute"].fillna("").astype(str).str.strip().eq("").any():
            raise ValueError("Survey observations contain an empty survey_institute.")
        if not camme["period"].astype(str).str.fullmatch(r"\d{4}-(0[1-9]|1[0-2])").all():
            raise ValueError("Survey observations must use monthly period YYYY-MM.")
        if not camme["response_basis"].eq("balance").all():
            raise ValueError("Camme observations must retain the published opinion balance basis.")
        if not camme["collection_mode"].eq("telephone").all():
            raise ValueError("Camme observations must retain the documented telephone mode.")
        if not camme["unit"].eq("solde d’opinion (points)").all():
            raise ValueError("Camme observations contain an incompatible unit.")
    drees = rows[rows["survey_id"].eq("drees_barometer")]
    if not drees.empty:
        expected = (
            drees["period"].astype(str).isin({"2024", "2025"}).all(),
            drees["source_id"].eq("drees_barometer").all(),
            drees["unit"].eq("% de réponses pondérées").all(),
            drees["response_basis"].eq("weighted_percentage").all(),
            drees["collection_mode"].eq("face_a_face").all(),
            drees.apply(lambda row: row["indicator_id"] == DREES_QUESTIONS.get(
                row["question_id"], (None,))[0], axis=1).all(),
        )
        if not all(expected):
            raise ValueError("DREES observations have incompatible pilot metadata.")
        numbers = pd.to_numeric(drees["value"], errors="coerce")
        if numbers.isna().any() or not numbers.between(0, 100).all():
            raise ValueError("DREES percentage is missing or out of range.")
        bases = pd.to_numeric(drees["sample_size"], errors="coerce")
        if bases.isna().any() or not bases.gt(0).all():
            raise ValueError("DREES question base is missing or invalid.")
        recent = drees["period"].eq("2025")
        if (drees.loc[recent, "survey_institute"].ne("Ipsos bva").any()
                or drees.loc[recent, "fieldwork_start"].ne("2025-10-13").any()
                or drees.loc[recent, "fieldwork_end"].ne("2025-12-18").any()):
            raise ValueError("DREES 2025 methodology is inconsistent with its source.")
        if (drees.loc[~recent, "survey_institute"].fillna("").ne("").any()
                or drees.loc[~recent, "fieldwork_start"].fillna("").ne("").any()
                or drees.loc[~recent, "fieldwork_end"].fillna("").ne("").any()):
            raise ValueError("DREES 2025 methodology must not be applied to 2024.")


def validate_context_observations(frame: pd.DataFrame) -> None:
    """Validate the national context series: scope, units, ranges and visible breaks."""
    sources = {spec["indicator_id"]: source_id for source_id, spec in EUROSTAT_CONTEXT_SERIES.items()}
    sources["homicide_victims_rate"] = "ssmsi_regional_2025"
    rows = frame[frame["indicator_id"].isin(sources)]
    for indicator_id, series in rows.groupby("indicator_id"):
        values = pd.to_numeric(series["value"], errors="coerce")
        unit = INDICATORS[indicator_id]["unit"]
        # Inflation can be negative; every other unit here is bounded below by zero.
        lower = -100 if indicator_id == "hicp_inflation_rate" else 0
        upper = 100 if unit.startswith("%") else 120
        breaks = series["break_id"].fillna("").astype(str).ne("")
        flagged = series["status"].astype(str).str.contains("rupture")
        expected = (
            series["geography_id"].eq("FR").all(),
            series["source_id"].eq(sources[indicator_id]).all(),
            series["unit"].eq(unit).all(),
            series["period"].astype(str).str.fullmatch(r"(19|20)\d{2}").all(),
            values.notna().all(),
            values.between(lower, upper).all(),
            not (flagged & ~breaks).any(),
        )
        if not all(expected):
            raise ValueError(f"Context observations have incompatible semantics: {indicator_id}.")

    homicides = rows[rows["indicator_id"].eq("homicide_victims_rate")]
    if homicides.empty:
        return
    counts = pd.to_numeric(homicides["count"], errors="coerce")
    denominators = pd.to_numeric(homicides["denominator_value"], errors="coerce")
    differences = (counts / denominators * 100_000 - pd.to_numeric(homicides["value"])).abs()
    same_year = homicides["denominator_reference_date"].eq(homicides["period"].astype(str) + "-01-01")
    if not differences.le(1e-9).all() or not same_year.all():
        raise ValueError("Homicide rate does not match its count and same-year population.")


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


def validate_sector_observations(frame: pd.DataFrame) -> None:
    """Check the sector and car industry rows (PRD economy-sectors, D7).

    - every share equals its two inputs (``count`` / ``denominator_value``);
    - one total per country and year, shared by all its rows;
    - the ten A*10 sectors (without ``C`` and ``TOTAL``) add up to the total
      within 0.1 %;
    - a row without a value carries a source flag (confidential…);
    - the total is of the same year and source, and each indicator has one count unit.
    """
    rows = frame[frame["indicator_id"].isin(SECTOR_INDICATORS)]
    if rows.empty:
        return
    values = pd.to_numeric(rows["value"], errors="coerce")
    statuses = rows["status"].fillna("").astype(str)
    # A raw code is kept when one of its flags is unknown (eurostat_status): read its flags then.
    explained = statuses.str.contains("|".join(MISSING_LABELS)) | (
        statuses.str.fullmatch(r"[a-z]{1,5}") & statuses.ne("published") & statuses.map(explains_missing))
    silent = values.isna() & ~explained
    if silent.any():
        raise ValueError("Sector observations contain a missing value without a flag.")
    for indicator_id, series in rows.groupby("indicator_id"):
        if not series["unit"].eq(INDICATORS[indicator_id]["unit"]).all():
            raise ValueError(f"Sector observations have an unexpected unit: {indicator_id}.")
    index = rows[rows["indicator_id"].eq(CAR_PRODUCTION_INDEX)]
    index_values = pd.to_numeric(index["value"], errors="coerce").dropna()
    if not index["period"].astype(str).str.fullmatch(r"20\d{2}-(0[1-9]|1[0-2])").all() or (index_values <= 0).any():
        raise ValueError("Car production index rows must be monthly and positive.")

    shares = rows[~rows["indicator_id"].eq(CAR_PRODUCTION_INDEX)]
    shares = shares.assign(
        _value=pd.to_numeric(shares["value"], errors="coerce"),
        _part=pd.to_numeric(shares["count"], errors="coerce"),
        _total=pd.to_numeric(shares["denominator_value"], errors="coerce"),
    )
    if not shares["period"].astype(str).str.fullmatch(r"(19|20)\d{2}").all():
        raise ValueError("Sector share rows must be annual.")
    same_year = shares["denominator_year"].astype(str).eq(shares["period"].astype(str))
    same_source = shares["denominator_source_id"].astype(str).eq(shares["source_id"].astype(str))
    if not (same_year.all() and same_source.all()):
        raise ValueError("A sector share uses a total of another year or source.")
    if (shares.groupby("indicator_id")["count_unit"].nunique() > 1).any():
        raise ValueError("A sector indicator mixes count units.")
    for (geography_id, period), group in shares[shares["indicator_id"].eq(SECTOR_SHARE)].groupby(
            ["geography_id", "period"]):
        present = set(group["category"]) & set(SECTOR_PARTITION)
        if group["_value"].notna().any() and present != set(SECTOR_PARTITION):
            raise ValueError(f"The A*10 sectors of {geography_id} {period} are incomplete.")
    published = shares.dropna(subset=["_value"])
    rebuilt = published["_part"] / published["_total"] * 100
    if not (rebuilt - published["_value"]).abs().le(1e-9).all() or not published["_value"].between(0, 100).all():
        raise ValueError("A sector share does not match its value and total.")
    for (indicator_id, geography_id, period), group in published.groupby(["indicator_id", "geography_id", "period"]):
        if group["_total"].nunique() != 1:
            raise ValueError(f"Sector shares of {indicator_id} {geography_id} {period} use different totals.")
        if indicator_id != SECTOR_SHARE:
            continue
        partition = group[group["category"].isin(SECTOR_PARTITION)]
        if partition["category"].nunique() == len(SECTOR_PARTITION) == len(partition):
            total = group["_total"].iloc[0]
            if abs(partition["_part"].sum() - total) > total * 0.001:
                raise ValueError(f"The A*10 sectors of {geography_id} {period} do not add up to the total.")
