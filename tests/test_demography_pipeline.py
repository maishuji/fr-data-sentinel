"""Offline fixtures for the audited demographic source contracts."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from zipfile import ZipFile

from openpyxl import Workbook

from france_dashboard.countries import country_code_from_source_label, display_source_entity
from france_dashboard.demography_pipeline import load_demography_series, parse_taiwan, parse_wdi
from france_dashboard.international import (
    INTERNATIONAL_INDICATORS, INTERNATIONAL_SOURCES, REQUIRED_INTERNATIONAL_INDICATOR_FIELDS,
)
from france_dashboard.pipeline import prepare_data
from france_dashboard.fetch import _wdi_content, _get_with_retries


def wdi(code, value, vintage="2026-07-13"):
    return [{"page": 1, "pages": 1, "total": 2, "sourceid": "2", "lastupdated": vintage},
            [{"countryiso3code": "JPN", "indicator": {"id": code}, "date": "2024", "value": value,
              "decimal": 1, "obs_status": ""},
             {"countryiso3code": "JPN", "indicator": {"id": code}, "date": "2025", "value": None}]]


def taiwan_rows():
    return [["年月", "出生 Birth", "率 Rate", "", "", "死亡 Death", "率 Rate", "", "",
             "自然 Natural", "率 Rate"],
            ["一一四年 2025", 107812, 4.62, "", "", 200268, 8.58, "", "", -92456, -3.96],
            ["一一五年 2026", 61742, 2.6, "", "", 132098, 5.6, "", "", -70356, -3.0],
            ["1月 2025", 10, 1, "", "", 20, 2, "", "", -10, -1]]


class DemographyTests(unittest.TestCase):
    def test_countries_and_registry(self):
        for alias in ("DK", "DNK", "Denmark"):
            self.assertEqual(country_code_from_source_label(alias), "DK")
        self.assertEqual(display_source_entity("TW", "Taiwan, Province of China"), "Taiwan (ROC)")
        for name in ("birth_rate", "death_rate", "natural_change_rate", "births", "deaths", "natural_change"):
            indicator = INTERNATIONAL_INDICATORS["international_" + name]
            self.assertTrue(REQUIRED_INTERNATIONAL_INDICATOR_FIELDS <= indicator.keys())
            self.assertIn(indicator["source_id"], INTERNATIONAL_SOURCES)

    def test_wdi_null_zero_errors_and_pagination(self):
        self.assertEqual(parse_wdi([{"total": 0}, None])[1], [])
        self.assertEqual(parse_wdi(wdi("SP.DYN.CBRT.IN", 0))[1][0]["value"], 0)
        for document in ([{"message": "error"}], [{"pages": 2}, []], [{"total": 1}, None]):
            with self.assertRaises(ValueError):
                parse_wdi(document)
        with self.assertRaises(ValueError):
            parse_wdi(wdi("SP.DYN.CBRT.IN", 1), "KOR", "SP.DYN.CBRT.IN")

    def test_fetch_pagination_and_bounded_retries(self):
        first = wdi("SP.DYN.CBRT.IN", 0)
        first[0].update({"pages": 2, "total": 2})
        first[1] = first[1][:1]
        second = wdi("SP.DYN.CBRT.IN", 1)
        second[0].update({"pages": 2, "page": 2, "total": 2})
        second[1] = second[1][1:]
        response = Mock(content=json.dumps(second).encode())
        session = Mock()
        session.get.return_value = response
        spec = {"url": "https://example.test?format=json", "wdi_country": "JPN",
                "wdi_indicator": "SP.DYN.CBRT.IN"}
        content, vintage = _wdi_content(session, json.dumps(first).encode(), spec)
        self.assertEqual(len(json.loads(content)[1]), 2)
        self.assertEqual(len(vintage["original_pages"]), 2)
        self.assertIn("page=2", session.get.call_args.args[0])
        second[0]["lastupdated"] = "different"
        response.content = json.dumps(second).encode()
        with self.assertRaises(ValueError):
            _wdi_content(session, json.dumps(first).encode(), spec)
        import requests  # pylint: disable=import-outside-toplevel
        session.get.side_effect = requests.ConnectionError("offline")
        session.get.reset_mock()
        with self.assertRaises(requests.ConnectionError):
            _get_with_retries(session, "https://example.test", timeout=1)
        self.assertEqual(session.get.call_count, 3)

    def test_xlsx_annual_header_and_balance_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "current.xlsx"
            workbook = Workbook()
            workbook.active.title = "年月monthly"
            for row in taiwan_rows():
                workbook.active.append(row)
            workbook.save(path)
            self.assertEqual(parse_taiwan(path), [("2025", {
                "births": 107812.0, "birth_rate": 4.62, "deaths": 200268.0,
                "death_rate": 8.58, "natural_change": -92456.0, "natural_change_rate": -3.96})])
            workbook.active["J2"] = 0
            workbook.save(path)
            with self.assertRaises(ValueError):
                parse_taiwan(path)
            workbook.active["B1"] = "wrong"
            workbook.save(path)
            with self.assertRaises(ValueError):
                parse_taiwan(path)
            workbook.close()

    def test_ods_native_precision_and_repeated_cells(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "archive.ods"
            xml = '''<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"><table:table table:name="年月monthly">'''
            for row in taiwan_rows()[:2]:
                xml += '<table:table-row>'
                for value in row:
                    if isinstance(value, (int, float)):
                        xml += f'<table:table-cell office:value="{value}"><text:p>rounded</text:p></table:table-cell>'
                    else:
                        xml += f'<table:table-cell><text:p>{value}</text:p></table:table-cell>'
                xml += '<table:covered-table-cell table:number-columns-repeated="100"/></table:table-row>'
            xml += '</table:table></office:document-content>'
            with ZipFile(path, "w") as archive:
                archive.writestr("content.xml", xml)
            self.assertEqual(parse_taiwan(path)[0][1]["birth_rate"], 4.62)

    def test_wdi_independent_weo_vintage_and_gold_negative_balance(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = {}
            for name, code, value in (("birth_rate", "SP.DYN.CBRT.IN", 5.7),
                                      ("death_rate", "SP.DYN.CDRT.IN", 13.3)):
                path = root / (name + ".json")
                path.write_text(json.dumps(wdi(code, value)), encoding="utf-8")
                sources["wdi_jp_" + name] = {"path": path.name, "sha256": name,
                                             "retrieved_at": "2026-10-03", "source_url": "https://example.test"}
            (root / "manifest.json").write_text(json.dumps({"sources": sources}), encoding="utf-8")
            frame = load_demography_series(root)[0]
            self.assertEqual(len(frame), 3)
            balance = frame[frame["indicator_id"].eq("international_natural_change_rate")].iloc[0]
            self.assertAlmostEqual(balance["value"], -7.6)
            self.assertIn('"sha256": "death_rate"', balance["notes"])
            with (patch("france_dashboard.pipeline.load_residence_title_series", return_value=[]),
                  patch("france_dashboard.pipeline.load_insee_population_series", return_value=[]),
                  patch("france_dashboard.pipeline.load_recorded_safety", return_value=None),
                  patch("france_dashboard.pipeline.load_safety_nationality_series", return_value=[])):
                gold = prepare_data(root, root, root / "gold", root / "silver", root / "legacy")
            self.assertAlmostEqual(gold.loc[gold["indicator_id"].eq("international_natural_change_rate"), "value"].iloc[0], -7.6)
            document = wdi("SP.DYN.CDRT.IN", 13.3, "2026-08-01")
            (root / "death_rate.json").write_text(json.dumps(document), encoding="utf-8")
            self.assertEqual(len(load_demography_series(root)[0]), 2)

    def test_eurostat_sparse_zero_flags_and_forecast(self):
        spec = {"dataset": "demo_gind", "filters": {"freq": "A", "geo": "FR", "indic_de": "NATGROW"},
                "indicator_id": "international_natural_change", "country": "FR"}
        document = {"id": ["freq", "indic_de", "geo", "time"], "size": [1, 1, 1, 4],
                    "dimension": {key: {"category": {"index": [value]}} for key, value in spec["filters"].items()},
                    "value": {"0": 0, "2": -20, "3": 10}, "status": {"2": "bp", "3": "f"}}
        document["dimension"]["time"] = {"category": {"index": {"2014": 0, "2015": 1, "2016": 2, "2017": 3}}}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "series.json").write_text(json.dumps(document), encoding="utf-8")
            (root / "manifest.json").write_text(json.dumps({"sources": {"fixture": {"path": "series.json"}}}), encoding="utf-8")
            with patch("france_dashboard.demography_pipeline.DEMOGRAPHY_EUROSTAT_SERIES", {"fixture": spec}):
                frame = load_demography_series(root)[0]
            self.assertEqual(frame["value"].tolist(), [0, -20])
            self.assertTrue(frame["break_id"].ne("").all())
            self.assertIn("bp", frame.iloc[1]["status"])
