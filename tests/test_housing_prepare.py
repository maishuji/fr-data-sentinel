"""Housing Silver and Gold (PRD housing M3): sale scope, aggregates, tax index, checks D9."""
# pylint: disable=too-many-arguments,too-many-positional-arguments

import hashlib
import os
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import pandas as pd
from openpyxl import Workbook

from france_dashboard.housing_pipeline import DEPARTMENTS, DVF_COLUMNS
from france_dashboard.housing_prepare import (
    FRANCE_DVF_ID, PUBLISHED_COEFFICIENTS, _price_row, _xlsx_rows, build_housing_silver, commune_tax,
    continuity_2021, department_geography, housing_gold_rows, input_fingerprint, load_housing_series, price_aggregates, retained_sales, revaluation_coefficients,
    tax_aggregates, validate_housing_observations,
)

# November HICP for France, index 2015 = 100 (source audit, section 3).
NOVEMBER_HICP = {2016: 100.55, 2017: 101.80, 2018: 104.00, 2019: 105.27, 2020: 105.50,
                 2021: 109.09, 2022: 116.81, 2023: 121.32, 2024: 123.36, 2025: 124.33}
REAL_SILVER = Path(os.environ.get("HOUSING_SILVER_DIR", "data/silver/housing")) / "prices.csv"


def _workbook_bytes(rows):
    book = Workbook()
    for row in rows:
        book.active.append(list(row))
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


def line(sale=1, date="15/03/2024", nature="Vente", value="200000,00", department="01", commune="53",
         kind="Maison", surface="100", rooms="4", lot="", disposition="000001"):
    fields = dict.fromkeys(DVF_COLUMNS, "")
    fields.update({"No disposition": disposition, "Date mutation": date, "Nature mutation": nature,
                   "Valeur fonciere": value, "Code departement": department,
                   "Code commune": str(int(commune) + sale), "Type local": kind,
                   "Surface reelle bati": surface, "Nombre pieces principales": rooms, "1er lot": lot})
    return fields


def frame(*lines):
    return pd.DataFrame(list(lines), columns=list(DVF_COLUMNS)).astype(str)


def dvf_zip(lines, year):
    text = "\n".join(["|".join(DVF_COLUMNS), *("|".join(row[column] for column in DVF_COLUMNS) for row in lines)])
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr(f"ValeursFoncieres-{year}.txt", (text + "\n").encode("utf-8"))
    return output.getvalue()


def geography():
    regions = {"57": "44", "67": "44", "68": "44", "976": "06", "971": "01", "02": "32"}
    return {code: {"name": f"Département {code}", "region": regions.get(code, "84")} for code in DEPARTMENTS}


def boundaries_bytes():
    features = [{"type": "Feature", "properties": {"code": code, "nom": entry["name"], "region": entry["region"]},
                 "geometry": None} for code, entry in geography().items()]
    return json.dumps({"type": "FeatureCollection", "features": features}).encode()


def hicp_bytes(novembers=None):
    novembers = NOVEMBER_HICP if novembers is None else novembers
    periods = [f"{year}-11" for year in sorted(novembers)]
    dimension = {name: {"category": {"index": {code: 0}}}
                 for name, code in {"freq": "M", "unit": "I15", "coicop18": "TOTAL", "geo": "FR"}.items()}
    dimension["time"] = {"category": {"index": {period: position for position, period in enumerate(periods)}}}
    values = {str(position): novembers[int(period[:4])] for position, period in enumerate(periods)}
    return json.dumps({"class": "dataset", "dimension": dimension, "value": values}).encode()


REI_CODES = ("DEP", "COM", "E11", "E12", "E13", "E22", "E23", "E32", "E33", "E52", "E53", "E52A", "E53A",
             "E52gGEMAPI", "E53gGEMAPI")


def rei_zip(year, communes):
    """communes: (department, commune, base, commune rate, extra codes)."""
    codes = list(REI_CODES) + (["E42"] if year == 2020 else []) + (["E12VOTE_2020"] if year == 2021 else [])
    rows = [";".join(codes)]
    for department, commune, base, rate, extra in communes:
        values = dict.fromkeys(codes, "0")
        values.update({"DEP": department, "COM": commune, "E11": str(base), "E12": str(rate),
                       "E13": str(round(base * rate / 100))})
        values.update({key: str(value) for key, value in extra.items()})
        rows.append(";".join(values[code] for code in codes))
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr(f"REI_{year}.csv", ("\r\n".join(rows) + "\r\n").encode("latin-1"))
    columns = {code: index for index, code in enumerate(codes)}
    return output.getvalue(), {"member": f"REI_{year}.csv", "format": "csv", "columns": columns}


