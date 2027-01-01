# pylint: disable=too-few-public-methods
"""Sector and car industry series (PRD economy-sectors, ADRs 0014 and 0015)."""

import copy
import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import requests

from france_dashboard.eurostat import eurostat_status, normalize_flags, parse_jsonstat_cube
from france_dashboard.fetch import fetch_all
from france_dashboard.quality import validate_sector_observations
from france_dashboard.sector_pipeline import (
    CAR_EMPLOYMENT_SHARE, CAR_PRODUCTION_INDEX, CAR_VALUE_ADDED_SHARE, SECTOR_SHARE, load_sector_series,
)
from france_dashboard.sources import SECTOR_EUROSTAT_SERIES

FIXTURES = Path(__file__).parent / "fixtures" / "eurostat_sectors"


def _documents():
    return {source_id: json.loads((FIXTURES / f"{source_id}.json").read_text(encoding="utf-8"))
            for source_id in SECTOR_EUROSTAT_SERIES}


def _load(documents):
    """Write the documents as a Bronze archive and load it."""
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        sources = {}
        for source_id, document in documents.items():
            (root / f"{source_id}.json").write_text(json.dumps(document), encoding="utf-8")
            sources[source_id] = {"path": f"{source_id}.json", "retrieved_at": "2027-01-01T19:39:22Z"}
        (root / "manifest.json").write_text(json.dumps({"sources": sources}), encoding="utf-8")
        frames = load_sector_series(root)
    return frames[0] if frames else pd.DataFrame()


def _cell_position(document, **codes):
    """Flat JSON-stat position of the cell with these codes."""
    position = 0
    for dimension_id, size in zip(document["id"], document["size"]):
        index = document["dimension"][dimension_id]["category"]["index"]
        position = position * size + index[codes[dimension_id]] if dimension_id in codes else position * size
    return str(position)


def _row(frame, indicator_id, geography_id, category, period):
    rows = frame[(frame["indicator_id"] == indicator_id) & (frame["geography_id"] == geography_id)
                 & (frame["category"] == category) & (frame["period"] == period)]
    return rows.iloc[0] if len(rows) == 1 else None


class FlagTests(unittest.TestCase):
    def test_flags_are_matched_without_case_or_separator(self):
        self.assertEqual(normalize_flags("|C"), "c")
        self.assertEqual(eurostat_status("C"), "confidentiel")
        self.assertEqual(eurostat_status("|C"), "confidentiel")
        self.assertEqual(eurostat_status("p"), "provisoire")
        self.assertEqual(eurostat_status(""), "published")
        self.assertEqual(eurostat_status("q"), "q")


class CubeParserTests(unittest.TestCase):
    def test_every_cell_keeps_its_codes_value_and_flags(self):
        document = {
            "id": ["geo", "time"], "size": [2, 2],
            "dimension": {
                "geo": {"category": {"index": {"FR": 0, "DE": 1}}},
                "time": {"category": {"index": ["2023", "2024"]}},
            },
            "value": {"0": 1.5, "1": 2.0, "3": 4.0},
            "status": {"1": "p", "2": "|C"},
        }
        cells = parse_jsonstat_cube(document)
        self.assertEqual(cells, [
            {"geo": "FR", "time": "2023", "value": 1.5, "flags": ""},
            {"geo": "FR", "time": "2024", "value": 2.0, "flags": "p"},
            {"geo": "DE", "time": "2023", "value": None, "flags": "c"},
            {"geo": "DE", "time": "2024", "value": 4.0, "flags": ""},
        ])

    def test_a_dimension_that_does_not_match_its_size_is_refused(self):
        document = {"id": ["geo", "time"], "size": [2, 1],
                    "dimension": {"geo": {"category": {"index": {"FR": 0}}},
                                  "time": {"category": {"index": {"2024": 0}}}},
                    "value": {}}
        with self.assertRaises(ValueError):
            parse_jsonstat_cube(document)


