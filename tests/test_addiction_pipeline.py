"""Offline source fixtures for addiction contracts and gold publication."""
import json
import tempfile
import unittest
from io import BytesIO
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from openpyxl import Workbook

import pandas as pd

from france_dashboard.addiction_pipeline import (
    load_addiction_series, parse_eurostat_drug_mortality, parse_taiwan_hpa_smoking,
    parse_who_ghe_mortality, parse_who_gho,
)
from france_dashboard.international import ADDICTION_INDICATORS, INTERNATIONAL_INDICATORS, INTERNATIONAL_SOURCES
from france_dashboard.international_view import build_international_figure
from france_dashboard.pipeline import COMMON_COLUMNS, prepare_data
from france_dashboard.sources import ADDICTION_ISO3_COUNTRIES, INTERNATIONAL_DOWNLOADS, WHO_GHE_MORTALITY_COUNTRIES


SMOKING = "who_gho_smoking"
ALCOHOL = "who_gho_recorded_alcohol"
TAIWAN = "taiwan_hpa_smoking"
GHE = "who_ghe_cause_mortality"
GHE_YEARS = (2000, 2010, 2015, 2019, 2020, 2021, 2022, 2023)
HPA_CSV = (
    "年份別,有效樣本數,合計 (%),男性 (%),女性 (%)\n"
    "民國102年,25003,18.0,32.5,3.3\n"
    "民國103年,24610,16.4,29.2,3.5\n"
    "民國104年,25020,17.1,29.9,4.2\n"
    "民國105年,24968,15.3,28.6,3.8\n"
    "民國106年,24810,14.5,26.4,2.3\n"
    "民國107年,25514,13.0,23.4,2.4\n"
).encode("utf-8")


def gho_row(source=SMOKING, **changes):
    """Reproduce GHO JSON dimensions and native numeric precision."""
    alcohol = source == ALCOHOL
    row = {
        "Id": 4806, "IndicatorCode": "SA_0000001400" if alcohol else "M_Est_smk_curr_std",
        "SpatialDimType": "COUNTRY", "SpatialDim": "CHN" if alcohol else "FRA",
        "TimeDimType": "YEAR", "TimeDim": 2012,
        "Dim1Type": "ALCOHOLTYPE" if alcohol else "SEX",
        "Dim1": "ALCOHOLTYPE_SA_TOTAL" if alcohol else "SEX_BTSX",
        "Dim2Type": None, "Dim2": None, "Dim3Type": None, "Dim3": None,
        "DataSourceDimType": "DATASOURCE", "DataSourceDim": "DATASOURCE_GISAHCHN",
        "Value": "6" if alcohol else "23.8 [18.9-28.6]",
        "NumericValue": 6.01236373 if alcohol else 23.8,
        "Low": None if alcohol else 18.9, "High": None if alcohol else 28.6,
        "Comments": "Publisher qualifier", "Date": "2026-07-06T09:45:17.023+02:00",
    }
    return {**row, **changes}


def gho_document(*rows):
    return {"@odata.count": len(rows), "value": list(rows)}


def archive_fixture(root, documents):
    """Archive fixture bytes and source metadata in a temporary bronze root."""
    sources = {}
    for source_id, content in documents.items():
        spec = INTERNATIONAL_DOWNLOADS[source_id]
        path = root / spec["filename"]
        path.write_bytes(content)
        sources[source_id] = {
            "path": path.name, "sha256": "fixture-hash-" + source_id,
            "source_url": spec["url"], "dataset_url": spec["dataset_url"],
            "license": spec["license"], "source_release": "API snapshot; extraction 2026-10-08T10:11:12+00:00",
            "retrieved_at": "2026-10-08T10:11:12+00:00",
        }
    (root / "manifest.json").write_text(json.dumps({"sources": sources}), encoding="utf-8")


