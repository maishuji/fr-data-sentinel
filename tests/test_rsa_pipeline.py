"""Normalize the audited post-break DREES RSA series from Bronze."""

import csv
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

from france_dashboard.pipeline import prepare_data
from france_dashboard.rsa_pipeline import (
    DREES_RSA_ENIACRAMS_SOURCE_ID,
    DREES_RSA_NATIONAL_SOURCE_ID,
    DREES_RSA_PROFILE_SOURCE_ID,
    INSEE_POPULATION_SOURCE_ID,
    calculate_rsa_population_shares,
    extract_rsa_covered_counts,
    extract_rsa_profiles,
    load_rsa_population_denominators,
    load_rsa_series,
    parse_insee_population,
    parse_rsa_eniacrams_csv,
    validate_rsa_content,
)
from france_dashboard.sources import DREES_RSA_DOWNLOADS, INSEE_RSA_POPULATION_DOWNLOADS


def population_xml():
    observations = "".join(
        f'<Obs TIME_PERIOD="{year}-01" OBS_VALUE="{68_000 + year - 2018}" OBS_STATUS="A" />'
        for year in range(2018, 2026)
    )
    return (
        '<GenericData><Series IDBANK="001641607" FREQ="M" REF_AREA="FE" '
        'UNIT_MEASURE="INDIVIDUS" UNIT_MULT="3" '
        'TITLE="Population au début du mois - France y compris Mayotte à partir de 2014" '
        'LAST_UPDATE="2026-01-15">'
        f"{observations}</Series></GenericData>"
    ).encode()

NATIONAL_TITLE = "RSA et prime d'activité : Données nationales"
NATIONAL_TABLES = {
    "Tableau 1": "Tableau 1 Nombre d'allocataires du RSA et de la prime d'activité au 31 décembre de chaque année en France depuis 2009",
    "Tableau 2": "Tableau 2 Nombre d'adultes bénéficiaires (allocataires+conjoints) du RSA et de la prime d'activité au 31 décembre de chaque année en France depuis 2009",
    "Tableau 3": "Tableau 3 Nombre de personnes couvertes par le RSA et la prime d'activité au 31 décembre de chaque année en France depuis 2009",
}
PROFILE_TITLE = "RSA et prime d'activité : Données par sexe et configuration familiale"
PROFILE_TABLES = {
    "Tableau 1": "Tableau 1 Répartition par sexe et situation familiale des bénéficiaires du RSA (socle) au 31 décembre de chaque année depuis 2009",
    "Tableau 2": "Tableau 2 Répartition par sexe et situation familiale des bénéficiaires de la prime d'activité au 31 décembre de chaque année depuis 2016",
}
YEARS = tuple(range(2017, 2025))
ENIACRAMS_COLUMNS = (
    "serie_id", "serie_label", "age", "prestation", "annee", "maturite",
    "maturite_a_privilegier", "modalite", "unite", "valeur", "statut_diffusion",
)
ENIACRAMS_CONTRACTS = (
    (
        "traj05",
        "Nombre cumulé d'années de présence dans les minima sociaux au 31/12 des années n-10 à n-1 selon le dispositif",
        "35-64 ans",
        "Moyenne",
        range(2016, 2025),
        "rsa_minima_presence_years_10y_mean",
    ),
    (
        "traj06",
        "Ancienneté dans les minima sociaux sur la période n-10 à n-1 selon le dispositif",
        "35-64 ans",
        "Moyenne",
        range(2016, 2025),
        "rsa_minima_continuous_seniority_10y_mean",
    ),
    (
        "sor02",
        "Taux de sortie du dispositif au cours de l’année n",
        "17 ans et plus",
        "Pourcentage",
        range(2018, 2025),
        "rsa_exit_share_1y",
    ),
)


def eniacrams_csv_bytes(*, bom=True, delimiter=";"):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=ENIACRAMS_COLUMNS, delimiter=delimiter)
    writer.writeheader()
    for series_id, label, age, unit, years, _indicator_id in ENIACRAMS_CONTRACTS:
        for index, year in enumerate(years):
            value = float(20 + index if unit == "Pourcentage" else index + 1)
            writer.writerow({
                "serie_id": series_id,
                "serie_label": label,
                "age": age,
                "prestation": "RSA",
                "annee": year,
                "maturite": (
                    "fr6" if series_id == "sor02"
                    else "fr2" if year == 2016
                    else "fr2_fr6"
                ),
                "maturite_a_privilegier": 1,
                "modalite": "",
                "unite": unit,
                "valeur": value,
                "statut_diffusion": "Diffusée",
            })
    content = output.getvalue().encode("utf-8")
    return b"\xef\xbb\xbf" + content if bom else content