class FrozenFixtureTests(unittest.TestCase):
    """Figures of the ADR 0014 and 0015 context sections, from the 2027-01-01 responses."""

    @classmethod
    def setUpClass(cls):
        cls.frame = _load(_documents())

    def test_the_rows_pass_the_quality_checks(self):
        validate_sector_observations(self.frame)

    def test_car_value_added_share_of_france(self):
        first = _row(self.frame, CAR_VALUE_ADDED_SHARE, "FR", "C29", "1995")
        self.assertEqual((first["count"], first["denominator_value"]), (12716.1, 1090855.3))
        self.assertAlmostEqual(first["value"], 1.17, places=2)
        last = _row(self.frame, CAR_VALUE_ADDED_SHARE, "FR", "C29", "2024")
        self.assertAlmostEqual(last["value"], 0.568, places=3)
        self.assertEqual(last["status"], "provisoire")
        # 2025 is not published yet for C29: no row, and no error.
        self.assertIsNone(_row(self.frame, CAR_VALUE_ADDED_SHARE, "FR", "C29", "2025"))

    def test_car_employment_of_france(self):
        self.assertEqual(_row(self.frame, CAR_EMPLOYMENT_SHARE, "FR", "C29", "1995")["count"], 198.6)
        self.assertEqual(_row(self.frame, CAR_EMPLOYMENT_SHARE, "FR", "C29", "2024")["count"], 100.9)

    def test_sector_shares_cover_france_and_the_eu(self):
        industry = _row(self.frame, SECTOR_SHARE, "FR", "B-E", "2025")
        self.assertAlmostEqual(industry["value"], 13.45, places=2)
        self.assertEqual(industry["geography_name"], "France")
        europe = _row(self.frame, SECTOR_SHARE, "EU27_2020", "B-E", "1995")
        self.assertAlmostEqual(europe["value"], 23.3, places=1)
        self.assertIsNone(_row(self.frame, SECTOR_SHARE, "FR", "TOTAL", "2025"))

    def test_monthly_index(self):
        values = {period: _row(self.frame, CAR_PRODUCTION_INDEX, "FR", "C29", period)["value"]
                  for period in ("2025-10", "2026-08", "2026-10")}
        self.assertEqual(values, {"2025-10": 101.8, "2026-08": 92.3, "2026-10": 98.7})
        index = self.frame[self.frame["indicator_id"] == CAR_PRODUCTION_INDEX]
        self.assertEqual((index["period"].min(), index["period"].max()), ("2015-01", "2026-10"))

    def test_a_published_break_opens_a_segment(self):
        row = _row(self.frame, CAR_VALUE_ADDED_SHARE, "IT", "C29", "2010")
        self.assertTrue(row["break_id"].endswith("_2010_rupture"))

    def test_every_row_carries_the_comparison_fields(self):
        self.assertTrue(self.frame["comparability"].eq("comparable").all())
        self.assertEqual(_row(self.frame, CAR_VALUE_ADDED_SHARE, "DE", "C29", "2024")["source_entity"], "Germany")
        self.assertEqual(_row(self.frame, CAR_VALUE_ADDED_SHARE, "DE", "C29", "2024")["geography_name"], "Allemagne")


