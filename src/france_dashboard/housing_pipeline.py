"""Validate the housing sources before they are archived in Bronze.

DVF sale files (DGFiP), REI property-tax files (DGFiP), department boundaries
(Etalab, from IGN ADMIN EXPRESS) and the monthly HICP (Eurostat). See
docs/housing-source-audit.md and docs/adr/0002 to 0007 for the evidence.
"""

from __future__ import annotations

import functools
import io
import json
import lzma
from contextlib import contextmanager
from datetime import date, timedelta
import re
import unicodedata
import xml.etree.ElementTree as element_tree
import zipfile
import zlib
from pathlib import PurePosixPath
from typing import Any, Iterator

from openpyxl import load_workbook

DVF_SOURCE_ID = "dgfip_dvf"
REI_SOURCE_ID = "dgfip_rei"
BOUNDARIES_SOURCE_ID = "contours_departements"
HICP_SOURCE_ID = "eurostat_hicp_monthly_fr"

DVF_COLUMNS = (
    "Identifiant de document", "Reference document", "1 Articles CGI", "2 Articles CGI",
    "3 Articles CGI", "4 Articles CGI", "5 Articles CGI", "No disposition", "Date mutation",
    "Nature mutation", "Valeur fonciere", "No voie", "B/T/Q", "Type de voie", "Code voie", "Voie",
    "Code postal", "Commune", "Code departement", "Code commune", "Prefixe de section", "Section",
    "No plan", "No Volume", "1er lot", "Surface Carrez du 1er lot", "2eme lot",
    "Surface Carrez du 2eme lot", "3eme lot", "Surface Carrez du 3eme lot", "4eme lot",
    "Surface Carrez du 4eme lot", "5eme lot", "Surface Carrez du 5eme lot", "Nombre de lots",
    "Code type local", "Type local", "Identifiant local", "Surface reelle bati",
    "Nombre pieces principales", "Nature culture", "Nature culture speciale", "Surface terrain",
)
# Alsace-Moselle uses the Livre foncier; Mayotte is not covered (source audit, section 1).
DVF_EXCLUDED_DEPARTMENTS = frozenset({"57", "67", "68", "976"})
DVF_TITLE = re.compile(r"^Valeurs foncières (\d{4})(?: - (Premier|Second) semestre)?$")

DEPARTMENTS = frozenset(
    [f"{number:02d}" for number in range(1, 96) if number != 20]
    + ["2A", "2B", "971", "972", "973", "974", "976"]
)
BOUNDARIES_MAX_BYTES = 400_000
# Longest accepted DVF line and REI CSV header: real lines are under 1 kB and
# the REI header under 100 kB, so a member without line breaks fails fast.
DVF_MAX_LINE_CHARS = 10_000
REI_HEADER_MAX_BYTES = 2_000_000

REI_TFPB_CODES = (
    "DEP", "COM",
    "E11", "E12", "E13", "E14",  # commune: base, rate, amount, articles
    "E21", "E22", "E23",  # syndicats
    "E31", "E32", "E33",  # EPCI with its own tax (GFP)
    "E51", "E52", "E53",  # TSE
    "E51A", "E52A", "E53A",  # TSE autres (EPFL)
    "E51gGEMAPI", "E52gGEMAPI", "E53gGEMAPI",
)
REI_DEPARTMENT_CODES = ("E41", "E42", "E43")  # department share, until 2020
REI_CONTINUITY_CODE = "E12VOTE_2020"  # 2021 only: 2020 commune + department rate
REI_DICTIONARY_MAX_ROWS = 2_000
REI_TITLE = re.compile(r"^REI-(\d{4})-fichier")
_EXCEL_ESCAPE = re.compile(r"_x([0-9A-Fa-f]{4})_")


def dvf_period(title: str) -> str | None:
    """Return "2024" or "2026-S1" for a DVF resource title, None otherwise."""
    match = DVF_TITLE.match(title.strip())
    if not match:
        return None
    year, semester = match.groups()
    if semester is None:
        return year
    return f"{year}-S1" if semester == "Premier" else f"{year}-S2"