def _save(book):
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


def national_workbook_bytes(inconsistent_total=False, scope="Champ : France."):
    book = Workbook()
    summary = book.active
    summary.title = "Sommaire"
    summary.append([NATIONAL_TITLE])
    summary.append([])
    for name, title in NATIONAL_TABLES.items():
        summary.append([name, title])
        sheet = book.create_sheet(name)
        sheet["A1"] = title
        if name != "Tableau 3":
            sheet.append([None, 2024])
            sheet.append([None, "RSA (socle)"])
            sheet.append([None, "Champ : France métropolitaine."])

    sheet = book["Tableau 3"]
    sheet["B33"] = "Nombre de personnes couvertes par le RSA et la prime d'activité au 31 décembre de chaque année en France depuis 2011"
    headers = (2011, 2012, 2013, 2014, 2015, 2016, 2017, "2016 (2)", *YEARS)
    for column, header in enumerate(headers, start=3):
        sheet.cell(35, column, header)
    labels = {
        42: "RSA seul",
        43: "RSA + prime d'activité",
        44: "RSA (socle)",
        45: "dont majoré ",
        46: 'dont RSA "jeune"',
        47: "RSA activité seul",
        48: "dont majoré ",
        49: 'dont RSA "jeune"',
    }
    for row, label in labels.items():
        sheet.cell(row, 2, label)
    for column, header in enumerate(headers, start=3):
        normalized_year = int(str(header).split()[0])
        total = 9000 if column == 9 else 2000 + normalized_year - 2017
        rsa_only = total * 7 // 10
        combined = total - rsa_only
        sheet.cell(42, column, rsa_only)
        sheet.cell(43, column, combined)
        sheet.cell(44, column, total + (1000 if inconsistent_total and header == 2024 else 0))
        sheet.cell(45, column, total // 5)
        sheet.cell(46, column, total // 100)
    sheet["B29"] = "Champ : France métropolitaine."
    sheet["B58"] = 'La "population couverte par le RSA" désigne l\'allocataire, le conjoint et les personnes à charge.'
    sheet["B60"] = scope
    sheet["B61"] = "Sources : CNAF ; MSA."
    return _save(book)


def profile_workbook_bytes(inconsistent_percentage=False, scope="Champ : France. "):
    book = Workbook()
    summary = book.active
    summary.title = "Sommaire"
    summary.append([PROFILE_TITLE])
    summary.append([])
    for name, title in PROFILE_TABLES.items():
        summary.append([name, title])
        sheet = book.create_sheet(name)
        sheet["A1"] = title

    sheet = book["Tableau 1"]
    headers = (2016, 2017, "2016 (4)", *YEARS)
    for index, header in enumerate(headers):
        column = 3 + 2 * index
        sheet.cell(4, column, header)
        sheet.cell(5, column, "Effectif")
        sheet.cell(5, column + 1, "%")
    categories = (
        (6, "Femmes", 60),
        (7, "femmes seules sans personne à charge", 20),
        (8, "femmes en couple avec 1 personne à charge", 40),
        (9, "Hommes", 40),
        (10, "hommes seuls sans personne à charge", 15),
        (11, "hommes en couple avec 1 personne à charge", 25),
        (12, "Total", 100),
    )
    for row, label, _count in categories:
        sheet.cell(row, 2, label)
    for index, header in enumerate(headers):
        column = 3 + 2 * index
        for row, _label, count in categories:
            sheet.cell(row, column, 999 if index == 1 else count)
            percentage = float(count)
            if inconsistent_percentage and header == 2024 and row == 7:
                percentage += 1
            sheet.cell(row, column + 1, percentage)
    sheet["B30"] = "Attention, rupture de série."
    sheet["B35"] = scope
    if scope.strip() != "Champ : France.":
        sheet["B2"] = "Champ : France."
    sheet["B36"] = "Sources : CNAF ; MSA."

    activity = book["Tableau 2"]
    for marker in (2024, "Effectifs", "%", "Femmes", "Hommes", "Total", "Champ : France. "):
        activity.append([None, marker])
    return _save(book)


def rsa_manifest_record(source_id, path, content, root):
    """Build the complete provenance record produced by the Bronze fetcher."""
    spec = (
        INSEE_RSA_POPULATION_DOWNLOADS[source_id]
        if source_id == INSEE_POPULATION_SOURCE_ID
        else DREES_RSA_DOWNLOADS[source_id]
    )
    return {
        "path": str(path.relative_to(root)),
        "source_id": source_id,
        "publisher": spec["publisher"],
        "source_url": spec["url"],
        "dataset_url": spec["dataset_url"],
        "license": spec["license"],
        "source_release": (
            "2026-01-15" if source_id == INSEE_POPULATION_SOURCE_ID else spec["release"]
        ),
        "retrieved_at": "2026-10-20T00:00:00+00:00",
        "sha256": hashlib.sha256(content).hexdigest(),
        "size_bytes": len(content),
    }


def archived_rsa_sources(root):
    trajectories_path = root / DREES_RSA_ENIACRAMS_SOURCE_ID / "trajectories.csv"
    national_path = root / DREES_RSA_NATIONAL_SOURCE_ID / "national.xlsx"
    profile_path = root / DREES_RSA_PROFILE_SOURCE_ID / "profiles.xlsx"
    population_path = root / INSEE_POPULATION_SOURCE_ID / "population.xml"
    trajectories_path.parent.mkdir(parents=True)
    national_path.parent.mkdir(parents=True)
    profile_path.parent.mkdir(parents=True)
    population_path.parent.mkdir(parents=True)
    trajectories_content = eniacrams_csv_bytes(delimiter=",")
    national_content = national_workbook_bytes()
    profile_content = profile_workbook_bytes()
    population_content = population_xml()
    trajectories_path.write_bytes(trajectories_content)
    national_path.write_bytes(national_content)
    profile_path.write_bytes(profile_content)
    population_path.write_bytes(population_content)
    manifest = {
        "sources": {
            DREES_RSA_ENIACRAMS_SOURCE_ID: rsa_manifest_record(
                DREES_RSA_ENIACRAMS_SOURCE_ID,
                trajectories_path,
                trajectories_content,
                root,
            ),
            DREES_RSA_NATIONAL_SOURCE_ID: rsa_manifest_record(
                DREES_RSA_NATIONAL_SOURCE_ID, national_path, national_content, root
            ),
            DREES_RSA_PROFILE_SOURCE_ID: rsa_manifest_record(
                DREES_RSA_PROFILE_SOURCE_ID, profile_path, profile_content, root
            ),
            INSEE_POPULATION_SOURCE_ID: rsa_manifest_record(
                INSEE_POPULATION_SOURCE_ID, population_path, population_content, root
            ),
        }
    }
    (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


class RsaPipelineTests(unittest.TestCase):
    def test_parses_only_three_audited_eniacrams_kpis(self):
        rows = parse_rsa_eniacrams_csv(eniacrams_csv_bytes())
        source = DREES_RSA_DOWNLOADS[DREES_RSA_ENIACRAMS_SOURCE_ID]

        self.assertTrue(source["url"].endswith("/attachments/donnees_csv"))
        self.assertEqual(source["license"], "Licence Ouverte v2.0 (Etalab)")
        self.assertEqual(source["release"], "2024")
        self.assertEqual(len(rows), 25)
        self.assertEqual(
            {row["indicator_id"] for row in rows},
            {
                "rsa_minima_presence_years_10y_mean",
                "rsa_minima_continuous_seniority_10y_mean",
                "rsa_exit_share_1y",
            },
        )
        self.assertEqual(
            [row["period"] for row in rows if row["indicator_id"] == "rsa_exit_share_1y"],
            [str(year) for year in range(2018, 2025)],
        )
        mean_row = next(
            row for row in rows
            if row["indicator_id"] == "rsa_minima_presence_years_10y_mean"
        )
        self.assertEqual(mean_row["age"], "35-64 ans")
        self.assertEqual(mean_row["unit"], "fins d'année moyennes avec un minimum social sur 10")
        self.assertNotIn("durée complète RSA", mean_row.get("notes", ""))
        exit_row = next(row for row in rows if row["indicator_id"] == "rsa_exit_share_1y")
        self.assertEqual(exit_row["age"], "17 ans et plus")
        self.assertEqual(
            exit_row["unit"],
            "% des bénéficiaires du RSA à la fin de l'année précédente",
        )

        self.assertEqual(parse_rsa_eniacrams_csv(eniacrams_csv_bytes(bom=False)), rows)
        self.assertEqual(
            parse_rsa_eniacrams_csv(eniacrams_csv_bytes(bom=False, delimiter=",")),
            rows,
        )
        validate_rsa_content(eniacrams_csv_bytes(), DREES_RSA_ENIACRAMS_SOURCE_ID)

    def test_rejects_changed_eniacrams_schema_and_contract_rows(self):
        valid = eniacrams_csv_bytes(bom=False).decode("utf-8")
        header, first, remainder = valid.split("\r\n", 2)
        mutations = {
            "separator": valid.replace(";", "|"),
            "schema": valid.replace(header, header + ";unexpected", 1),
            "series": valid.replace("traj05", "traj99", 1),
            "label": valid.replace("Nombre cumulé", "Nombre total", 1),
            "age": valid.replace("35-64 ans", "18-64 ans", 1),
            "benefit": valid.replace(";RSA;", ";AAH;", 1),
            "status": valid.replace(";Diffusée", ";Provisoire", 1),
            "maturity": valid.replace(";1;;Moyenne;", ";0;;Moyenne;", 1),
            "unit": valid.replace(";Moyenne;", ";Pourcentage;", 1),
            "missing_year": header + "\r\n" + remainder,
            "duplicate": header + "\r\n" + first + "\r\n" + first + "\r\n" + remainder,
            "non_finite": valid.replace(";1.0;Diffusée", ";NaN;Diffusée", 1),
            "mean_out_of_range": valid.replace(";1.0;Diffusée", ";10.1;Diffusée", 1),
            "percentage_out_of_range": valid.replace(";20.0;Diffusée", ";100.1;Diffusée", 1),
        }
        for case, content in mutations.items():
            with self.subTest(case=case), self.assertRaises((TypeError, ValueError)):
                parse_rsa_eniacrams_csv(content.encode("utf-8"))

    def test_loads_trajectory_kpis_with_explicit_windows_and_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archived_rsa_sources(root)
            rows = load_rsa_series(root)

        trajectories = [row for row in rows if row["source_id"] == DREES_RSA_ENIACRAMS_SOURCE_ID]
        self.assertEqual(len(trajectories), 25)
        self.assertEqual(
            {row["indicator_id"] for row in trajectories},
            {
                "rsa_minima_presence_years_10y_mean",
                "rsa_minima_continuous_seniority_10y_mean",
                "rsa_exit_share_1y",
            },
        )
        presence_2024 = next(
            row for row in trajectories
            if row["indicator_id"] == "rsa_minima_presence_years_10y_mean"
            and row["period"] == "2024"
        )
        self.assertEqual(presence_2024["age_group"], "35-64 ans")
        self.assertEqual(presence_2024["window_start"], "2014-12-31")
        self.assertEqual(presence_2024["window_end"], "2023-12-31")
        self.assertEqual(presence_2024["source_series_id"], "traj05")
        self.assertEqual(presence_2024["source_maturity"], "fr2_fr6")
        presence_2016 = next(
            row for row in trajectories
            if row["indicator_id"] == "rsa_minima_presence_years_10y_mean"
            and row["period"] == "2016"
        )
        self.assertEqual(presence_2016["source_maturity"], "fr2")
        self.assertEqual(presence_2024["reference_type"], "retrospective_year_end_window")
        self.assertNotIn("durée moyenne du RSA", presence_2024["notes"].lower())

        exit_2024 = next(
            row for row in trajectories
            if row["indicator_id"] == "rsa_exit_share_1y" and row["period"] == "2024"
        )
        self.assertEqual(exit_2024["age_group"], "17 ans et plus")
        self.assertEqual(exit_2024["window_start"], "2023-12-31")
        self.assertEqual(exit_2024["window_end"], "2024-12-31")
        self.assertEqual(exit_2024["reference_type"], "year_end_transition")
        self.assertEqual(exit_2024["denominator_year"], "2023")

    def test_parses_required_january_population_and_converts_thousands_once(self):
        rows = parse_insee_population(population_xml())
        self.assertEqual([row["period"] for row in rows], [f"{year}-01" for year in range(2018, 2026)])
        self.assertEqual(rows[0]["value"], 68_000_000.0)
        self.assertEqual(rows[0]["status"], "A")
        self.assertEqual(rows[0]["last_update"], "2026-01-15")

    def test_loads_population_manifest_with_integrity_and_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            content = population_xml()
            path = root / INSEE_POPULATION_SOURCE_ID / "population.xml"
            path.parent.mkdir()
            path.write_bytes(content)
            spec = INSEE_RSA_POPULATION_DOWNLOADS[INSEE_POPULATION_SOURCE_ID]
            record = {
                "path": str(path.relative_to(root)), "source_id": INSEE_POPULATION_SOURCE_ID,
                "publisher": spec["publisher"], "source_url": spec["url"],
                "dataset_url": spec["dataset_url"], "license": spec["license"],
                "source_release": "2026-01-15", "retrieved_at": "2026-10-20T00:00:00+00:00",
                "sha256": hashlib.sha256(content).hexdigest(), "size_bytes": len(content),
            }
            (root / "manifest.json").write_text(json.dumps({"sources": {INSEE_POPULATION_SOURCE_ID: record}}))
            rows = load_rsa_population_denominators(root)
            self.assertEqual(rows[0]["source_id"], INSEE_POPULATION_SOURCE_ID)
            self.assertEqual(rows[0]["source_release"], "2026-01-15")
            self.assertEqual(rows[0]["retrieved_at"], record["retrieved_at"])

            path.write_bytes(content + b" ")
            with self.assertRaisesRegex(ValueError, "archive size changed"):
                load_rsa_population_denominators(root)

    def test_calculates_year_n_share_against_january_n_plus_one_with_lineage(self):
        denominators = [{
            "period": "2025-01", "value": 70_000_000.0, "status": "A",
            "source_id": INSEE_POPULATION_SOURCE_ID, "source_release": "2026-01-15",
            "retrieved_at": "2026-10-20T00:00:00+00:00",
        }]
        rows = calculate_rsa_population_shares(
            [{"period": "2024", "value": 3_500_000.0}], denominators
        )
        self.assertEqual(rows[0]["value"], 5.0)
        self.assertEqual(rows[0]["denominator_reference_date"], "2025-01-01")
        self.assertEqual(rows[0]["denominator_status"], "A")
        self.assertEqual(rows[0]["denominator_source_id"], INSEE_POPULATION_SOURCE_ID)
        self.assertEqual(rows[0]["denominator_source_release"], "2026-01-15")
        self.assertEqual(rows[0]["denominator_retrieved_at"], "2026-10-20T00:00:00+00:00")

        for invalid_denominators in ([], denominators * 2, [{**denominators[0], "value": 0}]):
            with self.assertRaises(ValueError):
                calculate_rsa_population_shares([{"period": "2024", "value": 1}], invalid_denominators)
        with self.assertRaises(ValueError):
            calculate_rsa_population_shares(
                [{"period": "2024", "value": 70_000_001}], denominators
            )

    def test_extracts_post_break_france_covered_population(self):
        rows = extract_rsa_covered_counts(national_workbook_bytes())
        self.assertEqual([row["period"] for row in rows], [str(year) for year in YEARS])
        self.assertEqual(rows[0]["value"], 2000.0)
        self.assertEqual(rows[-1]["value"], 2007.0)
        self.assertEqual({row["population_group"] for row in rows}, {
            "Allocataire, conjoint et personnes à charge couverts par le RSA"
        })
        with self.assertRaises(ValueError):
            extract_rsa_covered_counts(national_workbook_bytes(inconsistent_total=True))

    def test_rejects_changed_scope_in_the_selected_france_blocks(self):
        with self.assertRaisesRegex(ValueError, "selected block.*Champ : France"):
            extract_rsa_covered_counts(
                national_workbook_bytes(scope="Champ : France métropolitaine.")
            )
        with self.assertRaisesRegex(ValueError, "selected block.*Champ : France"):
            extract_rsa_profiles(
                profile_workbook_bytes(scope="Champ : France métropolitaine. ")
            )

    def test_extracts_separate_sex_and_family_profile_dimensions(self):
        rows = extract_rsa_profiles(profile_workbook_bytes())
        self.assertEqual(len(rows), len(YEARS) * 6)
        self.assertEqual({row["profile_dimension"] for row in rows}, {
            "sex", "sex_and_family_configuration"
        })
        recent = [row for row in rows if row["period"] == "2024"]
        self.assertEqual(sum(row["value"] for row in recent if row["profile_dimension"] == "sex"), 100)
        self.assertEqual(sum(row["count"] for row in recent if row["profile_dimension"] == "sex"), 100)
        self.assertTrue(all(row["denominator_value"] == 100 for row in recent))
        with self.assertRaises(ValueError):
            extract_rsa_profiles(profile_workbook_bytes(inconsistent_percentage=True))

    def test_loads_complete_archives_with_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archived_rsa_sources(root)
            rows = load_rsa_series(root)
        self.assertEqual(len(rows), len(YEARS) * 8 + 25)
        self.assertEqual({row["indicator_id"] for row in rows}, {
            "rsa_covered_population_count", "rsa_covered_population_share",
            "rsa_recipient_profile_share", "rsa_minima_presence_years_10y_mean",
            "rsa_minima_continuous_seniority_10y_mean", "rsa_exit_share_1y",
        })
        shares = [row for row in rows if row["indicator_id"] == "rsa_covered_population_share"]
        self.assertEqual(len(shares), 8)
        self.assertTrue(all(row["source_id"] == DREES_RSA_NATIONAL_SOURCE_ID for row in shares))
        self.assertTrue(all(row["denominator_source_id"] == INSEE_POPULATION_SOURCE_ID for row in shares))
        self.assertTrue(all(row["denominator_year"] == str(int(row["period"]) + 1) for row in shares))
        self.assertEqual({row["reference_date"][-5:] for row in rows}, {"12-31"})
        self.assertEqual({row["license"] for row in rows}, {"Licence Ouverte v2.0 (Etalab)"})

    def test_partial_archive_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archived_rsa_sources(root)
            manifest_path = root / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            del manifest["sources"][DREES_RSA_PROFILE_SOURCE_ID]
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(FileNotFoundError):
                load_rsa_series(root)

    def test_strict_preparation_keeps_previous_gold_without_rsa(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            gold_root = root / "gold"
            gold_root.mkdir()
            previous = gold_root / "indicators.csv"
            previous.write_text("previous gold snapshot\n", encoding="utf-8")

            with self.assertRaisesRegex(
                FileNotFoundError,
                "drees_rsa_eniacrams_trajectories.*drees_rsa_national.*drees_rsa_profiles.*insee_population_monthly_rsa",
            ):
                prepare_data(
                    raw_root=root / "bronze",
                    fallback_root=root / "fallback",
                    output_root=gold_root,
                    silver_root=root / "silver",
                    legacy_output_root=root / "processed",
                    require_rsa=True,
                )

            self.assertEqual(previous.read_text(encoding="utf-8"), "previous gold snapshot\n")
            self.assertFalse((root / "silver").exists())

    def test_missing_or_changed_bronze_provenance_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archived_rsa_sources(root)
            manifest_path = root / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            record = manifest["sources"][DREES_RSA_NATIONAL_SOURCE_ID]
            manifest["sources"][DREES_RSA_NATIONAL_SOURCE_ID] = {"path": record["path"]}
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "manifest provenance is missing"):
                load_rsa_series(root)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archived_rsa_sources(root)
            manifest_path = root / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            record = manifest["sources"][DREES_RSA_NATIONAL_SOURCE_ID]
            national_path = root / record["path"]
            national_path.write_bytes(national_path.read_bytes() + b"tampered")
            record["size_bytes"] = national_path.stat().st_size
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "archive checksum changed"):
                load_rsa_series(root)

    def test_prepare_data_publishes_rsa_schema_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bronze = root / "bronze"
            archived_rsa_sources(bronze)
            frame = prepare_data(
                raw_root=bronze,
                fallback_root=root / "fallback",
                output_root=root / "gold",
                silver_root=root / "silver",
                legacy_output_root=root / "processed",
                require_rsa=True,
            )
            metadata = json.loads((root / "gold" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(set(frame["indicator_id"]), {
            "rsa_covered_population_count", "rsa_covered_population_share",
            "rsa_recipient_profile_share", "rsa_minima_presence_years_10y_mean",
            "rsa_minima_continuous_seniority_10y_mean", "rsa_exit_share_1y",
        })
        lineage = {
            "denominator_source_id", "denominator_source_release",
            "denominator_retrieved_at", "denominator_reference_date", "denominator_status",
        }
        self.assertTrue(lineage.issubset(frame.columns))
        self.assertEqual(metadata["schema"], "common-observation-v6")
        self.assertIn("common-observation-v5", metadata["compatible_schemas"])
        self.assertEqual(set(metadata["added_columns"]), {
            "window_start", "window_end", "age_group", "source_series_id",
            "source_maturity",
        })


if __name__ == "__main__":
    unittest.main()