class SaleScopeTests(unittest.TestCase):
    def test_a_property_repeated_on_several_lines_is_one_sale(self):
        # One line per parcel culture: same surface, rooms and lot.
        sales = retained_sales(frame(line(), line(), line(kind="Dépendance", surface="", rooms="")))
        self.assertEqual(len(sales), 1)
        self.assertEqual(sales.loc[0, "value"], 200000.0)

    def test_scope_rules_of_adr_0003(self):
        sales = retained_sales(frame(
            line(sale=1),                                   # kept
            line(sale=2), line(sale=2, surface="80"),       # two houses: excluded
            line(sale=3), line(sale=3, kind="Local industriel. commercial ou assimilé"),  # excluded
            line(sale=4, nature="Vente en l'état futur d'achèvement"),  # VEFA: excluded
            line(sale=5, value="1000,00"),                  # not above 1,000 €: excluded
            line(sale=6, kind="Appartement", surface="40"),  # kept
            line(sale=7), line(sale=7, kind="Appartement"),  # house and apartment: excluded
        ))
        self.assertEqual(sorted(sales["kind"]), ["apartment", "house"])

    def test_geo_dvf_disagreements_follow_the_documented_key(self):
        # One deed with two dispositions: two sales under our key (geo-DVF merges them).
        two_dispositions = retained_sales(frame(line(), line(disposition="000002", kind="Appartement")))
        self.assertEqual(len(two_dispositions), 2)
        # Two sales with the same price, day and commune: one key with two houses, so excluded.
        same_key = retained_sales(frame(line(), line(surface="90", lot="12")))
        self.assertEqual(len(same_key), 0)


class PriceAggregateTests(unittest.TestCase):
    def sales(self, department, kind, values):
        return pd.DataFrame({"department": department, "kind": kind, "value": values,
                             "surface": [100.0] * len(values)})

    def test_levels_thresholds_and_pooled_medians(self):
        sales = pd.concat([self.sales("01", "house", [100_000.0] * 40),
                           self.sales("03", "house", [300_000.0] * 60),
                           self.sales("02", "house", [50_000.0] * 10)], ignore_index=True)
        rows = {row["geography_id"]: row for row in price_aggregates(sales, 2024, geography())
                if row["kind"] == "house"}
        self.assertEqual(rows[FRANCE_DVF_ID]["n"], 110)
        # Pooled median (300,000 €), not the average of department medians.
        self.assertEqual(rows[FRANCE_DVF_ID]["median"], 300_000.0)
        self.assertEqual(rows["REG-84"]["n"], 100)
        self.assertEqual(rows["DEP-02"]["n"], 10)
        self.assertNotIn("REG-44", rows)  # Grand Est has no regional price (PRD D5)

    def test_sales_in_uncovered_departments_fail(self):
        with self.assertRaisesRegex(ValueError, "uncovered"):
            price_aggregates(self.sales("57", "house", [1.0]), 2024, geography())


class TaxTests(unittest.TestCase):
    def test_coefficients_reproduce_the_published_values(self):
        self.assertEqual(revaluation_coefficients(hicp_bytes()), PUBLISHED_COEFFICIENTS)

    def test_a_coefficient_that_differs_from_the_published_value_fails(self):
        novembers = {**NOVEMBER_HICP, 2022: 117.5}
        with self.assertRaisesRegex(ValueError, "published"):
            revaluation_coefficients(hicp_bytes(novembers))

    def test_continuity_2021(self):
        tax_2020 = pd.DataFrame({"commune_rate": [10.0, 12.0], "department_rate": [15.0, 15.0]},
                                index=["01001", "01002"])
        good = pd.DataFrame({"rate_2020_rebuilt": [25.0, 27.01]}, index=["01001", "01002"])
        self.assertEqual(continuity_2021(tax_2020, good)["share_within_tolerance"], 1.0)
        bad = pd.DataFrame({"rate_2020_rebuilt": [25.0, 30.0]}, index=["01001", "01002"])
        with self.assertRaisesRegex(ValueError, "continuity"):
            continuity_2021(tax_2020, bad)

    def test_owner_index_combines_revaluation_and_voted_rates(self):
        def year(rate_a, rate_b):
            return pd.DataFrame({"department": ["01", "01"], "base": [300.0, 100.0], "rate": [rate_a, rate_b],
                                 "amount": [3.0 * rate_a, 1.0 * rate_b]}, index=["01001", "01002"])
        tax = {2022: year(20.0, 40.0), 2023: year(20.0, 50.0), 2024: year(20.0, 50.0), 2025: year(20.0, 50.0)}
        coefficients = {2023: 1.071, 2024: 1.039, 2025: 1.017}
        rows, coverage = tax_aggregates(tax, coefficients, geography())
        department = {row["year"]: row for row in rows if row["geography_id"] == "DEP-01"}
        # Rates weighted by the 2022 base: 25 % in 2022, 27.5 % in 2023.
        self.assertAlmostEqual(department[2023]["rate_index"], 110.0)
        self.assertAlmostEqual(department[2023]["owner_index"], 100 * 1.071 * 1.1)
        self.assertAlmostEqual(department[2025]["owner_index"], 100 * 1.071 * 1.039 * 1.017 * 1.1)
        self.assertEqual(coverage["base_coverage_2022"], 1.0)

    def test_workbook_rows_are_streamed_and_unescaped(self):
        book_bytes = _workbook_bytes([["DEP", "X", "COM", "E11"], ["_x0030_1", "skip", "_x0030_01", 500]])
        with zipfile.ZipFile(io.BytesIO(book_bytes)) as book:
            rows = list(_xlsx_rows(book, {"DEP": 0, "COM": 2, "E11": 3}))
        self.assertEqual(rows, [{"DEP": "01", "COM": "001", "E11": "500"}])

    def test_communes_outside_departments_are_dropped(self):
        rows = [{"DEP": "978", "COM": "8", **dict.fromkeys(REI_CODES[2:], "1")},
                {"DEP": "01", "COM": "1", **dict.fromkeys(REI_CODES[2:], "1")}]
        self.assertEqual(list(commune_tax(rows, 2024).index), ["01001"])


