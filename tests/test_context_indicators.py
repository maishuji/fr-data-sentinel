"""Offline tests for the national context series."""
# pylint: disable=too-few-public-methods
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from france_dashboard.catalog import INDICATOR_ORDER_BY_AREA, INDICATORS
from france_dashboard.fetch import fetch_all
from france_dashboard.pipeline import load_eurostat_series, parse_jsonstat_series
from france_dashboard.quality import validate_context_observations
from france_dashboard.sources import EUROSTAT_CONTEXT_SERIES, EUROSTAT_SERIES

HOUSING = "eurostat_housing_cost_overburden"
EARLY_LEAVERS = "eurostat_early_leavers"
CONTEXT_INDICATORS = {spec["indicator_id"] for spec in EUROSTAT_CONTEXT_SERIES.values()}


def jsonstat(source_id, observations):
    """Build a filtered response from ``{year: (value, flag)}``."""
    filters = EUROSTAT_SERIES[source_id]["filters"]
    years = list(observations)
    return {
        "class": "dataset",
        "updated": "2026-12-10T23:00:00+0100",
        "id": [*filters, "time"],
        "size": [1] * len(filters) + [len(years)],
        "dimension": {
            **{name: {"category": {"index": {code: 0}}} for name, code in filters.items()},
            "time": {"category": {"index": {year: position for position, year in enumerate(years)}}},
        },
        "value": {
            str(position): value for position, (value, _) in enumerate(observations.values()) if value is not None
        },
        "status": {str(position): flag for position, (_, flag) in enumerate(observations.values()) if flag},
    }


def load_fixture(source_id, observations):
    """Run one fixture through the Bronze manifest and the Eurostat loader."""
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        (root / "series.json").write_text(json.dumps(jsonstat(source_id, observations)), encoding="utf-8")
        record = {"path": "series.json", "retrieved_at": "2026-12-15T00:00:00+00:00", "license": "Fixture licence"}
        (root / "manifest.json").write_text(json.dumps({"sources": {source_id: record}}), encoding="utf-8")
        return load_eurostat_series(root)[0]


class EurostatContextTests(unittest.TestCase):
    def test_missing_year_stays_missing_and_breaks_open_a_segment(self):
        frame = load_fixture(HOUSING, {
            "2019": (5.5, ""), "2020": (5.6, "b"), "2021": (None, ""), "2022": (6.5, "b"), "2023": (6.5, "p"),
        })
        self.assertEqual(frame["period"].tolist(), ["2019", "2020", "2022", "2023"])
        self.assertEqual(frame["break_id"].ne("").tolist(), [False, True, True, False])
        self.assertEqual(
            frame["status"].tolist(), ["published", "rupture de série", "rupture de série", "provisoire"]
        )
        validate_context_observations(frame)

    def test_break_on_a_missing_year_is_carried_to_the_next_value(self):
        frame = load_fixture(HOUSING, {"2020": (5.6, ""), "2021": (None, "b"), "2022": (6.5, "")})
        self.assertEqual(frame["period"].tolist(), ["2020", "2022"])
        self.assertEqual(frame["break_id"].ne("").tolist(), [False, True])

    def test_definition_changes_split_the_series_once(self):
        frame = load_fixture(EARLY_LEAVERS, {
            "2019": (8.2, ""), "2020": (8.0, "d"), "2021": (7.8, "bd"), "2022": (7.6, "d"), "2023": (7.6, ""),
        })
        self.assertEqual(frame["break_id"].tolist(), [
            "", f"{EARLY_LEAVERS}_2020_définition", f"{EARLY_LEAVERS}_2021_rupture", "",
            f"{EARLY_LEAVERS}_2023_définition",
        ])
        self.assertEqual(frame["status"].iloc[2], "rupture de série, définition différente")

    def test_estimated_and_unknown_flags_are_preserved(self):
        frame = load_fixture(HOUSING, {"2020": (5.6, "e"), "2021": (5.7, "bep"), "2022": (6.5, "x")})
        self.assertEqual(frame["status"].tolist(), ["estimé", "rupture de série, estimé, provisoire", "x"])

    def test_rows_keep_lineage_licence_and_denominator(self):
        frame = load_fixture(HOUSING, {"2024": (7.0, "")})
        row = frame.iloc[0]
        self.assertEqual(row["source_id"], HOUSING)
        self.assertEqual(row["source_series_id"], "ilc_lvho07a")
        self.assertEqual(row["source_release"], "2026-12-10T23:00:00+0100")
        self.assertEqual(row["retrieved_at"], "2026-12-15T00:00:00+00:00")
        self.assertEqual(row["license"], "Fixture licence")
        self.assertEqual(row["denominator"], INDICATORS["housing_cost_overburden_rate"]["denominator"])

    def test_headline_eurostat_rows_are_unchanged(self):
        frame = load_fixture("eurostat_unemployment", {"2020": (8.0, ""), "2021": (7.9, "bd")})
        self.assertEqual(frame["break_id"].tolist(), ["", ""])
        self.assertEqual(frame["status"].iloc[1], "rupture de série, définition différente")
        self.assertNotIn("license", frame)

    def test_unfiltered_dimension_is_rejected(self):
        document = jsonstat(HOUSING, {"2024": (7.0, "")})
        document["dimension"]["sex"]["category"]["index"] = {"T": 0, "F": 1}
        with self.assertRaisesRegex(ValueError, "must filter sex"):
            parse_jsonstat_series(document)