class AddictionContractTests(unittest.TestCase):
    def test_registry_contracts_and_full_country_mapping(self):
        self.assertEqual(len(ADDICTION_ISO3_COUNTRIES), 15)
        self.assertEqual(ADDICTION_ISO3_COUNTRIES["CHN"], "CN")
        self.assertEqual(ADDICTION_ISO3_COUNTRIES["TWN"], "TW")
        self.assertEqual(ADDICTION_ISO3_COUNTRIES["DNK"], "DK")
        self.assertEqual(len(ADDICTION_INDICATORS), 6)
        for indicator_id, contract in ADDICTION_INDICATORS.items():
            self.assertEqual(contract["area"], "Addictions")
            self.assertEqual(INTERNATIONAL_INDICATORS[indicator_id], contract)
            self.assertIn(contract["source_id"], INTERNATIONAL_SOURCES)
            for field in ("unit", "denominator", "population_group", "reference_type", "measure_type"):
                self.assertTrue(contract[field])
        smoking = ADDICTION_INDICATORS["addiction_current_smoking_share"]
        alcohol = ADDICTION_INDICATORS["addiction_recorded_alcohol_per_adult"]
        taiwan = ADDICTION_INDICATORS["addiction_taiwan_current_cigarette_smoking_share"]
        self.assertEqual((smoking["frequency"], smoking["reference_type"], smoking["measure_type"]),
                         ("irregular", "modelled estimate", "percentage"))
        self.assertEqual((alcohol["frequency"], alcohol["reference_type"], alcohol["measure_type"]),
                         ("annual", "recorded consumption", "consumption"))
        self.assertEqual((taiwan["comparability"], taiwan["reference_type"]),
                         ("not_comparable", "national survey"))
        mortality = ADDICTION_INDICATORS["addiction_drug_dependence_mortality_rate"]
        self.assertEqual((mortality["comparability"], mortality["measure_type"]), ("limited", "mortality"))
        self.assertIn("not a measure of all drug-induced deaths", mortality["coverage_note"])
        self.assertEqual(len(WHO_GHE_MORTALITY_COUNTRIES), 14)


def who_ghe_workbook():
    """Create an in-memory fixture matching the WHO GHE country workbook layout."""
    workbook = Workbook()
    workbook.active.title = "Notes"
    countries = tuple(WHO_GHE_MORTALITY_COUNTRIES)
    for year in GHE_YEARS:
        sheet = workbook.create_sheet(f"CDR {year}")
        for column, value in ((1, "Sex"), (2, "GHE code"), (4, "GHE cause"), (7, "Country or area")):
            sheet.cell(7, column, value)
        sheet.cell(8, 7, "ISO-3 Code")
        for offset, code in enumerate(countries, start=8):
            sheet.cell(8, offset, code)
            sheet.cell(9, offset, 2)
        sheet.cell(11, 1, "Persons")
        sheet.cell(11, 2, 860)
        sheet.cell(12, 1, "Persons")
        sheet.cell(12, 2, 870)
        for offset in range(8, 8 + len(countries)):
            sheet.cell(11, offset, 0.0 if offset == 8 else 0.5)
            sheet.cell(12, offset, 1.25 if offset == 8 else 0.75)
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def eurostat_drug_document(end_year=2023):
    """Build a complete Eurostat JSON-stat snapshot for the audited cohort."""
    geographies = INTERNATIONAL_DOWNLOADS["eurostat_addiction_drug_dependence_mortality"]["geographies"]
    years = [str(year) for year in range(2011, end_year + 1)]
    categories = {
        "freq": ("A",), "unit": ("RT",), "sex": ("T",), "age": ("TOTAL",),
        "icd10": ("TOXICO",), "geo": tuple(geographies), "time": tuple(years),
    }
    dimension = {
        key: {"category": {"index": {code: position for position, code in enumerate(values)}}}
        for key, values in categories.items()
    }
    values = {str(index): 0.0 if index == 0 else index / 100 for index in range(len(geographies) * len(years))}
    return {"class": "dataset", "updated": "2026-06-08T23:00:00+0200",
            "id": list(categories), "size": [len(items) for items in categories.values()],
            "dimension": dimension, "value": values, "status": {"0": "d"},
            "extension": {"status": {"label": {"d": "definition differs; see metadata"}}}}