def price_row(**overrides):
    row = {"indicator_id": "housing_house_median_price", "period": "2024", "geography_id": "DEP-01",
           "status": "published", "value": 1.0, "count": 30}
    row.update(overrides)
    return row


class PriceRowTests(unittest.TestCase):
    def test_price_per_m2_is_suppressed_on_its_own_count(self):
        record = {"kind": "house", "year": 2024, "geography_id": "DEP-01", "geography_name": "Ain",
                  "n": 40, "median": 1.0, "q1": 1.0, "q3": 1.0, "mean": 1.0,
                  "n_m2": 20, "median_m2": float("nan"), "q1_m2": float("nan"), "q3_m2": float("nan")}
        self.assertEqual(_price_row(record, "median", {})["status"], "published")
        per_m2 = _price_row(record, "median_m2", {})
        self.assertEqual((per_m2["status"], per_m2["value"], per_m2["value_lower"]), ("suppressed", "", ""))


class QualityCheckTests(unittest.TestCase):
    def check(self, *rows):
        validate_housing_observations(pd.DataFrame(list(rows)))

    def test_valid_rows_pass(self):
        self.check(price_row(), price_row(geography_id="DEP-02", status="suppressed", value=None, count=12))

    def test_bad_rows_fail(self):
        cases = {
            "uncovered": price_row(geography_id="DEP-57"),
            "Grand Est": price_row(geography_id="REG-44"),
            "fewer than 30": price_row(count=29),
            "missing values": price_row(value=None),
            "suppressed with a value": price_row(status="suppressed", count=10),
            "partial semester": price_row(period="2026-S1"),
            "France scope": price_row(geography_id="FR"),
        }
        for label, row in cases.items():
            with self.subTest(label), self.assertRaises(ValueError):
                self.check(row)


