"""Validate and archive the housing sources (DVF, REI, boundaries, HICP)."""
# pylint: disable=too-few-public-methods

import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from openpyxl import Workbook

from france_dashboard.fetch import fetch_all
from france_dashboard.housing_pipeline import (
    BOUNDARIES_MAX_BYTES, DEPARTMENTS, DVF_COLUMNS, dvf_period, rei_required_codes,
    validate_department_boundaries, validate_dvf_archive, validate_hicp, validate_rei_archive,
)
from france_dashboard.sources import DATA_GOUV_DATASET_API, HOUSING_DATA_GOUV_DOWNLOADS, HOUSING_FILE_DOWNLOADS


def dvf_line(date="15/03/2024", department="01", nature="Vente"):
    fields = dict.fromkeys(DVF_COLUMNS, "")
    fields.update({"No disposition": "000001", "Date mutation": date, "Nature mutation": nature,
                   "Valeur fonciere": "200000,00", "Code departement": department, "Code commune": "53",
                   "Type local": "Maison", "Surface reelle bati": "100"})
    return "|".join(fields[column] for column in DVF_COLUMNS)


def dvf_zip(lines=None, header=None, members=("ValeursFoncieres-2024.txt",)):
    lines = [dvf_line(), dvf_line(department="2A")] if lines is None else lines
    text = "\n".join(["|".join(header or DVF_COLUMNS), *lines]) + "\n"
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for member in members:
            archive.writestr(member, text.encode("utf-8"))
    return output.getvalue()


def rei_csv_zip(year=2024, codes=None, data_name=None):
    codes = list(rei_required_codes(year) if codes is None else codes)
    header = ["DIR", "LIBCOM", *codes]
    data = (";".join(header) + "\r\n" + ";".join("1" for _ in header) + "\r\n").encode("latin-1")
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr(data_name or f"REI_{year}.csv", data)
        archive.writestr(f"TRACE_REI_{year}.xlsx", b"not read for csv years")
        archive.writestr(f"Notice_explicative_REI_{year}.pdf", b"%PDF")
    return output.getvalue()


def _workbook_bytes(rows):
    book = Workbook()
    sheet = book.active
    for row in rows:
        sheet.append(list(row))
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


def rei_xlsx_zip(year=2020, header_overrides=None, folder=""):
    """An xlsx-year archive: labels as headers, codes in the TRACE dictionary."""
    codes = ["DIR", *rei_required_codes(year)]
    labels = {code: f"FB - {code} / LIBELLE" for code in codes}
    labels.update({"DEP": "DEPARTEMENT", "COM": "COMMUNE", "E13": "FB - COMMUNE / MONTANT REEL NET"})
    trace = [("NUMERO_DE_VARIABLE", "NOM_DE_VARIABLE", "LONGUEUR", "TITRE")]
    trace += [(number, code, 6, labels[code]) for number, code in enumerate(codes, start=1)]
    header = [labels[code] for code in codes]
    for code, label in (header_overrides or {}).items():
        header[codes.index(code)] = label
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr(f"{folder}REI_{year}.xlsx", _workbook_bytes([header, ["1"] * len(header)]))
        archive.writestr(f"{folder}TRACE_REI_{year}.xlsx", _workbook_bytes(trace))
    return output.getvalue()