class BadFixtureTests(unittest.TestCase):
    def setUp(self):
        self.documents = _documents()

    def test_a_silent_gap_blocks_the_build(self):
        document = self.documents["eurostat_car_value_added"]
        del document["value"][_cell_position(document, geo="FR", nace_r2="C29", time="2010")]
        with self.assertRaisesRegex(ValueError, "missing without a flag in 2010"):
            _load(self.documents)

    def test_a_confidential_value_is_kept_without_a_number(self):
        document = self.documents["eurostat_car_value_added"]
        position = _cell_position(document, geo="FR", nace_r2="C29", time="2010")
        del document["value"][position]
        document.setdefault("status", {})[position] = "|C"
        frame = _load(self.documents)
        row = _row(frame, CAR_VALUE_ADDED_SHARE, "FR", "C29", "2010")
        self.assertTrue(math.isnan(row["value"]))
        self.assertEqual(row["status"], "confidentiel")
        validate_sector_observations(frame)

    def test_an_extra_dimension_is_refused(self):
        document = self.documents["eurostat_car_value_added"]
        document["id"].insert(1, "s_adj")
        document["size"].insert(1, 1)
        document["dimension"]["s_adj"] = {"category": {"index": {"NSA": 0}}}
        with self.assertRaisesRegex(ValueError, "unexpected Eurostat dimensions"):
            _load(self.documents)

    def test_a_break_on_the_total_alone_opens_a_segment(self):
        document = self.documents["eurostat_car_value_added"]
        document["status"].pop(_cell_position(document, geo="IT", nace_r2="C29", time="2010"), None)
        document["status"][_cell_position(document, geo="IT", nace_r2="TOTAL", time="2010")] = "b"
        row = _row(_load(self.documents), CAR_VALUE_ADDED_SHARE, "IT", "C29", "2010")
        self.assertTrue(row["break_id"].endswith("_2010_rupture"))
        self.assertEqual(row["denominator_status"], "rupture de série")

    def test_a_break_in_a_year_without_value_moves_to_the_next_year(self):
        document = self.documents["eurostat_car_value_added"]
        position = _cell_position(document, geo="FR", nace_r2="C29", time="2010")
        del document["value"][position]
        document["status"][position] = "bc"
        frame = _load(self.documents)
        self.assertTrue(math.isnan(_row(frame, CAR_VALUE_ADDED_SHARE, "FR", "C29", "2010")["value"]))
        self.assertTrue(_row(frame, CAR_VALUE_ADDED_SHARE, "FR", "C29", "2011")["break_id"].endswith("_2011_rupture"))
        validate_sector_observations(frame)

    def test_a_not_significant_flag_excuses_a_missing_value(self):
        document = self.documents["eurostat_car_employment"]
        position = _cell_position(document, geo="ES", nace_r2="C29", time="2005")
        del document["value"][position]
        document.setdefault("status", {})[position] = "n"
        frame = _load(self.documents)
        self.assertEqual(_row(frame, CAR_EMPLOYMENT_SHARE, "ES", "C29", "2005")["status"], "non significatif")
        validate_sector_observations(frame)

    def test_a_flag_on_the_total_does_not_excuse_a_missing_industry_value(self):
        document = self.documents["eurostat_car_value_added"]
        del document["value"][_cell_position(document, geo="FR", nace_r2="C29", time="2010")]
        document["status"][_cell_position(document, geo="FR", nace_r2="TOTAL", time="2010")] = "p"
        with self.assertRaisesRegex(ValueError, "missing without a flag in 2010"):
            _load(self.documents)

    def test_a_qualifying_flag_does_not_excuse_a_missing_value(self):
        document = self.documents["eurostat_sector_value_added"]
        position = _cell_position(document, geo="FR", nace_r2="F", time="2010")
        del document["value"][position]
        document.setdefault("status", {})[position] = "p"
        with self.assertRaisesRegex(ValueError, "missing without a flag in 2010"):
            _load(self.documents)

    def test_a_confidential_total_keeps_a_row_without_a_number(self):
        document = self.documents["eurostat_car_value_added"]
        position = _cell_position(document, geo="FR", nace_r2="TOTAL", time="2010")
        del document["value"][position]
        document["status"][position] = "c"
        row = _row(_load(self.documents), CAR_VALUE_ADDED_SHARE, "FR", "C29", "2010")
        self.assertTrue(math.isnan(row["value"]))
        self.assertEqual(row["denominator_status"], "confidentiel")

    def test_each_absent_input_needs_its_own_flag(self):
        document = self.documents["eurostat_car_value_added"]
        part = _cell_position(document, geo="FR", nace_r2="C29", time="2010")
        del document["value"][part]
        document["status"][part] = "c"
        del document["value"][_cell_position(document, geo="FR", nace_r2="TOTAL", time="2010")]
        with self.assertRaisesRegex(ValueError, "missing without a flag in 2010"):
            _load(self.documents)

    def test_an_unknown_flag_next_to_a_missing_flag_is_kept(self):
        document = self.documents["eurostat_car_value_added"]
        position = _cell_position(document, geo="FR", nace_r2="C29", time="2010")
        del document["value"][position]
        document["status"][position] = "cx"
        frame = _load(self.documents)
        self.assertEqual(_row(frame, CAR_VALUE_ADDED_SHARE, "FR", "C29", "2010")["status"], "cx")
        validate_sector_observations(frame)

    def test_a_silent_monthly_gap_blocks_the_build(self):
        document = self.documents["eurostat_car_production_index"]
        del document["value"][_cell_position(document, time="2020-05")]
        with self.assertRaisesRegex(ValueError, "missing without a flag in 2020-05"):
            _load(self.documents)

    def test_a_confidential_month_is_kept_without_a_number(self):
        document = self.documents["eurostat_car_production_index"]
        position = _cell_position(document, time="2020-05")
        del document["value"][position]
        document.setdefault("status", {})[position] = "c"
        row = _row(_load(self.documents), CAR_PRODUCTION_INDEX, "FR", "C29", "2020-05")
        self.assertTrue(math.isnan(row["value"]))
        self.assertEqual(row["status"], "confidentiel")