class SilverBuildTests(unittest.TestCase):
    def write_bronze(self, root: Path) -> None:
        def store(relative, content, entry):
            (root / relative).parent.mkdir(parents=True, exist_ok=True)
            (root / relative).write_bytes(content)
            entry.update({"path": relative, "sha256": hashlib.sha256(content).hexdigest(),
                          "retrieved_at": "2026-12-21T00:00:00+00:00", "source_release": "fixture"})
            return entry

        dvf = {}
        for year in range(2022, 2026):
            lines = [line(sale=index, date=f"15/03/{year}", value=f"{100000 + index * 1000},00")
                     for index in range(40)]
            lines += [line(sale=100 + index, date=f"15/03/{year}", department="02") for index in range(12)]
            dvf[str(year)] = store(f"dgfip_dvf/{year}.zip", dvf_zip(lines, year), {"period": str(year)})
        rei = {}
        for year in range(2020, 2026):
            communes = [("01", "001", 1000, 20.0 + (year - 2022), {}), ("01", "002", 3000, 30.0, {})]
            if year == 2020:
                communes = [(d, c, b, r - 10, {"E42": 10.0}) for d, c, b, r, _ in communes]
            if year == 2021:
                communes = [(d, c, b, r, {"E12VOTE_2020": r - 1 if c == "001" else r}) for d, c, b, r, _ in communes]
            content, validation = rei_zip(year, communes)
            rei[str(year)] = store(f"dgfip_rei/{year}.zip", content, {"period": str(year), "validation": validation})
        sources = {
            "dgfip_dvf": {"license": "Licence Ouverte", "files": dvf},
            "dgfip_rei": {"license": "Licence Ouverte", "files": rei},
            "contours_departements": store("contours/d.geojson", boundaries_bytes(), {"license": "ODbL"}),
            "eurostat_hicp_monthly_fr": store("hicp/h.json", hicp_bytes(), {"license": "Eurostat"}),
        }
        (root / "manifest.json").write_text(json.dumps({"sources": sources}), encoding="utf-8")

    def test_build_writes_aggregates_only_and_is_cached(self):
        with tempfile.TemporaryDirectory() as directory:
            bronze, silver = Path(directory, "bronze"), Path(directory, "silver")
            self.write_bronze(bronze)
            manifest = build_housing_silver(bronze, silver)
            self.assertEqual(manifest["checks"]["continuity_2021"]["share_within_tolerance"], 1.0)
            prices = pd.read_csv(silver / "housing" / "prices.csv")
            self.assertNotIn("value", prices.columns)  # no sale-level column
            self.assertEqual(set(prices["n"]), {40, 52, 12})
            # Under 30 sales, Silver keeps the count only.
            self.assertTrue(prices.loc[prices["n"].eq(12), ["median", "mean", "q1", "q3"]].isna().all().all())
            stamp = (silver / "housing" / "prices.csv").stat().st_mtime_ns
            build_housing_silver(bronze, silver)
            self.assertEqual((silver / "housing" / "prices.csv").stat().st_mtime_ns, stamp)

            rows = pd.DataFrame(load_housing_series(silver))
            validate_housing_observations(rows)
            dep02 = rows[(rows["indicator_id"] == "housing_house_median_price") & rows["geography_id"].eq("DEP-02")]
            self.assertEqual(set(dep02["status"]), {"suppressed"})
            owner = rows[rows["indicator_id"].eq("housing_tfpb_owner_index") & rows["geography_id"].eq("DEP-01")]
            self.assertEqual(owner.set_index("period").loc["2022", "value"], 100.0)

    def test_leftover_silver_is_not_used_without_its_bronze(self):
        with tempfile.TemporaryDirectory() as directory:
            bronze, silver = Path(directory, "bronze"), Path(directory, "silver")
            self.write_bronze(bronze)
            self.assertTrue(housing_gold_rows(bronze, silver))
            self.assertEqual(housing_gold_rows(Path(directory, "other-bronze"), silver), [])

    def test_incomplete_housing_bronze_is_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            bronze = Path(directory, "bronze")
            self.write_bronze(bronze)
            manifest = json.loads((bronze / "manifest.json").read_text(encoding="utf-8"))
            del manifest["sources"]["dgfip_dvf"]["files"]["2022"]
            (bronze / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            self.assertIsNone(build_housing_silver(bronze, Path(directory, "silver")))

    def test_the_cache_key_covers_the_rules(self):
        self.assertIn("code", input_fingerprint({}))

    def test_missing_housing_sources_build_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertIsNone(build_housing_silver(Path(directory), Path(directory, "silver")))
            self.assertEqual(load_housing_series(Path(directory, "silver")), [])

    def test_a_changed_archive_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            bronze = Path(directory, "bronze")
            self.write_bronze(bronze)
            (bronze / "dgfip_dvf" / "2024.zip").write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError, "checksum"):
                build_housing_silver(bronze, Path(directory, "silver"))


class GeographyTests(unittest.TestCase):
    def test_boundaries_give_names_and_regions(self):
        mapping = department_geography(boundaries_bytes())
        self.assertEqual(mapping["57"]["region"], "44")


@unittest.skipUnless(REAL_SILVER.is_file(), "real housing Silver not built (make prepare-data with housing Bronze)")
class AuditRegressionTests(unittest.TestCase):
    """PRD success measure: 2024 figures within 2 % of the source audit."""

    def test_2024_france_figures_match_the_audit(self):
        prices = pd.read_csv(REAL_SILVER)
        france = prices[(prices["year"] == 2024) & (prices["geography_id"] == FRANCE_DVF_ID)].set_index("kind")
        for kind, sales, median in (("house", 408_232, 197_728), ("apartment", 310_197, 160_000)):
            with self.subTest(kind):
                self.assertAlmostEqual(france.loc[kind, "n"] / sales, 1, delta=0.02)
                self.assertAlmostEqual(france.loc[kind, "median"] / median, 1, delta=0.02)


if __name__ == "__main__":
    unittest.main()