def boundaries(codes=DEPARTMENTS, geometry="Polygon"):
    features = [{"type": "Feature", "properties": {"code": code, "nom": f"Département {code}", "region": "00"},
                 "geometry": {"type": geometry, "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]}}
                for code in sorted(codes)]
    return json.dumps({"type": "FeatureCollection", "features": features}).encode()


def hicp(unit="I15", skip_year=None):
    periods = [f"{year}-{month:02d}" for year in range(2015, 2027) for month in range(1, 13)
               if not (year == 2026 and month == 12)]
    values = {str(position): 100 + position / 10 for position, period in enumerate(periods)
              if period != f"{skip_year}-11"}
    dimension = {name: {"category": {"index": {code: 0}}}
                 for name, code in {"freq": "M", "unit": unit, "coicop18": "TOTAL", "geo": "FR"}.items()}
    dimension["time"] = {"category": {"index": {period: position for position, period in enumerate(periods)}}}
    return json.dumps({"class": "dataset", "updated": "2026-12-17T11:00:00+0100",
                       "dimension": dimension, "value": values}).encode()


class DvfValidationTests(unittest.TestCase):
    def test_period_comes_from_the_resource_title(self):
        self.assertEqual(dvf_period("Valeurs foncières 2024"), "2024")
        self.assertEqual(dvf_period("Valeurs foncières 2026 - Premier semestre"), "2026-S1")
        self.assertEqual(dvf_period("Valeurs foncières 2021 - Second semestre"), "2021-S2")
        self.assertIsNone(dvf_period("Notice descriptive des fichiers de valeurs foncières"))

    def test_valid_file_returns_a_summary(self):
        summary = validate_dvf_archive(dvf_zip(), "2024")
        self.assertEqual(summary["rows"], 2)
        self.assertEqual(summary["departments"], 2)
        self.assertEqual((summary["first_date"], summary["last_date"]), ("2024-03-15", "2024-03-15"))

    def test_rejects_departments_that_dvf_does_not_cover(self):
        for department in ("57", "67", "68", "976"):
            with self.subTest(department=department), self.assertRaisesRegex(ValueError, "does not cover"):
                validate_dvf_archive(dvf_zip([dvf_line(department=department)]), "2024")

    def test_rejects_dates_outside_the_period_or_semester(self):
        with self.assertRaisesRegex(ValueError, "outside 2024"):
            validate_dvf_archive(dvf_zip([dvf_line(date="31/12/2023")]), "2024")
        with self.assertRaisesRegex(ValueError, "outside 2024-S1"):
            validate_dvf_archive(dvf_zip([dvf_line(date="01/07/2024")]), "2024-S1")
        self.assertEqual(validate_dvf_archive(dvf_zip([dvf_line(date="01/07/2024")]), "2024-S2")["rows"], 1)

    def test_rejects_structural_changes(self):
        cases = {
            "header differs": dvf_zip(header=[*DVF_COLUMNS[:-1], "Surface du terrain"]),
            "fields": dvf_zip([dvf_line() + "|extra"]),
            "one .txt": dvf_zip(members=("a.txt", "b.txt")),
            "no rows": dvf_zip([]),
            "unknown departments": dvf_zip([dvf_line(department="99")]),
            "not a zip": b"<!DOCTYPE html><title>Erreur</title>",
        }
        for message, content in cases.items():
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                validate_dvf_archive(content, "2024")


class ReiValidationTests(unittest.TestCase):
    def test_csv_year_maps_each_code_to_its_column(self):
        summary = validate_rei_archive(rei_csv_zip(2024), 2024)
        self.assertEqual(summary["format"], "csv")
        self.assertEqual(summary["columns"]["DEP"], 2)
        self.assertEqual(set(summary["columns"]), set(rei_required_codes(2024)))

    def test_required_codes_follow_the_2021_reform(self):
        self.assertIn("E42", rei_required_codes(2020))
        self.assertNotIn("E42", rei_required_codes(2021))
        self.assertIn("E12VOTE_2020", rei_required_codes(2021))
        self.assertNotIn("E12VOTE_2020", rei_required_codes(2022))
        with self.assertRaisesRegex(ValueError, "E12VOTE_2020"):
            validate_rei_archive(rei_csv_zip(2021, codes=rei_required_codes(2022)), 2021)

    def test_rejects_missing_variables_and_wrong_years(self):
        with self.assertRaisesRegex(ValueError, "lacks variables: E13"):
            validate_rei_archive(rei_csv_zip(codes=[c for c in rei_required_codes(2024) if c != "E13"]), 2024)
        with self.assertRaisesRegex(ValueError, "does not match year 2023"):
            validate_rei_archive(rei_csv_zip(2024), 2023)

    def test_xlsx_year_uses_the_dictionary_number_checked_against_the_label(self):
        summary = validate_rei_archive(rei_xlsx_zip(2020, folder="REI-2020-fichier/"), 2020)
        self.assertEqual(summary["format"], "xlsx")
        self.assertEqual(summary["columns"]["DEP"], 1)
        self.assertIn("E42", summary["columns"])

    def test_xlsx_accepts_excel_escapes_and_the_dropped_net_wording(self):
        overrides = {"DEP": "DEPARTEMENT", "E11": "FB_x0020_-_x0020_E11_x0020__x002F__x0020_LIBELLE",
                     "E13": "FB - COMMUNE / MONTANT REEL"}
        self.assertIn("E11", validate_rei_archive(rei_xlsx_zip(2020, overrides), 2020)["columns"])

    def test_xlsx_rejects_a_column_whose_label_does_not_match(self):
        with self.assertRaisesRegex(ValueError, "E12 does not match"):
            validate_rei_archive(rei_xlsx_zip(2022, {"E12": "FB - GFP / TAUX NET"}), 2022)


class FileValidationTests(unittest.TestCase):
    def test_boundaries_must_be_light_complete_polygons(self):
        self.assertEqual(validate_department_boundaries(boundaries())["departments"], 101)
        with self.assertRaisesRegex(ValueError, "lacks departments: 976"):
            validate_department_boundaries(boundaries(DEPARTMENTS - {"976"}))
        with self.assertRaisesRegex(ValueError, "polygon"):
            validate_department_boundaries(boundaries(geometry="Point"))
        with self.assertRaisesRegex(ValueError, "budget"):
            validate_department_boundaries(b" " * (BOUNDARIES_MAX_BYTES + 1))

    def test_hicp_must_be_the_france_all_items_2015_index(self):
        self.assertEqual(validate_hicp(hicp())["november_years"], [2015, 2026])
        with self.assertRaisesRegex(ValueError, "unit"):
            validate_hicp(hicp(unit="I25"))
        with self.assertRaisesRegex(ValueError, "November values for 2019"):
            validate_hicp(hicp(skip_year=2019))


class FakeResponse:
    def __init__(self, url, content):
        self.url = url
        self.content = content
        self.status_code = 200
        self.headers = {"content-type": "application/octet-stream"}

    def raise_for_status(self):
        return None

    def json(self):
        return json.loads(self.content)


class FakeSession:
    """Serve the data.gouv.fr dataset API and the files it lists."""

    def __init__(self, routes):
        self.routes = routes
        self.headers = {}
        self.requested = []

    def get(self, url, **_kwargs):
        self.requested.append(url)
        if url not in self.routes:
            raise AssertionError(f"Unexpected request: {url}")
        return FakeResponse(url, self.routes[url])


DVF_API = DATA_GOUV_DATASET_API + HOUSING_DATA_GOUV_DOWNLOADS["dgfip_dvf"]["dataset_slug"] + "/"


def dvf_routes(files):
    resources = [{"title": "Notice descriptive des fichiers de valeurs foncières",
                  "url": "https://static.data.gouv.fr/resources/notice.pdf"}]
    routes = {}
    for title, (url, content) in files.items():
        resources.append({"title": title, "url": url, "last_modified": "2026-10-12T17:16:40"})
        routes[url] = content
    routes[DVF_API] = json.dumps({"resources": resources}).encode()
    return routes


URL_2024 = "https://static.data.gouv.fr/resources/dvf/20261012/valeursfoncieres-2024.txt.zip"
URL_2021 = "https://static.data.gouv.fr/resources/dvf/20261012/valeursfoncieres-2021-s2.txt.zip"


class HousingFetchTests(unittest.TestCase):
    def fetch(self, root, routes, sources=("dgfip_dvf",), refresh=False):
        session = FakeSession(routes)
        with patch("france_dashboard.fetch.requests.Session", return_value=session):
            result = fetch_all(root, refresh=refresh, source_ids=list(sources))
        return result, session

    def manifest(self, root):
        return json.loads((root / "manifest.json").read_text(encoding="utf-8"))["sources"]

    def test_archives_each_dvf_period_with_its_validation(self):
        semester = dvf_zip([dvf_line(date="20/09/2021")], members=("ValeursFoncieres-2021-S2.txt",))
        routes = dvf_routes({"Valeurs foncières 2024": (URL_2024, dvf_zip()),
                             "Valeurs foncières 2021 - Second semestre": (URL_2021, semester)})
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(self.fetch(root, routes)[0], (1, 0))
            record = self.manifest(root)["dgfip_dvf"]
            self.assertEqual(record["publisher"], "DGFiP")
            self.assertEqual(set(record["files"]), {"2024", "2021-S2"})
            entry = record["files"]["2024"]
            self.assertEqual(entry["path"], "dgfip_dvf/2024_valeursfoncieres-2024.txt.zip")
            self.assertEqual(entry["validation"]["rows"], 2)
            self.assertEqual(entry["source_release"], "2026-10-12T17:16:40")
            self.assertTrue((root / entry["path"]).is_file())

            (result, session) = self.fetch(root, routes)
            self.assertEqual(result, (0, 0))
            self.assertEqual(session.requested, [DVF_API])

    def test_a_changed_file_is_archived_beside_the_old_one(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fetch(root, dvf_routes({"Valeurs foncières 2024": (URL_2024, dvf_zip())}))
            first = self.manifest(root)["dgfip_dvf"]["files"]["2024"]
            updated = dvf_zip([dvf_line(), dvf_line(department="33"), dvf_line(department="75")])
            routes = dvf_routes({"Valeurs foncières 2024": (URL_2024, updated)})
            self.assertEqual(self.fetch(root, routes, refresh=True)[0], (1, 0))
            record = self.manifest(root)["dgfip_dvf"]
            self.assertEqual(record["history"], [first])
            self.assertEqual(record["files"]["2024"]["validation"]["rows"], 3)
            self.assertTrue((root / first["path"]).is_file())
            self.assertNotEqual(record["files"]["2024"]["path"], first["path"])

            self.assertEqual(self.fetch(root, routes, refresh=True)[0], (0, 0))
            self.assertEqual(len(self.manifest(root)["dgfip_dvf"]["history"]), 1)

    def test_a_year_removed_by_the_publisher_stays_archived(self):
        semester = dvf_zip([dvf_line(date="20/09/2021")])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fetch(root, dvf_routes({"Valeurs foncières 2021 - Second semestre": (URL_2021, semester),
                                         "Valeurs foncières 2024": (URL_2024, dvf_zip())}))
            self.fetch(root, dvf_routes({"Valeurs foncières 2024": (URL_2024, dvf_zip())}))
            entry = self.manifest(root)["dgfip_dvf"]["files"]["2021-S2"]
            self.assertIn("retired_at_source", entry)
            self.assertTrue((root / entry["path"]).is_file())

    def test_invalid_files_and_foreign_hosts_are_not_archived(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bad = dvf_routes({"Valeurs foncières 2024": (URL_2024, dvf_zip([dvf_line(department="57")]))})
            self.assertEqual(self.fetch(root, bad)[0], (0, 1))
            self.assertEqual(self.manifest(root)["dgfip_dvf"]["files"], {})
            self.assertFalse((root / "dgfip_dvf").exists())

            foreign = dvf_routes({"Valeurs foncières 2024": ("https://example.test/vf.zip", dvf_zip())})
            (result, session) = self.fetch(root, foreign)
            self.assertEqual(result, (0, 1))
            self.assertEqual(session.requested, [DVF_API])

    def test_rei_requires_every_configured_year(self):
        spec = HOUSING_DATA_GOUV_DOWNLOADS["dgfip_rei"]
        api = DATA_GOUV_DATASET_API + spec["dataset_slug"] + "/"
        resources, routes = [], {}
        for year in spec["years"]:
            url = f"https://data.economie.gouv.fr/api/v2/catalog/datasets/rei/attachments/rei_{year}_zip"
            resources.append({"title": f"REI-{year}-fichier-notice-trace.zip", "url": url})
            routes[url] = rei_xlsx_zip(year) if year <= 2022 else rei_csv_zip(year)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            routes[api] = json.dumps({"resources": resources[1:]}).encode()
            self.assertEqual(self.fetch(root, routes, ("dgfip_rei",))[0], (0, 1))
            routes[api] = json.dumps({"resources": resources}).encode()
            self.assertEqual(self.fetch(root, routes, ("dgfip_rei",))[0], (1, 0))
            files = self.manifest(root)["dgfip_rei"]["files"]
            self.assertEqual(sorted(files), [str(year) for year in spec["years"]])
            self.assertEqual(files["2020"]["validation"]["format"], "xlsx")
            self.assertEqual(files["2025"]["validation"]["format"], "csv")

    def test_single_files_are_validated_and_attributed(self):
        routes = {HOUSING_FILE_DOWNLOADS["contours_departements"]["url"]: boundaries(),
                  HOUSING_FILE_DOWNLOADS["eurostat_hicp_monthly_fr"]["url"]: hicp(unit="I25")}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result, _ = self.fetch(root, routes, ("contours_departements", "eurostat_hicp_monthly_fr"))
            self.assertEqual(result, (1, 1))
            sources = self.manifest(root)
            self.assertNotIn("eurostat_hicp_monthly_fr", sources)
            record = sources["contours_departements"]
            self.assertEqual(record["license"], "Open Database License (ODbL) 1.0")
            self.assertIn("ODbL", record["attribution"])
            self.assertEqual(record["validation"]["departments"], 101)

    def test_housing_sources_are_not_part_of_a_full_fetch(self):
        empty = {name: {} for name in (
            "RAW_DOWNLOADS", "SURVEY_DOWNLOADS", "DREES_SURVEY_DOWNLOAD", "INSEE_RSA_POPULATION_DOWNLOADS",
            "INSEE_ANNUAL_POPULATION_DOWNLOADS", "DREES_RSA_DOWNLOADS", "INTERNATIONAL_DOWNLOADS",
            "EUROSTAT_SERIES", "DEMOGRAPHY_EUROSTAT_SERIES", "SECTOR_EUROSTAT_SERIES",
            "FILOSOFI_DOWNLOADS")}
        session = FakeSession({})
        with tempfile.TemporaryDirectory() as directory, \
                patch.multiple("france_dashboard.fetch", **empty), \
                patch("france_dashboard.fetch.requests.Session", return_value=session):
            self.assertEqual(fetch_all(Path(directory)), (0, 0))
        self.assertEqual(session.requested, [])


def shared_strings_xlsx(header, shared_index_offset=0):
    """A hand-written workbook whose header uses shared strings (t="s"), as Excel writes it.

    openpyxl writes inline strings, so this is the only fixture for the path
    real REI files take.
    """
    namespace = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    strings = "".join(
        f"<si><r><t>{label[:3]}</t></r><r><t>{label[3:]}</t></r></si>" for label in header)
    cells = "".join(f'<c r="{chr(65 + index)}1" t="s"><v>{index + shared_index_offset}</v></c>'
                    for index in range(len(header)))
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as book:
        book.writestr("xl/sharedStrings.xml", f'<sst xmlns="{namespace}">{strings}</sst>')
        book.writestr("xl/worksheets/sheet1.xml",
                      f'<worksheet xmlns="{namespace}"><sheetData><row r="1">{cells}</row>'
                      f'<row r="2"><c r="A2"><v>1</v></c></row></sheetData></worksheet>')
    return output.getvalue()


def rei_shared_strings_zip(year=2020, shared_index_offset=0, trace=None):
    codes = ["DIR", *rei_required_codes(year)]
    labels = {code: f"FB - {code} / LIBELLE" for code in codes}
    rows = [("NUMERO_DE_VARIABLE", "NOM_DE_VARIABLE", "LONGUEUR", "TITRE")]
    rows += [(number, code, 6, labels[code]) for number, code in enumerate(codes, start=1)]
    header = [labels[code] for code in codes]
    header[1] = header[1].replace(" ", "_x0020_", 1)  # Excel escape, as in the 2020 file
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr(f"REI_{year}.xlsx", shared_strings_xlsx(header, shared_index_offset))
        archive.writestr(f"TRACE_REI_{year}.xlsx", _workbook_bytes(rows) if trace is None else trace)
    return output.getvalue()


class ReviewRegressionTests(unittest.TestCase):
    """Cases found in the PR review: each one failed or crashed before the fix."""

    def test_xlsx_header_read_through_shared_strings(self):
        summary = validate_rei_archive(rei_shared_strings_zip(), 2020)
        self.assertEqual(summary["format"], "xlsx")
        self.assertEqual(summary["columns"][rei_required_codes(2020)[0]], 1)
        with self.assertRaisesRegex(ValueError, "missing shared string"):
            validate_rei_archive(rei_shared_strings_zip(shared_index_offset=500), 2020)

    def test_a_corrupt_trace_is_not_reported_as_a_bad_download(self):
        with self.assertRaisesRegex(ValueError, "TRACE dictionary is not a readable workbook"):
            validate_rei_archive(rei_shared_strings_zip(trace=b"PK not a workbook"), 2020)

    def test_duplicate_rei_file_names_in_two_folders_are_rejected(self):
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w") as archive:
            for folder in ("a/", "b/"):
                archive.writestr(f"{folder}REI_2024.csv", b"DIR\r\n")
            archive.writestr("TRACE_REI_2024.xlsx", b"")
        with self.assertRaisesRegex(ValueError, "one data file"):
            validate_rei_archive(output.getvalue(), 2024)

    def test_dvf_dates_must_be_real_and_zero_padded(self):
        for date in ("31/02/2024", "5/03/2024", "15-03-2024"):
            with self.subTest(date=date), self.assertRaisesRegex(ValueError, "dated outside"):
                validate_dvf_archive(dvf_zip([dvf_line(date=date)]), "2024")
        self.assertEqual(validate_dvf_archive(dvf_zip([dvf_line(date="29/02/2024")]), "2024")["rows"], 1)

    def test_a_member_without_line_breaks_is_rejected_quickly(self):
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w") as archive:
            archive.writestr("ValeursFoncieres-2024.txt", "x" * 50_000)
        with self.assertRaisesRegex(ValueError, "longer than"):
            validate_dvf_archive(output.getvalue(), "2024")

    def test_damaged_or_encrypted_members_raise_value_errors(self):
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("ValeursFoncieres-2024.txt", "|".join(DVF_COLUMNS) + "\n" + dvf_line() * 200)
        damaged = bytearray(output.getvalue())
        start = 30 + len("ValeursFoncieres-2024.txt")  # member data follows the local header
        damaged[start + 10:start + 60] = b"\xff" * 50
        encrypted = bytearray(output.getvalue())
        encrypted[6] |= 0x01  # general purpose flag: encrypted
        central = encrypted.rfind(b"PK\x01\x02")
        encrypted[central + 8] |= 0x01
        for content in (bytes(damaged), bytes(encrypted)):
            with self.subTest(content=content[:8]), self.assertRaises(ValueError):
                validate_dvf_archive(content, "2024")

    def test_malformed_json_structures_raise_value_errors(self):
        for content in (b"[]", b'{"type": "FeatureCollection", "features": [1]}'):
            with self.subTest(content=content), self.assertRaises(ValueError):
                validate_department_boundaries(content)
        no_time = json.loads(hicp())
        del no_time["dimension"]["time"]
        for content in (b"[]", json.dumps(no_time).encode()):
            with self.subTest(content=content), self.assertRaises(ValueError):
                validate_hicp(content)


class RedirectingSession(FakeSession):
    def __init__(self, routes, redirects):
        super().__init__(routes)
        self.redirects = redirects

    def get(self, url, **kwargs):
        response = super().get(url, **kwargs)
        response.url = self.redirects.get(url, url)
        return response


class ReviewFetchTests(unittest.TestCase):
    """Fetch-level cases from the PR review."""

    fetch = HousingFetchTests.fetch
    manifest = HousingFetchTests.manifest

    def test_a_new_release_is_fetched_without_refresh(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fetch(root, dvf_routes({"Valeurs foncières 2024": (URL_2024, dvf_zip())}))
            first = self.manifest(root)["dgfip_dvf"]["files"]["2024"]
            new_url = URL_2024.replace("20261012", "20270415")
            revised = dvf_zip([dvf_line(), dvf_line(department="33"), dvf_line(department="75")])
            routes = dvf_routes({"Valeurs foncières 2024": (new_url, revised)})
            self.assertEqual(self.fetch(root, routes)[0], (1, 0))
            record = self.manifest(root)["dgfip_dvf"]
            self.assertEqual(record["history"], [first])
            self.assertEqual(record["files"]["2024"]["source_url"], new_url)
            self.assertEqual(record["files"]["2024"]["validation"]["rows"], 3)
            # Same release on the next run: nothing downloaded.
            (result, session) = self.fetch(root, routes)
            self.assertEqual((result, session.requested), ((0, 0), [DVF_API]))

    def test_a_new_release_date_with_the_same_bytes_only_updates_the_record(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            routes = dvf_routes({"Valeurs foncières 2024": (URL_2024, dvf_zip())})
            self.fetch(root, routes)
            api = json.loads(routes[DVF_API])
            api["resources"][1]["last_modified"] = "2027-04-15T10:00:00"
            routes[DVF_API] = json.dumps(api).encode()
            self.assertEqual(self.fetch(root, routes)[0], (0, 0))
            record = self.manifest(root)["dgfip_dvf"]
            self.assertNotIn("history", record)
            self.assertEqual(record["files"]["2024"]["source_release"], "2027-04-15T10:00:00")
            (_, session) = self.fetch(root, routes)
            self.assertEqual(session.requested, [DVF_API])

    def test_a_period_back_at_source_loses_its_retired_flag(self):
        semester = dvf_zip([dvf_line(date="20/09/2021")])
        both = {"Valeurs foncières 2021 - Second semestre": (URL_2021, semester),
                "Valeurs foncières 2024": (URL_2024, dvf_zip())}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fetch(root, dvf_routes(both))
            self.fetch(root, dvf_routes({"Valeurs foncières 2024": (URL_2024, dvf_zip())}))
            self.fetch(root, dvf_routes(both))
            self.assertNotIn("retired_at_source", self.manifest(root)["dgfip_dvf"]["files"]["2021-S2"])

    def test_a_redirect_off_the_allowed_hosts_is_not_archived(self):
        routes = dvf_routes({"Valeurs foncières 2024": (URL_2024, dvf_zip())})
        session = RedirectingSession(routes, {URL_2024: "http://static.data.gouv.fr/vf.zip"})
        with tempfile.TemporaryDirectory() as directory, \
                patch("france_dashboard.fetch.requests.Session", return_value=session):
            root = Path(directory)
            self.assertEqual(fetch_all(root, source_ids=["dgfip_dvf"]), (0, 1))
            self.assertEqual(self.manifest(root)["dgfip_dvf"]["files"], {})

    def test_malformed_single_files_fail_alone_and_refresh_keeps_history(self):
        boundary_url = HOUSING_FILE_DOWNLOADS["contours_departements"]["url"]
        hicp_url = HOUSING_FILE_DOWNLOADS["eurostat_hicp_monthly_fr"]["url"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result, _ = self.fetch(root, {boundary_url: b"[]", hicp_url: hicp()},
                                   ("contours_departements", "eurostat_hicp_monthly_fr"))
            self.assertEqual(result, (1, 1))
            self.fetch(root, {boundary_url: boundaries()}, ("contours_departements",))
            first = self.manifest(root)["contours_departements"]
            changed = set(DEPARTMENTS) | {"99"}
            self.assertEqual(self.fetch(root, {boundary_url: boundaries(changed)}, ("contours_departements",),
                                        refresh=True)[0], (1, 0))
            record = self.manifest(root)["contours_departements"]
            self.assertEqual(record["history"], [first])
            self.assertTrue((root / first["path"]).is_file())


if __name__ == "__main__":
    unittest.main()