class WhoGheMortalityParserTests(unittest.TestCase):
    def test_parses_distinct_disorder_mortality_causes_and_preserves_country_codes(self):
        parsed = parse_who_ghe_mortality(who_ghe_workbook())
        alcohol_id = "addiction_alcohol_use_disorder_crude_mortality_rate"
        drug_id = "addiction_drug_use_disorder_crude_mortality_rate"
        alcohol = parsed[alcohol_id]
        drugs = parsed[drug_id]
        self.assertEqual(len(alcohol), 14 * len(GHE_YEARS))
        self.assertEqual(len(drugs), 14 * len(GHE_YEARS))
        self.assertEqual(alcohol[0]["geography_id"], "FR")
        self.assertEqual(alcohol[0]["value"], 0.0)
        self.assertEqual(alcohol[0]["source_flag"], "country-code-2")
        self.assertEqual(alcohol[0]["period"], "2000")
        self.assertEqual(drugs[0]["value"], 1.25)
        self.assertNotIn("TW", {row["geography_id"] for row in alcohol})
        self.assertIn("not a disorder prevalence", alcohol[0]["notes"])

    def test_rejects_missing_release_sheets_and_country_codes(self):
        workbook = Workbook()
        workbook.active.title = "Notes"
        malformed = BytesIO()
        workbook.save(malformed)
        with self.assertRaises(ValueError):
            parse_who_ghe_mortality(malformed.getvalue())

        content = bytearray(who_ghe_workbook())
        with self.assertRaises(ValueError):
            parse_who_ghe_mortality(bytes(content[:-64]))


class EurostatDrugMortalityParserTests(unittest.TestCase):
    def test_parses_zero_and_preserves_definition_flags(self):
        records = parse_eurostat_drug_mortality(eurostat_drug_document())
        self.assertEqual(len(records), 11 * 13)
        self.assertEqual(records[0]["geography_id"], "BE")
        self.assertEqual(records[0]["value"], 0.0)
        self.assertEqual(records[0]["source_flag"], "d")
        self.assertEqual(records[0]["period"], "2011")
        self.assertEqual(records[0]["notes"], "Eurostat observation flag: d (definition differs; see metadata).")

    def test_accepts_new_annual_periods_without_changing_source_definitions(self):
        records = parse_eurostat_drug_mortality(eurostat_drug_document(end_year=2024))
        self.assertEqual(len(records), 11 * 14)
        self.assertEqual(records[-1]["period"], "2024")

    def test_rejects_wrong_dimensions_countries_or_malformed_indexes(self):
        for mutate in (
            lambda doc: doc["dimension"]["icd10"]["category"]["index"].update({"SUICIDE": 0}),
            lambda doc: doc["dimension"]["geo"]["category"]["index"].update({"JP": 0}),
            lambda doc: doc["value"].update({"99999": 1}),
        ):
            document = eurostat_drug_document()
            mutate(document)
            with self.subTest(document=document), self.assertRaises(ValueError):
                parse_eurostat_drug_mortality(document)