class FakeResponse:
    status_code = 200
    headers = {"content-type": "application/json"}
    url = "https://example.test/ilc_lvho07a"

    def raise_for_status(self):
        return None

    def json(self):
        return jsonstat(HOUSING, {"2024": (7.0, "")})


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs["params"]))
        return FakeResponse()


class ContextFetchTests(unittest.TestCase):
    def test_fetch_sends_registered_filters_and_records_attribution(self):
        session = FakeSession()
        with tempfile.TemporaryDirectory() as temporary, patch(
            "france_dashboard.fetch.requests.Session", return_value=session
        ):
            self.assertEqual(fetch_all(Path(temporary), source_ids=[HOUSING]), (1, 0))
            manifest = json.loads((Path(temporary) / "manifest.json").read_text(encoding="utf-8"))
        url, params = session.calls[0]
        self.assertTrue(url.endswith("/ilc_lvho07a"))
        self.assertLessEqual(EUROSTAT_SERIES[HOUSING]["filters"].items(), params.items())
        record = manifest["sources"][HOUSING]
        self.assertEqual(record["source_release"], "2026-12-10T23:00:00+0100")
        self.assertEqual(record["attribution"], "Source: Eurostat (ilc_lvho07a)")
        self.assertTrue(record["license_url"].startswith("https://ec.europa.eu/"))


class ContextContractTests(unittest.TestCase):
    def test_contract_rejects_incompatible_rows(self):
        valid = load_fixture(HOUSING, {"2019": (5.5, ""), "2020": (5.6, "b")})
        for column, value in (
            ("unit", "%"), ("value", 140.0), ("value", None), ("geography_id", "DE"),
            ("source_id", "other"), ("break_id", ""), ("period", "2020-01"),
        ):
            with self.subTest(column=column, value=value):
                frame = valid.copy()
                frame.loc[1, column] = value
                with self.assertRaisesRegex(ValueError, "incompatible semantics"):
                    validate_context_observations(frame)

    def test_only_inflation_may_be_negative(self):
        validate_context_observations(load_fixture("eurostat_hicp_inflation", {"2020": (-0.4, "")}))
        with self.assertRaises(ValueError):
            validate_context_observations(load_fixture(HOUSING, {"2020": (-0.4, "")}))

    def test_catalogue_matches_sources_and_order(self):
        ordered = {item: area for area, items in INDICATOR_ORDER_BY_AREA.items() for item in items}
        for source_id, spec in EUROSTAT_CONTEXT_SERIES.items():
            with self.subTest(source_id=source_id):
                indicator = INDICATORS[spec["indicator_id"]]
                self.assertEqual(indicator["source_id"], source_id)
                self.assertEqual(indicator["source_url"], spec["source_url"])
                self.assertIn(spec["dataset"], indicator["note"])
        for indicator_id in CONTEXT_INDICATORS:
            self.assertEqual(ordered[indicator_id], INDICATORS[indicator_id]["area"])

    def test_poverty_rates_warn_that_they_are_not_interchangeable(self):
        indicator = INDICATORS["at_risk_of_poverty_rate"]
        self.assertNotEqual(indicator["label"], INDICATORS["filosofi_poverty_rate"]["label"])
        self.assertIn("non interchangeable", indicator["note"])


if __name__ == "__main__":
    unittest.main()