def _malformed_as_value_error(function):
    """Report an unexpected structure in a download as a ValueError."""
    @functools.wraps(function)
    def wrapper(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        # zlib/lzma: damaged member data; RuntimeError: encrypted member.
        except (KeyError, IndexError, TypeError, AttributeError, EOFError, NotImplementedError, RuntimeError,
                element_tree.ParseError, zipfile.BadZipFile, zlib.error, lzma.LZMAError) as error:
            raise ValueError(f"Malformed download ({type(error).__name__}: {error})") from error
    return wrapper


@contextmanager
def _open_zip(content: bytes, label: str) -> Iterator[zipfile.ZipFile]:
    # Only the outer archive is checked here: a bad member (for example a
    # corrupt TRACE workbook) must not be reported as a bad download.
    try:
        archive = zipfile.ZipFile(io.BytesIO(content))  # pylint: disable=consider-using-with
    except zipfile.BadZipFile as error:
        raise ValueError(f"{label} is not a zip archive") from error
    with archive:
        yield archive


def _single_member(archive: zipfile.ZipFile, suffix: str) -> str:
    members = [name for name in archive.namelist() if not name.endswith("/") and name.lower().endswith(suffix)]
    if len(members) != 1:
        raise ValueError(f"Expected one {suffix} file in the archive, found {len(members)}")
    return members[0]


def _period_dates(year: int, months: range) -> frozenset[str]:
    """Every real calendar date of the period, written JJ/MM/AAAA as in DVF."""
    day, dates = date(year, 1, 1), set()
    while day.year == year:
        if day.month in months:
            dates.add(day.strftime("%d/%m/%Y"))
        day += timedelta(days=1)
    return frozenset(dates)


def _read_line(lines, number: int) -> str:
    line = lines.readline(DVF_MAX_LINE_CHARS + 1)
    if len(line) > DVF_MAX_LINE_CHARS:
        raise ValueError(f"DVF line {number} is longer than {DVF_MAX_LINE_CHARS} characters")
    return line


@_malformed_as_value_error
def validate_dvf_archive(content: bytes, period: str) -> dict[str, Any]:
    """Check one DVF zip: exact header, dates inside the period, no uncovered department."""
    with _open_zip(content, "DVF download") as archive:
        return _validate_dvf(archive, period)


def _validate_dvf(archive: zipfile.ZipFile, period: str) -> dict[str, Any]:
    year, _, semester = period.partition("-")
    months = {"S1": range(1, 7), "S2": range(7, 13)}.get(semester, range(1, 13))
    valid_dates = _period_dates(int(year), months)
    member = _single_member(archive, ".txt")
    rows = 0
    departments: set[str] = set()
    first_date = last_date = None
    with archive.open(member) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as lines:
        header = tuple(_read_line(lines, 1).rstrip("\r\n").split("|"))
        if header != DVF_COLUMNS:
            raise ValueError("DVF header differs from the audited 43 columns")
        date_index = DVF_COLUMNS.index("Date mutation")
        department_index = DVF_COLUMNS.index("Code departement")
        number = 1
        while line := _read_line(lines, number + 1):
            number += 1
            fields = line.rstrip("\r\n").split("|")
            if len(fields) != len(DVF_COLUMNS):
                raise ValueError(f"DVF line {number} has {len(fields)} fields")
            stamp = fields[date_index]
            if stamp not in valid_dates:
                raise ValueError(f"DVF line {number} is dated outside {period} or not JJ/MM/AAAA")
            department = fields[department_index]
            if department in DVF_EXCLUDED_DEPARTMENTS:
                raise ValueError(f"DVF line {number} has department {department}, which DVF does not cover")
            departments.add(department)
            iso = f"{stamp[6:]}-{stamp[3:5]}-{stamp[:2]}"
            first_date = iso if first_date is None or iso < first_date else first_date
            last_date = iso if last_date is None or iso > last_date else last_date
            rows += 1
    if not rows:
        raise ValueError("DVF file has no rows")
    unknown = departments - DEPARTMENTS
    if unknown:
        raise ValueError("DVF file has unknown departments: " + ", ".join(sorted(unknown)))
    return {"member": member, "rows": rows, "departments": len(departments),
            "first_date": first_date, "last_date": last_date}


def _unescape(value: Any) -> Any:
    """Decode Excel escapes such as _x0020_ (space), used in the 2020 file."""
    if not isinstance(value, str):
        return value
    return _EXCEL_ESCAPE.sub(lambda match: chr(int(match.group(1), 16)), value)


def _normalise_label(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(_unescape(value) or "")).encode("ascii", "ignore").decode().upper()
    text = re.sub(r"\s+", " ", text).strip()
    return text.replace("MONTANT REEL NET", "MONTANT REEL")


def rei_required_codes(year: int) -> tuple[str, ...]:
    codes = REI_TFPB_CODES
    if year <= 2020:
        codes += REI_DEPARTMENT_CODES
    if year == 2021:
        codes += (REI_CONTINUITY_CODE,)
    return codes


def _rei_members(archive: zipfile.ZipFile, year: int) -> tuple[str, str]:
    files = [(PurePosixPath(name).name, name) for name in archive.namelist() if not name.endswith("/")]
    data = [name for base, name in files
            if base.upper().startswith("REI_") and base.lower().endswith((".csv", ".xlsx"))]
    trace = [name for base, name in files if base.upper().startswith("TRACE") and base.lower().endswith(".xlsx")]
    if len(data) != 1 or len(trace) != 1:
        raise ValueError("REI archive must hold one data file and one TRACE dictionary")
    for name in (data[0], trace[0]):
        if str(year) not in PurePosixPath(name).name:
            raise ValueError(f"REI file {PurePosixPath(name).name} does not match year {year}")
    return data[0], trace[0]


_SHEET_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def _xlsx_first_row(content: bytes) -> list[Any]:
    """Return the first row of a one-sheet workbook without loading the sheet.

    openpyxl needs 90 s to open the 2020 file (a 1.3 GB sheet). Streaming the
    sheet XML and stopping after row 1 takes well under a second.
    """
    with _open_zip(content, "REI workbook") as book:
        return _first_row(book)


def _first_row(book: zipfile.ZipFile) -> list[Any]:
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
    cells: dict[int, Any] = {}
    with book.open(sheets[0]) as handle:
        for _, element in element_tree.iterparse(handle):
            if element.tag != f"{_SHEET_NS}row":
                continue
            for cell in element.iter(f"{_SHEET_NS}c"):
                letters = re.match(r"[A-Z]+", cell.get("r", ""))
                if not letters:
                    raise ValueError("REI header cell without a reference")
                column = 0
                for letter in letters.group():
                    column = column * 26 + ord(letter) - 64
                kind = cell.get("t")
                value = cell.find(f"{_SHEET_NS}v")
                if kind == "s" and value is not None:
                    if not (value.text or "").isdigit() or int(value.text) >= len(shared):
                        raise ValueError("REI header refers to a missing shared string")
                    cells[column - 1] = shared[int(value.text)]
                elif kind == "inlineStr":
                    cells[column - 1] = "".join(text.text or "" for text in cell.iter(f"{_SHEET_NS}t"))
                else:
                    cells[column - 1] = value.text if value is not None else None
            break
    if not cells:
        raise ValueError("REI workbook has no header row")
    return [cells.get(index) for index in range(max(cells) + 1)]


def _rei_xlsx_columns(archive: zipfile.ZipFile, data: str, trace: str, codes: tuple[str, ...]) -> dict[str, int]:
    """Map variable codes to columns using the TRACE number, checked against the label.

    The xlsx years use labels as headers. The TRACE gives each variable's number
    (its column) and label; both must agree, so a moved column cannot go unseen.
    """
    try:
        dictionary = load_workbook(io.BytesIO(archive.read(trace)), read_only=True).active
    except (zipfile.BadZipFile, OSError, KeyError, zlib.error, RuntimeError) as error:
        raise ValueError("REI TRACE dictionary is not a readable workbook") from error
    # The 2020 dictionary declares a huge empty range: read only the rows used.
    rows = dictionary.iter_rows(max_row=REI_DICTIONARY_MAX_ROWS, values_only=True)
    first = next(rows, ())
    # The third column is LONGUEUR or LONGUEUR_DE_VARIABLE depending on the year.
    if len(first) < 4 or (first[0], first[1], first[3]) != ("NUMERO_DE_VARIABLE", "NOM_DE_VARIABLE", "TITRE"):
        raise ValueError("REI dictionary has an unexpected header")
    entries = {}
    for row in rows:
        if row and row[1] and isinstance(row[0], (int, float)):
            entries[str(row[1])] = (int(row[0]) - 1, row[3])
    header = _xlsx_first_row(archive.read(data))
    columns = {}
    for code in codes:
        if code not in entries:
            raise ValueError(f"REI dictionary has no variable {code}")
        index, label = entries[code]
        if index >= len(header) or _normalise_label(header[index]) != _normalise_label(label):
            raise ValueError(f"REI column for {code} does not match its dictionary label")
        columns[code] = index
    return columns


@_malformed_as_value_error
def validate_rei_archive(content: bytes, year: int) -> dict[str, Any]:
    """Check one REI zip and return the column of every required TFPB variable."""
    with _open_zip(content, "REI download") as archive:
        return _validate_rei(archive, year)


def _validate_rei(archive: zipfile.ZipFile, year: int) -> dict[str, Any]:
    data, trace = _rei_members(archive, year)
    codes = rei_required_codes(year)
    if data.lower().endswith(".csv"):
        with archive.open(data) as handle:
            raw_header = handle.readline(REI_HEADER_MAX_BYTES + 1)
        if len(raw_header) > REI_HEADER_MAX_BYTES:
            raise ValueError("REI CSV header is too long")
        header = raw_header.decode("latin-1").rstrip("\r\n").split(";")
        missing = [code for code in codes if code not in header]
        if missing:
            raise ValueError("REI file lacks variables: " + ", ".join(missing))
        columns = {code: header.index(code) for code in codes}
        file_format = "csv"
    else:
        columns = _rei_xlsx_columns(archive, data, trace, codes)
        file_format = "xlsx"
    return {"member": data, "dictionary": trace, "format": file_format, "columns": columns}


@_malformed_as_value_error
def validate_department_boundaries(content: bytes) -> dict[str, Any]:
    """Check the department GeoJSON: light, complete, with code and name."""
    if len(content) > BOUNDARIES_MAX_BYTES:
        raise ValueError("Boundary file is larger than the Raspberry Pi budget")
    document = json.loads(content)
    if not isinstance(document, dict) or document.get("type") != "FeatureCollection":
        raise ValueError("Boundary file is not a GeoJSON FeatureCollection")
    codes = set()
    features = document.get("features")
    if not isinstance(features, list) or not all(isinstance(feature, dict) for feature in features):
        raise ValueError("Boundary file has no list of features")
    for feature in features:
        properties = feature.get("properties") or {}
        geometry = feature.get("geometry") or {}
        if not properties.get("code") or not properties.get("nom"):
            raise ValueError("Boundary feature without code or name")
        if geometry.get("type") not in {"Polygon", "MultiPolygon"}:
            raise ValueError("Boundary feature without a polygon")
        codes.add(properties["code"])
    missing = DEPARTMENTS - codes
    if missing:
        raise ValueError("Boundary file lacks departments: " + ", ".join(sorted(missing)))
    return {"features": len(document["features"]), "departments": len(DEPARTMENTS & codes)}


@_malformed_as_value_error
def hicp_november_values(content: bytes) -> dict[int, float]:
    """Read November HICP values for France (index 2015 = 100) from JSON-stat."""
    document = json.loads(content)
    if not isinstance(document, dict) or document.get("class") != "dataset":
        raise ValueError("HICP response is not a JSON-stat dataset")
    dimension = document.get("dimension", {})
    expected = {"freq": "M", "unit": "I15", "coicop18": "TOTAL", "geo": "FR"}
    for name, code in expected.items():
        if list(dimension.get(name, {}).get("category", {}).get("index", {})) != [code]:
            raise ValueError(f"HICP response has an unexpected {name} dimension")
    times = dimension.get("time", {}).get("category", {}).get("index")
    if not isinstance(times, dict):
        raise ValueError("HICP response has no time dimension")
    values = document.get("value", {})
    novembers = {}
    for period, position in times.items():
        if period.endswith("-11") and str(position) in values:
            novembers[int(period[:4])] = float(values[str(position)])
    return novembers


@_malformed_as_value_error
def validate_hicp(content: bytes, first_year: int = 2016, last_year: int = 2025) -> dict[str, Any]:
    novembers = hicp_november_values(content)
    missing = [year for year in range(first_year, last_year + 1) if year not in novembers]
    if missing:
        raise ValueError("HICP lacks November values for " + ", ".join(map(str, missing)))
    return {"november_years": [min(novembers), max(novembers)],
            "updated": json.loads(content).get("updated", "not provided")}
