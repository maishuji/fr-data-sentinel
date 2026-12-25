"""Build the housing aggregates (Silver) and their Gold rows (housing PRD, M3).

Prices come from the DGFiP DVF files (ADR 0002, 0003), the property tax from
the DGFiP REI (ADR 0004) and the revaluation coefficient from the Eurostat
HICP (ADR 0007). Raw DVF is read here only: the Silver files hold aggregates
with their counts, never a sale (ADR 0006).

Reading the REI workbooks of 2020 to 2022 takes about a minute each, so the
Silver aggregates are rebuilt only when a Bronze input changes.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import zipfile
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, Iterable, Iterator

import pandas as pd

from .catalog import REGIONS
from .housing_pipeline import (
    BOUNDARIES_SOURCE_ID, DVF_EXCLUDED_DEPARTMENTS, DVF_SOURCE_ID, HICP_SOURCE_ID, REI_SOURCE_ID,
    _SHEET_NS, _unescape, hicp_november_values,
)

SILVER_SCHEMA = "housing-aggregates-v1"
PRICE_YEARS = tuple(range(2022, 2026))  # full years only (PRD D3)
TAX_YEARS = tuple(range(2022, 2026))
TAX_BASE_YEAR = 2022
MIN_SALES = 30  # publish from 30 sales (ADR 0003)
LOW_SALES = 100  # flag under 100 sales
MIN_SALE_VALUE = 1_000
KINDS = {"Maison": "house", "Appartement": "apartment"}
COMMERCIAL = "Local industriel. commercial ou assimilé"

# Values published in the finance laws (ADR 0007): a computed value that
# differs fails the build.
PUBLISHED_COEFFICIENTS = {2022: 1.034, 2023: 1.071, 2024: 1.039, 2025: 1.017, 2026: 1.008}
COEFFICIENT_YEARS = tuple(sorted(PUBLISHED_COEFFICIENTS))

# TFPB beneficiaries after the 2021 reform (the department share moved to the
# communes): commune, syndicats, EPCI, TSE, TSE autres, GEMAPI.
REI_RATE_CODES = ("E12", "E22", "E32", "E52", "E52A", "E52gGEMAPI")
REI_AMOUNT_CODES = ("E13", "E23", "E33", "E53", "E53A", "E53gGEMAPI")
REI_BASE_CODE = "E11"
# Saint-Barthélemy and Saint-Martin are collectivités, not departments.
REI_EXCLUDED_DEPARTMENTS = frozenset({"977", "978"})
# 2021 continuity test (ADR 0004): the 2020 rate rebuilt by the DGFiP
# (E12VOTE_2020) must match the 2020 commune + department rates. Measured on
# the real files: 98.0 % of communes match to 0.001 point and 99.7 % to
# 0.05 point; the rest are merged communes ("communes nouvelles").
CONTINUITY_TOLERANCE_POINTS = 0.05
CONTINUITY_MIN_SHARE = 0.99
# Communes present in every tax year must carry most of the 2022 base.
TAX_MIN_BASE_COVERAGE = 0.995

FRANCE_ID, FRANCE_NAME = "FR", "France"
FRANCE_DVF_ID, FRANCE_DVF_NAME = "FRANCE-DVF", "France hors Alsace, Moselle et Mayotte"

PRICE_INDICATORS = {
    ("house", "median"): "housing_house_median_price",
    ("house", "median_m2"): "housing_house_median_price_m2",
    ("house", "mean"): "housing_house_mean_price",
    ("apartment", "median"): "housing_apartment_median_price",
    ("apartment", "median_m2"): "housing_apartment_median_price_m2",
    ("apartment", "mean"): "housing_apartment_mean_price",
}
TAX_INDICATORS = {
    "owner_index": "housing_tfpb_owner_index",
    "rate_index": "housing_tfpb_rate_index",
    "average_rate": "housing_tfpb_average_rate",
}
COEFFICIENT_INDICATOR = "housing_revaluation_coefficient"
HOUSING_INDICATORS = frozenset(PRICE_INDICATORS.values()) | frozenset(TAX_INDICATORS.values()) | {
    COEFFICIENT_INDICATOR}

DVF_COLUMNS_READ = (
    "No disposition", "Date mutation", "Nature mutation", "Valeur fonciere", "Code departement",
    "Code commune", "1er lot", "Type local", "Surface reelle bati", "Nombre pieces principales",
)
# One sale (mutation): the raw file has no identifier (source audit, section 1).
MUTATION_KEY = (
    "Date mutation", "Nature mutation", "Valeur fonciere", "Code departement", "Code commune",
    "No disposition",
)
# One property inside a sale: a sale repeats a property on several lines.
PROPERTY_KEY = ("Type local", "Surface reelle bati", "Nombre pieces principales", "1er lot")


# --- Bronze access -------------------------------------------------------------------------

def _manifest_sources(raw_root: Path) -> dict[str, Any]:
    path = raw_root / "manifest.json"
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8")).get("sources", {})


def _read_checked(raw_root: Path, entry: dict[str, Any], label: str) -> bytes:
    path = (raw_root / str(entry.get("path", ""))).resolve()
    if raw_root.resolve() not in path.parents or not path.is_file():
        raise ValueError(f"{label} archive is missing or outside the archive root")
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != entry.get("sha256"):
        raise ValueError(f"{label} archive checksum does not match the Bronze manifest")
    return content


def housing_inputs(raw_root: Path) -> dict[str, dict[str, Any]] | None:
    """Return the Bronze entries M3 needs, or None when the housing sources are absent."""
    sources = _manifest_sources(raw_root)
    if not all(source in sources for source in (DVF_SOURCE_ID, REI_SOURCE_ID, BOUNDARIES_SOURCE_ID,
                                                HICP_SOURCE_ID)):
        return None
    dvf_files, rei_files = sources[DVF_SOURCE_ID].get("files", {}), sources[REI_SOURCE_ID].get("files", {})
    missing = [f"DVF {year}" for year in PRICE_YEARS if str(year) not in dvf_files]
    missing += [f"REI {year}" for year in (2020, 2021, *TAX_YEARS) if str(year) not in rei_files]
    if missing:
        print("Housing skipped, Bronze is incomplete: " + ", ".join(missing)
              + ". Run `make housing-data`.")
        return None
    inputs = {f"{DVF_SOURCE_ID}/{year}": dvf_files[str(year)] for year in PRICE_YEARS}
    inputs.update({f"{REI_SOURCE_ID}/{year}": rei_files[str(year)] for year in (2020, 2021, *TAX_YEARS)})
    inputs[BOUNDARIES_SOURCE_ID] = sources[BOUNDARIES_SOURCE_ID]
    inputs[HICP_SOURCE_ID] = sources[HICP_SOURCE_ID]
    for key, entry in inputs.items():
        entry.setdefault("license", sources[key.split("/")[0]].get("license", ""))
    return inputs


def input_fingerprint(inputs: dict[str, dict[str, Any]]) -> dict[str, str]:
    """Input checksums plus this module's own checksum: a rule change rebuilds Silver."""
    fingerprint = {key: str(entry.get("sha256", "")) for key, entry in sorted(inputs.items())}
    fingerprint["code"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return fingerprint


# --- Geography -------------------------------------------------------------------------------

def department_geography(boundaries: bytes) -> dict[str, dict[str, str]]:
    """Department code -> name and region code, from the archived boundary file."""
    document = json.loads(boundaries)
    geography = {}
    for feature in document.get("features", []):
        properties = feature.get("properties", {})
        code, region = str(properties.get("code", "")), str(properties.get("region", ""))
        if code and region in REGIONS:
            geography[code] = {"name": str(properties.get("nom", code)), "region": region}
    if len(geography) < 100:
        raise ValueError("Boundary file lists fewer than 100 departments with a known region")
    return geography


def regions_without_full_coverage(geography: dict[str, dict[str, str]]) -> frozenset[str]:
    """Regions holding a department DVF does not cover: Grand Est and Mayotte (PRD D5)."""
    return frozenset(geography[code]["region"] for code in DVF_EXCLUDED_DEPARTMENTS if code in geography)


# --- DVF prices -----------------------------------------------------------------------------

def _dvf_frame(content: bytes) -> pd.DataFrame:
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        members = [name for name in archive.namelist() if name.lower().endswith(".txt")]
        if len(members) != 1:
            raise ValueError("DVF archive must hold one .txt file")
        with archive.open(members[0]) as handle:
            return pd.read_csv(handle, sep="|", usecols=list(DVF_COLUMNS_READ), dtype=str,
                               keep_default_na=False)


def _decimal(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series.str.replace(",", ".", regex=False), errors="coerce")


def retained_sales(lines: pd.DataFrame) -> pd.DataFrame:
    """Apply the sale scope of ADR 0003 and return one row per retained sale.

    Scope: nature ``Vente``; exactly one ``Maison`` or one ``Appartement``; no
    other built premises; outbuildings allowed; value above 1,000 €. A property
    is a distinct (type, built surface, rooms, first lot) inside the sale.
    """
    lines = lines[lines["Nature mutation"].eq("Vente")]
    sale = lines.groupby(list(MUTATION_KEY), sort=False).ngroup().rename("sale")
    built = lines[lines["Type local"].isin([*KINDS, COMMERCIAL])].assign(sale=sale)
    properties = built.drop_duplicates(["sale", *PROPERTY_KEY])
    per_sale = properties.groupby("sale")["Type local"].agg(["size", "first"])
    single = per_sale.index[per_sale["size"].eq(1) & per_sale["first"].isin(list(KINDS))]
    sales = properties.set_index("sale").loc[single]
    result = pd.DataFrame({
        "department": sales["Code departement"].to_numpy(),
        "kind": sales["Type local"].map(KINDS).to_numpy(),
        "value": _decimal(sales["Valeur fonciere"]).to_numpy(),
        "surface": pd.to_numeric(sales["Surface reelle bati"], errors="coerce").to_numpy(),
    })
    return result[result["value"] > MIN_SALE_VALUE].reset_index(drop=True)


def _price_measures(sales: pd.DataFrame) -> dict[str, Any]:
    """Counts always; statistics only from 30 sales, so no file can hold one sale's price.

    Quartiles use pandas' default linear interpolation.
    """
    values = sales["value"]
    per_m2 = (values / sales["surface"])[sales["surface"] > 0]
    nan = float("nan")
    enough, enough_m2 = len(values) >= MIN_SALES, len(per_m2) >= MIN_SALES
    return {
        "n": int(len(values)),
        "median": float(values.median()) if enough else nan,
        "q1": float(values.quantile(0.25)) if enough else nan,
        "q3": float(values.quantile(0.75)) if enough else nan,
        "mean": float(values.mean()) if enough else nan,
        "n_m2": int(len(per_m2)),
        "median_m2": float(per_m2.median()) if enough_m2 else nan,
        "q1_m2": float(per_m2.quantile(0.25)) if enough_m2 else nan,
        "q3_m2": float(per_m2.quantile(0.75)) if enough_m2 else nan,
    }


def price_aggregates(sales: pd.DataFrame, year: int, geography: dict[str, dict[str, str]]) -> list[dict[str, Any]]:
    """Medians from pooled sales at each level: France, region, department (ADR 0003)."""
    excluded_departments = set(sales["department"]) & DVF_EXCLUDED_DEPARTMENTS
    if excluded_departments:
        raise ValueError("DVF sales found in uncovered departments: " + ", ".join(sorted(excluded_departments)))
    unknown = set(sales["department"]) - set(geography)
    if unknown:
        raise ValueError("DVF sales found in unknown departments: " + ", ".join(sorted(unknown)))
    partial_regions = regions_without_full_coverage(geography)
    sales = sales.assign(region=sales["department"].map(lambda code: geography[code]["region"]))
    rows = []
    for kind in KINDS.values():
        of_kind = sales[sales["kind"].eq(kind)]
        if of_kind.empty:
            continue
        groups = [("FRANCE", FRANCE_DVF_ID, FRANCE_DVF_NAME, of_kind)]
        for region, part in sorted(of_kind.groupby("region")):
            if region not in partial_regions:
                groups.append(("REG", f"REG-{region}", REGIONS[region], part))
        for code, part in sorted(of_kind.groupby("department")):
            groups.append(("DEP", f"DEP-{code}", geography[code]["name"], part))
        for level, geography_id, name, part in groups:
            rows.append({"year": year, "kind": kind, "level": level, "geography_id": geography_id,
                         "geography_name": name, **_price_measures(part)})
    return rows


# --- REI property tax --------------------------------------------------------------------------

def _column_number(reference: str) -> int:
    letters = re.match(r"[A-Z]+", reference)
    if not letters:
        raise ValueError("REI cell without a reference")
    number = 0
    for letter in letters.group():
        number = number * 26 + ord(letter) - 64
    return number - 1


def _xlsx_rows(book: zipfile.ZipFile, columns: dict[str, int]) -> Iterator[dict[str, Any]]:
    """Stream the wanted columns of a one-sheet workbook, skipping the header row."""
    from xml.etree import ElementTree as element_tree  # pylint: disable=import-outside-toplevel
    sheets = [name for name in book.namelist() if re.fullmatch(r"xl/worksheets/[^/]+\.xml", name)]
    if len(sheets) != 1:
        raise ValueError("REI workbook must have exactly one sheet")
    shared: list[str] = []
    if "xl/sharedStrings.xml" in book.namelist():
        with book.open("xl/sharedStrings.xml") as handle:
            for _, element in element_tree.iterparse(handle):
                if element.tag == f"{_SHEET_NS}si":
                    shared.append("".join(text.text or "" for text in element.iter(f"{_SHEET_NS}t")))
                    element.clear()
    wanted = {index: code for code, index in columns.items()}
    header = True
    with book.open(sheets[0]) as handle:
        for _, element in element_tree.iterparse(handle):
            if element.tag != f"{_SHEET_NS}row":
                continue
            if header:
                header = False
                element.clear()
                continue
            cells: dict[str, Any] = {}
            for cell in element.iter(f"{_SHEET_NS}c"):
                code = wanted.get(_column_number(cell.get("r", "")))
                if code is None:
                    continue
                value = cell.find(f"{_SHEET_NS}v")
                if cell.get("t") == "s" and value is not None:
                    cells[code] = shared[int(value.text or "")]
                elif cell.get("t") == "inlineStr":
                    cells[code] = "".join(text.text or "" for text in cell.iter(f"{_SHEET_NS}t"))
                else:
                    cells[code] = value.text if value is not None else None
            element.clear()
            yield {code: _unescape(cells.get(code)) for code in columns}


def _csv_rows(handle, columns: dict[str, int]) -> Iterator[dict[str, Any]]:
    reader = csv.reader(io.TextIOWrapper(handle, encoding="iso-8859-1", newline=""), delimiter=";")
    next(reader, None)
    width = max(columns.values()) + 1
    for row in reader:
        if len(row) < width:
            raise ValueError("REI CSV row is shorter than its header")
        yield {code: row[index] for code, index in columns.items()}


def rei_rows(content: bytes, entry: dict[str, Any]) -> list[dict[str, Any]]:
    """Read the TFPB columns recorded at fetch time (validated for this checksum)."""
    validation = entry.get("validation", {})
    member, columns = validation.get("member"), validation.get("columns")
    if not member or not isinstance(columns, dict):
        raise ValueError("REI manifest entry lacks its member or columns")
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        if validation.get("format") == "xlsx":
            with archive.open(member) as inner, zipfile.ZipFile(io.BytesIO(inner.read())) as book:
                return list(_xlsx_rows(book, columns))
        with archive.open(member) as handle:
            return list(_csv_rows(handle, columns))


def _number(value: Any) -> float:
    text = str(value if value is not None else "").strip().replace(",", ".")
    if text == "":
        return 0.0
    return float(text)


def commune_tax(rows: Iterable[dict[str, Any]], year: int) -> pd.DataFrame:
    """One row per commune: department, code, net base, total TFPB rate and amount."""
    records = []
    for row in rows:
        department = str(row["DEP"]).strip()
        if department in REI_EXCLUDED_DEPARTMENTS:
            continue
        record = {
            "department": department,
            "commune": department + str(row["COM"]).strip().zfill(3),
            "base": _number(row[REI_BASE_CODE]),
            "rate": sum(_number(row[code]) for code in REI_RATE_CODES),
            "amount": sum(_number(row[code]) for code in REI_AMOUNT_CODES),
        }
        if year == 2020:
            record["commune_rate"] = _number(row["E12"])
            record["department_rate"] = _number(row["E42"])
        if year == 2021:
            record["rate_2020_rebuilt"] = _number(row["E12VOTE_2020"])
        records.append(record)
    frame = pd.DataFrame(records)
    if frame.empty or frame["commune"].duplicated().any():
        raise ValueError(f"REI {year} has no commune or a duplicated commune")
    return frame.set_index("commune")


def continuity_2021(tax_2020: pd.DataFrame, tax_2021: pd.DataFrame) -> dict[str, Any]:
    """ADR 0004 test: E12VOTE_2020 (2021 file) against E12 + E42 (2020 file)."""
    common = tax_2020.index.intersection(tax_2021.index)
    rebuilt = tax_2020.loc[common, "commune_rate"] + tax_2020.loc[common, "department_rate"]
    gap = (tax_2021.loc[common, "rate_2020_rebuilt"] - rebuilt).abs()
    share = float((gap <= CONTINUITY_TOLERANCE_POINTS).mean()) if len(common) else 0.0
    result = {"communes": int(len(common)), "tolerance_points": CONTINUITY_TOLERANCE_POINTS,
              "share_within_tolerance": round(share, 5), "min_share": CONTINUITY_MIN_SHARE}
    if share < CONTINUITY_MIN_SHARE:
        raise ValueError(f"REI 2021 continuity test failed: {share:.4f} of communes within "
                         f"{CONTINUITY_TOLERANCE_POINTS} point, {CONTINUITY_MIN_SHARE} required")
    return result


def revaluation_coefficients(hicp: bytes) -> dict[int, float]:
    """Article 1518 bis CGI: 1 + (HICP Nov N-1 − HICP Nov N-2) / HICP Nov N-2, at least 1."""
    novembers = hicp_november_values(hicp)
    coefficients = {}
    for year in COEFFICIENT_YEARS:
        previous, before = novembers.get(year - 1), novembers.get(year - 2)
        if previous is None or before is None:
            raise ValueError(f"HICP lacks the November values for the {year} coefficient")
        change = Decimal(str(previous)) / Decimal(str(before))
        coefficient = max(Decimal(1), change).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
        coefficients[year] = float(coefficient)
        if coefficients[year] != PUBLISHED_COEFFICIENTS[year]:
            raise ValueError(f"Revaluation coefficient {year}: computed {coefficients[year]}, "
                             f"published {PUBLISHED_COEFFICIENTS[year]}")
    return coefficients


def tax_aggregates(tax: dict[int, pd.DataFrame], coefficients: dict[int, float],
                   geography: dict[str, dict[str, str]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Owner-burden index, voted-rate index and average rate (ADR 0004).

    Index for an unchanged property: cumulative revaluation coefficient × the
    change in the total rate, communes weighted by their 2022 net base. Only
    communes present in every year count, so mergers do not move the index.
    """
    base_year = tax[TAX_BASE_YEAR]
    common = base_year.index
    for year in TAX_YEARS:
        common = common.intersection(tax[year].index)
    weights = base_year.loc[common, "base"]
    coverage = float(weights.sum() / base_year["base"].sum())
    if coverage < TAX_MIN_BASE_COVERAGE:
        raise ValueError(f"Communes present in every tax year hold only {coverage:.4f} of the 2022 base")
    scopes = {FRANCE_ID: (FRANCE_NAME, lambda frame: frame.index == frame.index)}
    scopes[FRANCE_DVF_ID] = (FRANCE_DVF_NAME, lambda frame: ~frame["department"].isin(DVF_EXCLUDED_DEPARTMENTS))
    for code in sorted(set(base_year["department"]) - REI_EXCLUDED_DEPARTMENTS):
        if code not in geography:
            raise ValueError(f"REI department {code} is not in the boundary file")
        scopes[f"DEP-{code}"] = (geography[code]["name"], lambda frame, code=code: frame["department"].eq(code))
    rows = []
    for geography_id, (name, selector) in scopes.items():
        stable = base_year.loc[common]
        stable_weights = weights[selector(stable)]
        if stable_weights.sum() <= 0:
            raise ValueError(f"No 2022 tax base for {geography_id}")
        reference_rate = None
        cumulative = 1.0
        for year in TAX_YEARS:
            if year > TAX_BASE_YEAR:
                cumulative *= coefficients[year]
            frame = tax[year]
            rate = float((stable_weights * frame.loc[stable_weights.index, "rate"]).sum() / stable_weights.sum())
            reference_rate = rate if reference_rate is None else reference_rate
            current = frame[selector(frame)]
            rows.append({
                "year": year, "geography_id": geography_id, "geography_name": name,
                "level": geography_id.split("-", maxsplit=1)[0],
                "owner_index": 100 * cumulative * rate / reference_rate,
                "rate_index": 100 * rate / reference_rate,
                "cumulative_coefficient": cumulative,
                "weighted_rate": rate,
                "average_rate": float(100 * current["amount"].sum() / current["base"].sum()),
                "communes": int(len(current)),
                "stable_communes": int(len(stable_weights)),
                "base": float(current["base"].sum()),
                "amount": float(current["amount"].sum()),
            })
    return rows, {"communes_in_every_year": int(len(common)), "base_coverage_2022": round(coverage, 5)}


# --- Silver build ----------------------------------------------------------------------------

def build_housing_silver(raw_root: Path, silver_root: Path, force: bool = False) -> dict[str, Any] | None:
    """Write data/silver/housing/{prices,tax,coefficients}.csv and manifest.json.

    Returns the manifest, or None when the housing sources are not in Bronze.
    Nothing is rewritten when every input checksum is unchanged.
    """
    inputs = housing_inputs(raw_root)
    if inputs is None:
        return None
    target = silver_root / "housing"
    fingerprint = input_fingerprint(inputs)
    manifest_path = target / "manifest.json"
    if not force and manifest_path.is_file():
        previous = json.loads(manifest_path.read_text(encoding="utf-8"))
        if previous.get("schema") == SILVER_SCHEMA and previous.get("inputs") == fingerprint:
            return previous
    geography = department_geography(_read_checked(raw_root, inputs[BOUNDARIES_SOURCE_ID], "Boundary"))
    coefficients = revaluation_coefficients(_read_checked(raw_root, inputs[HICP_SOURCE_ID], "HICP"))
    prices = []
    for year in PRICE_YEARS:
        content = _read_checked(raw_root, inputs[f"{DVF_SOURCE_ID}/{year}"], f"DVF {year}")
        prices.extend(price_aggregates(retained_sales(_dvf_frame(content)), year, geography))
    tax = {}
    for year in (2020, 2021, *TAX_YEARS):
        key = f"{REI_SOURCE_ID}/{year}"
        tax[year] = commune_tax(rei_rows(_read_checked(raw_root, inputs[key], f"REI {year}"), inputs[key]), year)
    continuity = continuity_2021(tax[2020], tax[2021])
    tax_rows, coverage = tax_aggregates(tax, coefficients, geography)
    manifest = {
        "schema": SILVER_SCHEMA,
        "inputs": fingerprint,
        "provenance": {key: {field: entry.get(field, "") for field in
                             ("source_release", "retrieved_at", "license", "period")}
                       for key, entry in inputs.items()},
        "checks": {"continuity_2021": continuity, "tax_coverage": coverage},
    }
    target.mkdir(parents=True, exist_ok=True)
    files = {
        "prices.csv": pd.DataFrame(prices).to_csv(index=False),
        "tax.csv": pd.DataFrame(tax_rows).to_csv(index=False),
        "coefficients.csv": pd.DataFrame(
            [{"year": year, "coefficient": value, "published": PUBLISHED_COEFFICIENTS[year]}
             for year, value in coefficients.items()]).to_csv(index=False),
        "manifest.json": json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
    }
    for name, content in files.items():  # the manifest last: it marks a complete build
        partial = target / f".{name}.tmp"
        partial.write_text(content, encoding="utf-8")
        partial.replace(target / name)
    return manifest


def housing_gold_rows(raw_root: Path, silver_root: Path) -> list[dict[str, Any]]:
    """Build Silver if needed and return its Gold rows; none when Bronze lacks the sources.

    Silver left by an earlier build is never used without the Bronze inputs
    that produced it.
    """
    if build_housing_silver(raw_root, silver_root) is None:
        return []
    return load_housing_series(silver_root)


# --- Gold rows -------------------------------------------------------------------------------

def _price_row(record: dict[str, Any], measure: str, provenance: dict[str, Any]) -> dict[str, Any]:
    n_column = "n_m2" if measure == "median_m2" else "n"
    n = int(record[n_column])
    published = n >= MIN_SALES
    unit = "€/m²" if measure == "median_m2" else "€"
    lower, upper = {"median": ("q1", "q3"), "median_m2": ("q1_m2", "q3_m2")}.get(measure, (None, None))
    kind_label = "maisons" if record["kind"] == "house" else "appartements"
    notes = [f"Ventes de {kind_label} (DVF, DGFiP), terrain compris ; valeurs non ajustées de la qualité."]
    if published and n < LOW_SALES:
        notes.append(f"Moins de {LOW_SALES} ventes : à lire avec prudence.")
    if not published:
        notes.append(f"Moins de {MIN_SALES} ventes : valeur non publiée.")
    return {
        "indicator_id": PRICE_INDICATORS[(record["kind"], measure)],
        "period": str(record["year"]),
        "geography_id": record["geography_id"],
        "geography_name": record["geography_name"],
        "source_entity": "DGFiP",
        "comparability": "annual_series",
        "reference_type": "calendar_year",
        "value": round(float(record[measure]), 2) if published else "",
        "unit": unit,
        "count_unit": "ventes",
        "count": n,
        "value_lower": round(float(record[lower]), 2) if published and lower else "",
        "value_upper": round(float(record[upper]), 2) if published and upper else "",
        "measure_type": "mean" if measure == "mean" else "median",
        "source_id": DVF_SOURCE_ID,
        "source_release": provenance.get("source_release", ""),
        "retrieved_at": provenance.get("retrieved_at", ""),
        "status": "published" if published else "suppressed",
        "break_id": "",
        "notes": " ".join(notes),
        "source_maturity": "official",
        "license": provenance.get("license", ""),
    }


def _tax_row(record: dict[str, Any], measure: str, provenance: dict[str, Any]) -> dict[str, Any]:
    notes = {
        "owner_index": ("Indice pour un bien inchangé : coefficient de revalorisation cumulé × évolution "
                        "du taux total voté, communes pondérées par leur base nette 2022. TEOM exclue."),
        "rate_index": ("Évolution du taux total voté seul (commune, syndicats, EPCI, TSE, GEMAPI), "
                       "communes pondérées par leur base nette 2022."),
        "average_rate": "Somme des produits de TFPB / somme des bases nettes communales × 100.",
    }[measure]
    return {
        "indicator_id": TAX_INDICATORS[measure],
        "period": str(record["year"]),
        "geography_id": record["geography_id"],
        "geography_name": record["geography_name"],
        "source_entity": "DGFiP",
        "comparability": "annual_series",
        "reference_type": "tax_year",
        "value": round(float(record[measure]), 3),
        "unit": "%" if measure == "average_rate" else f"indice base 100 en {TAX_BASE_YEAR}",
        "count_unit": "communes",
        "count": int(record["communes"] if measure == "average_rate" else record["stable_communes"]),
        "measure_type": "rate" if measure == "average_rate" else "index",
        "source_id": REI_SOURCE_ID,
        "source_release": provenance.get("source_release", ""),
        "retrieved_at": provenance.get("retrieved_at", ""),
        "status": "published",
        "break_id": "",
        "notes": notes,
        "source_maturity": "official",
        "license": provenance.get("license", ""),
    }


def load_housing_series(silver_root: Path) -> list[dict[str, Any]]:
    """Gold rows from the housing Silver aggregates; empty when they were not built."""
    target = silver_root / "housing"
    manifest_path = target / "manifest.json"
    if not manifest_path.is_file():
        return []
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema") != SILVER_SCHEMA:
        raise ValueError("Housing Silver has an unknown schema: rebuild it with `make prepare-data`")
    provenance = manifest["provenance"]
    rows = []
    for record in pd.read_csv(target / "prices.csv", dtype={"geography_id": str}).to_dict(orient="records"):
        source = provenance[f"{DVF_SOURCE_ID}/{record['year']}"]
        rows.extend(_price_row(record, measure, source) for measure in ("median", "median_m2", "mean"))
    for record in pd.read_csv(target / "tax.csv", dtype={"geography_id": str}).to_dict(orient="records"):
        source = provenance[f"{REI_SOURCE_ID}/{record['year']}"]
        rows.extend(_tax_row(record, measure, source) for measure in TAX_INDICATORS)
    hicp = provenance[HICP_SOURCE_ID]
    for record in pd.read_csv(target / "coefficients.csv").to_dict(orient="records"):
        rows.append({
            "indicator_id": COEFFICIENT_INDICATOR, "period": str(record["year"]),
            "geography_id": "FR", "geography_name": "France", "source_entity": "Eurostat",
            "comparability": "annual_series", "reference_type": "tax_year",
            "value": float(record["coefficient"]), "unit": "coefficient", "measure_type": "coefficient",
            "source_id": HICP_SOURCE_ID, "source_release": hicp.get("source_release", ""),
            "retrieved_at": hicp.get("retrieved_at", ""), "status": "published", "break_id": "",
            "notes": ("Calculé depuis l'IPCH de novembre (article 1518 bis du CGI), contrôlé contre la "
                      f"valeur publiée {record['published']}."),
            "source_maturity": "official", "license": hicp.get("license", ""),
        })
    return rows


# --- Quality checks (PRD D9) -------------------------------------------------------------------

def validate_housing_observations(frame: pd.DataFrame) -> None:
    """Block publication when a housing row breaks the privacy or coverage rules."""
    rows = frame[frame["indicator_id"].isin(HOUSING_INDICATORS)]
    if rows.empty:
        return
    prices = rows[rows["indicator_id"].isin(set(PRICE_INDICATORS.values()))]
    uncovered = {f"DEP-{code}" for code in DVF_EXCLUDED_DEPARTMENTS} | {"REG-44", "REG-06"}
    if prices["geography_id"].isin(uncovered).any():
        raise ValueError("Housing price rows include a department or region DVF does not cover")
    if prices["geography_id"].eq(FRANCE_ID).any():
        raise ValueError("Housing price rows must use the FRANCE-DVF scope, not FRANCE")
    counts = pd.to_numeric(prices["count"], errors="coerce")
    values = pd.to_numeric(prices["value"], errors="coerce")
    published = prices["status"].eq("published")
    if (published & ~(counts >= MIN_SALES)).any():
        raise ValueError(f"A published housing price row has fewer than {MIN_SALES} sales")
    if (published & values.isna()).any() or (~published & values.notna()).any():
        raise ValueError("Housing price rows mix published status and missing values")
    if not prices["status"].isin({"published", "suppressed"}).all():
        raise ValueError("Housing price rows have an unknown status")
    partial = rows["period"].astype(str).str.contains("S", regex=False)
    if partial.any():
        raise ValueError("Housing rows must not use a partial semester as a year")