class WhoParserTests(unittest.TestCase):
    def test_numeric_precision_uncertainty_and_source_notes(self):
        row = parse_who_gho(gho_document(gho_row()), SMOKING)[0]
        self.assertEqual((row["value"], row["value_lower"], row["value_upper"]), (23.8, 18.9, 28.6))
        self.assertEqual(row["status"], "modelled estimate")
        notes = json.loads(row["notes"])
        for field in ("NumericValue", "Low", "High", "Comments", "Date", "DataSourceDim"):
            self.assertEqual(notes[field], gho_row()[field])
        alcohol = parse_who_gho(gho_document(gho_row(ALCOHOL)), ALCOHOL)[0]
        self.assertEqual(alcohol["value"], 6.01236373)
        self.assertEqual(alcohol["geography_id"], "CN")
        self.assertEqual(alcohol["status"], "recorded consumption; may include imputation")

    def test_zero_and_null_are_distinct(self):
        rows = parse_who_gho(gho_document(
            gho_row(NumericValue=0, Low=0, High=0),
            gho_row(TimeDim=2013, NumericValue=None, Low=None, High=None, Value="No data")), SMOKING)
        self.assertEqual(rows[0]["value"], 0)
        self.assertIsNone(rows[1]["value"])
        self.assertIsNone(rows[1]["value_lower"])

    def test_country_identity_and_projection_exclusion(self):
        documents = [gho_row(SpatialDim=iso) for iso in ADDICTION_ISO3_COUNTRIES]
        documents.append(gho_row(TimeDim=2030, Comments="This is a PrOjEcTiOn."))
        rows = parse_who_gho(gho_document(*documents), SMOKING)
        self.assertEqual({row["geography_id"] for row in rows}, set(ADDICTION_ISO3_COUNTRIES.values()))
        self.assertEqual(len(rows), 15)
        self.assertNotIn("2030", {row["period"] for row in rows})

    def test_reject_malformed_dimensions_and_units(self):
        mutations = [
            {"SpatialDimType": "REGION"}, {"SpatialDim": "USA"}, {"SpatialDim": []},
            {"SpatialDim": {}}, {"TimeDimType": "MONTH"},
            {"TimeDim": "2012-01"}, {"TimeDim": True}, {"TimeDim": 1999},
            {"Dim1": "SEX_MLE"}, {"Dim1Type": "AGEGROUP"}, {"Dim2": "AGE_15"},
            {"Dim2Type": "AGEGROUP"}, {"Dim3": "extra"}, {"Dim4": "extra"},
            {"IndicatorCode": "M_Est_tob_curr_std"}, {"Unit": "persons"},
            {"NumericValue": "not a number"}, {"NumericValue": True},
            {"NumericValue": float("nan")}, {"NumericValue": float("inf")},
            {"NumericValue": -1}, {"NumericValue": 101}, {"Low": float("inf")},
            {"Low": 25}, {"High": 20}, {"Date": "not a timestamp"}, {"Comments": {}},
            {"Date": "2026-07-06"}, {"DataSourceDim": []}, {"NumericValue": 10 ** 1000},
        ]
        for changes in mutations:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                parse_who_gho(gho_document(gho_row(**changes)), SMOKING)
        for changes in ({"Dim1": "ALCOHOLTYPE_SA_BEER"}, {"Dim1Type": "SEX"},
                        {"IndicatorCode": "SA_0000001403"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                parse_who_gho(gho_document(gho_row(ALCOHOL, **changes)), ALCOHOL)
        malformed = gho_row()
        del malformed["NumericValue"]
        with self.assertRaises(ValueError):
            parse_who_gho(gho_document(malformed), SMOKING)

    def test_null_update_timestamp_and_unknown_source(self):
        row = parse_who_gho(gho_document(gho_row(Date=None, Comments=None, DataSourceDim=None)), SMOKING)[0]
        self.assertIsNone(json.loads(row["notes"])["Date"])
        with self.assertRaises(ValueError):
            parse_who_gho(gho_document(gho_row()), TAIWAN)

    def test_only_projection_rows_produce_no_observations(self):
        self.assertEqual(parse_who_gho(gho_document(gho_row(Comments="PROJECTION")), SMOKING), [])
        with self.assertRaises(ValueError):
            parse_who_gho(gho_document(gho_row(Comments="projection", Dim2="unexpected")), SMOKING)

    def test_reject_duplicates_including_projection_rows(self):
        for duplicate in (gho_row(), gho_row(Comments="projection")):
            with self.subTest(duplicate=duplicate), self.assertRaises(ValueError):
                parse_who_gho(gho_document(gho_row(), duplicate), SMOKING)

    def test_reject_error_truncated_count_and_nextlink(self):
        valid = gho_document(gho_row())
        malformed_documents = [
            {}, {"error": {"message": "service error"}}, [],
            {**valid, "@odata.count": 2}, {**valid, "@odata.count": "1"},
            {**valid, "@odata.count": True}, {**valid, "@odata.nextLink": "https://example.test/page2"},
            {"value": valid["value"]}, {"@odata.count": 1, "value": None},
            {"@odata.count": 0, "value": []}, {"@odata.count": 1, "value": [None]},
        ]
        for document in malformed_documents:
            with self.subTest(document=document), self.assertRaises(ValueError):
                parse_who_gho(document, SMOKING)


class TaiwanHpaParserTests(unittest.TestCase):
    def test_secure_proxy_fixture_roc_years_population_adjusted_national_total(self):
        rows = parse_taiwan_hpa_smoking(HPA_CSV)
        self.assertEqual([row["period"] for row in rows], [str(year) for year in range(2013, 2019)])
        self.assertEqual(rows[0]["value"], 18.0)
        self.assertEqual(rows[-1]["value"], 13.0)
        self.assertTrue(all(row["geography_id"] == "TW" for row in rows))
        self.assertIn("25003", rows[0]["notes"])
        self.assertIn("survey sample", rows[0]["notes"])
        self.assertNotIn("count", rows[0])
        self.assertNotIn("denominator_value", rows[0])
        self.assertEqual(parse_taiwan_hpa_smoking(b"\xef\xbb\xbf" + HPA_CSV), rows)

    def test_zero_and_missing_total_remain_distinct(self):
        content = HPA_CSV.replace(b"18.0", b"0.0").replace(b"16.4", b"")
        rows = parse_taiwan_hpa_smoking(content)
        self.assertEqual(rows[0]["value"], 0)
        self.assertIsNone(rows[1]["value"])

    def test_pinned_dataset_requires_exactly_six_national_years(self):
        lines = HPA_CSV.splitlines(keepends=True)
        malformed = [
            b"".join(lines[:2]), b"".join(lines[:-1]),
            b"".join(lines[:3] + lines[4:]),
            HPA_CSV + "民國108年,25000,12.0,22.0,2.0\n".encode(),
            HPA_CSV.replace("民國104年".encode(), "民國101年".encode()),
        ]
        for content in malformed:
            with self.subTest(content=content), self.assertRaises(ValueError):
                parse_taiwan_hpa_smoking(content)
        rows = parse_taiwan_hpa_smoking(HPA_CSV.replace(b"17.1,29.9,4.2", b",,"))
        self.assertEqual(len(rows), 6)
        self.assertIsNone(rows[2]["value"])

    def test_encoding_headers_nonnational_rows_invalid_years_and_numbers(self):
        mutations = [
            HPA_CSV.decode("utf-8").encode("big5"),
            HPA_CSV.replace("合計 (%)".encode(), "合計人數".encode()),
            HPA_CSV.replace("民國102年".encode(), "臺北市".encode()),
            HPA_CSV.replace("民國102年".encode(), "民國102年1月".encode()),
            HPA_CSV.replace("民國102年".encode(), "民國999年".encode()),
            HPA_CSV.replace("民國102年".encode(), "民國001年".encode()),
            HPA_CSV.replace("民國103年".encode(), "民國102年".encode()),
            HPA_CSV.replace(b"18.0", b"nan"), HPA_CSV.replace(b"18.0", b"inf"),
            HPA_CSV.replace(b"18.0", b"101"), HPA_CSV.replace(b"18.0", b"-1"),
            HPA_CSV.replace(b"25003", b"25.3"), HPA_CSV.replace(b"32.5", b"bad"),
            HPA_CSV.replace(b",3.3\n", b",3.3,extra\n"), b"<html>error</html>", b"",
        ]
        for content in mutations:
            with self.subTest(content=content[:80]), self.assertRaises(ValueError):
                parse_taiwan_hpa_smoking(content)


class AddictionPipelineTests(unittest.TestCase):
    def test_absent_sources_are_skipped_without_network(self):
        with tempfile.TemporaryDirectory() as directory, patch("requests.Session.get") as get:
            self.assertEqual(load_addiction_series(Path(directory)), [])
            get.assert_not_called()

    def test_fixture_end_to_end_metadata_contracts_and_schema_v2(self):
        smoking = gho_document(gho_row(), gho_row(TimeDim=2013, NumericValue=None, Low=None, High=None),
                               gho_row(TimeDim=2030, Comments="Projection"))
        mortality = "eurostat_addiction_drug_dependence_mortality"
        documents = {SMOKING: json.dumps(smoking).encode(),
                     ALCOHOL: json.dumps(gho_document(gho_row(ALCOHOL))).encode(), TAIWAN: HPA_CSV,
                     mortality: json.dumps(eurostat_drug_document()).encode(), GHE: who_ghe_workbook()}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive_fixture(root, documents)
            with patch("requests.Session.get") as get:
                frame = pd.concat(load_addiction_series(root), ignore_index=True)
                with (patch("france_dashboard.pipeline.load_residence_title_series", return_value=[]),
                      patch("france_dashboard.pipeline.load_insee_population_series", return_value=[]),
                      patch("france_dashboard.pipeline.load_recorded_safety", return_value=None),
                      patch("france_dashboard.pipeline.load_safety_nationality_series", return_value=[])):
                    gold = prepare_data(root, root, root / "gold", root / "silver", root / "legacy")
                get.assert_not_called()
            self.assertEqual(len(frame), 376)
            self.assertEqual(len(gold), 376)
            self.assertTrue({"value_lower", "value_upper", "measure_type"} <= set(COMMON_COLUMNS))
            for _, row in frame.iterrows():
                self.assertEqual(row["measure_type"], ADDICTION_INDICATORS[row["indicator_id"]]["measure_type"])
            for _, row in gold.iterrows():
                contract = ADDICTION_INDICATORS[row["indicator_id"]]
                for field in ("unit", "denominator", "population_group", "reference_type", "comparability", "measure_type"):
                    self.assertEqual(row[field], contract[field])
                self.assertEqual(row["retrieved_at"], "2026-10-08T10:11:12+00:00")
                self.assertIn("fixture-hash-", row["notes"])
                self.assertIn("source_url", row["notes"])
            self.assertNotIn("2030", gold["period"].tolist())
            who = gold[gold["source_id"].eq(SMOKING)].iloc[0]
            self.assertIn("API update", who["source_release"])
            self.assertIn("extraction", who["source_release"])
            self.assertNotEqual(who["source_release"], gho_row()["Date"])
            self.assertEqual(who["value_lower"], 18.9)
            self.assertTrue(pd.isna(gold.loc[(gold["source_id"] == SMOKING) & (gold["period"] == "2013"), "value"].iloc[0]))
            taiwan = gold[gold["source_id"].eq(TAIWAN)]
            self.assertTrue(taiwan["count"].isna().all())
            self.assertTrue(taiwan["denominator_value"].isna().all())
            for layer in ("gold", "silver"):
                manifest = json.loads((root / layer / "manifest.json").read_text())
                self.assertEqual(manifest["schema"], "common-observation-v5")
                self.assertEqual(manifest["compatible_schemas"], [
                    "common-observation-v4", "common-observation-v3",
                    "common-observation-v2", "common-observation-v1"
                ])
                self.assertEqual(manifest["added_columns"], [
                    "denominator_source_id", "denominator_source_release",
                    "denominator_retrieved_at", "denominator_reference_date",
                    "denominator_status",
                ])
            exported = pd.read_csv(root / "gold" / "indicators.csv")
            self.assertEqual(exported["measure_type"].tolist(), gold["measure_type"].tolist())
            self.assertEqual((root / INTERNATIONAL_DOWNLOADS[SMOKING]["filename"]).read_bytes(), documents[SMOKING])
            mortality_rows = gold[gold["source_id"].eq(mortality)]
            self.assertEqual(len(mortality_rows), 143)
            self.assertTrue(mortality_rows["source_release"].str.contains("2026-06-08").all())
            self.assertIn("definition differs", mortality_rows.iloc[0]["notes"])
            self.assertEqual(mortality_rows.iloc[0]["geography_id"], "BE")
            ghe_rows = gold[gold["source_id"].eq(GHE)]
            self.assertEqual(len(ghe_rows), 224)
            self.assertEqual(ghe_rows.groupby("indicator_id").size().to_dict(), {
                "addiction_alcohol_use_disorder_crude_mortality_rate": 112,
                "addiction_drug_use_disorder_crude_mortality_rate": 112,
            })
            self.assertTrue(ghe_rows["source_release"].str.contains("September 2026").all())

    def test_alcohol_source_change_breaks_chart_but_timestamp_does_not(self):
        observations = [
            gho_row(ALCOHOL, SpatialDim="FRA", TimeDim=2011, DataSourceDim="A"),
            gho_row(ALCOHOL, SpatialDim="FRA", TimeDim=2012, DataSourceDim="A",
                    Date="2025-06-27T08:55:48.21+02:00"),
            gho_row(ALCOHOL, SpatialDim="FRA", TimeDim=2013, DataSourceDim="B"),
            gho_row(ALCOHOL, SpatialDim="FRA", TimeDim=2014, DataSourceDim="B",
                    Date="2025-06-27T08:55:48.21+02:00"),
            gho_row(ALCOHOL, SpatialDim="DEU", TimeDim=2011, DataSourceDim="B"),
            gho_row(ALCOHOL, SpatialDim="DEU", TimeDim=2012, DataSourceDim="B"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive_fixture(root, {ALCOHOL: json.dumps(gho_document(*reversed(observations))).encode()})
            frame = load_addiction_series(root)[0]
            france = frame[frame["geography_id"].eq("FR")].sort_values("period")
            self.assertEqual(france["break_id"].ne("").tolist(), [False, False, True, False])
            self.assertTrue(frame.loc[frame["geography_id"].eq("DE"), "break_id"].eq("").all())
            figure = build_international_figure(frame, "addiction_recorded_alcohol_per_adult", ["FR"])
            self.assertEqual([list(trace.x) for trace in figure.data], [[2011, 2012], [2013, 2014]])
            self.assertTrue(all(trace.connectgaps is False for trace in figure.data))
            changed_dates = [{**row, "Date": "2026-10-08T10:11:12+00:00"} for row in observations]
            archive_fixture(root, {ALCOHOL: json.dumps(gho_document(*changed_dates)).encode()})
            second = load_addiction_series(root)[0].sort_values(["geography_id", "period"])
            first = frame.sort_values(["geography_id", "period"])
            self.assertEqual(second["break_id"].tolist(), first["break_id"].tolist())

    def test_unknown_and_dimension_type_source_transitions_are_conservative(self):
        identities = [(None, None), ("", " "), ("DATASOURCE", "A"),
                      ("DATASOURCE", " A "), ("OTHER", "A"), (None, None), (None, None)]
        observations = [gho_row(ALCOHOL, TimeDim=2011 + index, DataSourceDimType=kind, DataSourceDim=code)
                        for index, (kind, code) in enumerate(identities)]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive_fixture(root, {ALCOHOL: json.dumps(gho_document(*observations)).encode()})
            frame = load_addiction_series(root)[0].sort_values("period")
            self.assertEqual(frame["break_id"].ne("").tolist(), [False, False, True, False, True, True, False])

    def test_source_break_on_null_row_survives_to_next_chart_value(self):
        observations = [gho_row(ALCOHOL, TimeDim=2011, DataSourceDim="A"),
                        gho_row(ALCOHOL, TimeDim=2012, DataSourceDim="B", NumericValue=None),
                        gho_row(ALCOHOL, TimeDim=2013, DataSourceDim="B")]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive_fixture(root, {ALCOHOL: json.dumps(gho_document(*observations)).encode()})
            frame = load_addiction_series(root)[0].sort_values("period")
            self.assertEqual(frame["break_id"].ne("").tolist(), [False, True, True])
            self.assertTrue(pd.isna(frame.iloc[1]["value"]))

    def test_malformed_archive_fails_instead_of_publishing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document = deepcopy(gho_document(gho_row()))
            document["@odata.count"] = 2
            archive_fixture(root, {SMOKING: json.dumps(document).encode()})
            with self.assertRaises(ValueError):
                load_addiction_series(root)