class GoldCheckTests(unittest.TestCase):
    """validate_sector_observations on rows altered after the build."""

    def setUp(self):
        self.documents = _documents()

    def test_a_total_of_another_year_is_refused(self):
        frame = _load(self.documents)
        frame.loc[frame.index[0], "denominator_year"] = "1990"
        with self.assertRaisesRegex(ValueError, "another year or source"):
            validate_sector_observations(frame)

    def test_mixed_count_units_are_refused(self):
        frame = _load(self.documents)
        frame.loc[frame.index[0], "count_unit"] = "milliards d’euros"
        with self.assertRaisesRegex(ValueError, "mixes count units"):
            validate_sector_observations(frame)

    def test_a_year_with_a_missing_sector_is_refused(self):
        frame = _load(self.documents)
        mask = ((frame["indicator_id"] == SECTOR_SHARE) & (frame["geography_id"] == "FR")
                & (frame["category"] == "F") & (frame["period"] == "2020"))
        with self.assertRaisesRegex(ValueError, "incomplete"):
            validate_sector_observations(frame[~mask])

    def test_an_unexpected_dimension_is_refused(self):
        document = self.documents["eurostat_car_employment"]
        document["dimension"]["geo"]["category"]["index"] = {"FR": 0, "DE": 1, "ES": 2, "PL": 3}
        with self.assertRaisesRegex(ValueError, "dimension geo"):
            _load(self.documents)

    def test_sectors_that_do_not_add_up_are_refused(self):
        frame = _load(self.documents)
        mask = ((frame["indicator_id"] == SECTOR_SHARE) & (frame["geography_id"] == "FR")
                & (frame["category"] == "F") & (frame["period"] == "2020"))
        frame.loc[mask, "count"] = frame.loc[mask, "count"] * 1.5
        frame.loc[mask, "value"] = frame.loc[mask, "count"] / frame.loc[mask, "denominator_value"] * 100
        with self.assertRaisesRegex(ValueError, "do not add up"):
            validate_sector_observations(frame)

    def test_a_share_that_does_not_match_its_inputs_is_refused(self):
        frame = _load(self.documents)
        frame.loc[frame.index[0], "value"] = frame.loc[frame.index[0], "value"] + 0.1
        with self.assertRaisesRegex(ValueError, "does not match"):
            validate_sector_observations(frame)

    def test_shares_of_one_year_must_share_their_total(self):
        frame = _load(self.documents)
        mask = ((frame["indicator_id"] == SECTOR_SHARE) & (frame["geography_id"] == "FR")
                & (frame["category"] == "F") & (frame["period"] == "2020"))
        frame.loc[mask, "denominator_value"] = frame.loc[mask, "denominator_value"] * 2
        frame.loc[mask, "value"] = frame.loc[mask, "count"] / frame.loc[mask, "denominator_value"] * 100
        with self.assertRaisesRegex(ValueError, "different totals"):
            validate_sector_observations(frame)

    def test_a_provisional_row_without_a_number_is_refused(self):
        frame = _load(self.documents)
        frame.loc[frame.index[0], ["value", "status"]] = [float("nan"), "provisoire"]
        with self.assertRaisesRegex(ValueError, "missing value without a flag"):
            validate_sector_observations(frame)

    def test_an_unflagged_missing_value_in_gold_is_refused(self):
        frame = _load(self.documents)
        frame.loc[frame.index[0], "value"] = float("nan")
        with self.assertRaisesRegex(ValueError, "missing value without a flag"):
            validate_sector_observations(frame)


class FetchQueryTests(unittest.TestCase):
    def test_each_series_is_fetched_from_its_own_start_period_with_repeated_codes(self):
        calls = []

        class Response:
            status_code = 200
            headers = {"content-type": "application/json"}
            url = "https://ec.europa.eu/eurostat/api/test"

            def __init__(self, document):
                self.document = document

            def raise_for_status(self):
                return None

            def json(self):
                return copy.deepcopy(self.document)

        documents = _documents()

        class Session:
            headers = {}

            def get(self, url, params=None, **_kwargs):
                calls.append((url, params))
                source_id = next(source for source, spec in SECTOR_EUROSTAT_SERIES.items()
                                 if url.endswith(spec["dataset"]))
                return Response(documents[source_id])

        with tempfile.TemporaryDirectory() as temporary, \
                patch("france_dashboard.fetch.requests.Session", return_value=Session()):
            fetched, failed = fetch_all(Path(temporary) / "bronze", source_ids=list(SECTOR_EUROSTAT_SERIES))
        self.assertEqual((fetched, failed), (4, 0))
        params = {url.rsplit("/", 1)[-1]: query for url, query in calls}
        self.assertEqual(params["nama_10_a64"]["sinceTimePeriod"], "1995")
        self.assertEqual(params["nama_10_a64"]["geo"], ["FR", "DE", "ES", "IT"])
        self.assertEqual(params["sts_inpr_m"]["sinceTimePeriod"], "2015-01")
        url = requests.Request("GET", "https://example.test/data", params=params["nama_10_a64"]).prepare().url
        self.assertIn("geo=FR&geo=DE&geo=ES&geo=IT", url)

    def test_a_bad_response_is_not_archived(self):
        documents = _documents()
        document = documents["eurostat_car_employment"]
        document["dimension"]["geo"]["category"]["index"] = {"FR": 0, "DE": 1, "ES": 2, "PL": 3}

        class Response:
            status_code = 200
            headers = {"content-type": "application/json"}
            url = "https://ec.europa.eu/eurostat/api/test"

            def raise_for_status(self):
                return None

            def json(self):
                return copy.deepcopy(document)

        class Session:
            headers = {}

            def get(self, *_args, **_kwargs):
                return Response()

        with tempfile.TemporaryDirectory() as temporary, \
                patch("france_dashboard.fetch.requests.Session", return_value=Session()):
            root = Path(temporary) / "bronze"
            self.assertEqual(fetch_all(root, source_ids=["eurostat_car_employment"]), (0, 1))
            manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8")) if (root / "manifest.json").exists() else {}
            self.assertNotIn("eurostat_car_employment", manifest.get("sources", {}))


if __name__ == "__main__":
    unittest.main()
