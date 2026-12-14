import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from france_dashboard.catalog import DEPARTMENTS
from france_dashboard.filosofi_pipeline import SOURCE_ID, load_filosofi_series, parse_filosofi_documents


def observations():
    rows = []
    geographies = [("FRANCE", "FM")] + [("REG", f"{index:02}") for index in range(1, 15)] + [("DEP", code) for code in DEPARTMENTS]
    for level, code in geographies:
        for measure, value in (("MED_SL", 25000), ("PR_MD60", 15.0)):
            rows.append({
                "dimensions": {
                    "GEO": f"2026-{level}-{code}", "FILOSOFI_MEASURE": measure,
                    "TIME_PERIOD": "2023", "UNIT_MEASURE": "PT" if measure == "PR_MD60" else "EUR_YR",
                },
                "attributes": {"CONF_STATUS": "F", "OBS_STATUS": "A"},
                "measures": {"OBS_VALUE_NIVEAU": {"value": value}},
            })
    return [{"observations": rows}]


class FilosofiPipelineTests(unittest.TestCase):
    def test_uses_authoritative_labels_for_all_filosofi_department_codes(self):
        frame = parse_filosofi_documents(observations())
        departments = frame[frame["geography_id"].str.startswith("DEP-")]
        self.assertEqual(set(departments["geography_id"].str.removeprefix("DEP-")), set(DEPARTMENTS))
        self.assertEqual(departments.loc[departments["geography_id"].eq("DEP-31"), "geography_name"].iloc[0], "Haute-Garonne")
        self.assertEqual(departments.loc[departments["geography_id"].eq("DEP-974"), "geography_name"].iloc[0], "La Réunion")

    def test_normalizes_all_expected_regions_departments_and_france(self):
        frame = parse_filosofi_documents(observations())
        self.assertEqual(len(frame), 224)
        self.assertEqual(set(frame["indicator_id"]), {"filosofi_median_living_standard", "filosofi_poverty_rate"})
        self.assertEqual(frame.loc[frame["geography_id"].eq("FRANCE-FM"), "value"].tolist(), [25000.0, 15.0])
        self.assertEqual(set(frame["license"]), {"Licence Ouverte / Open Licence 2.0 (Etalab)"})

    def test_rejects_duplicate_observations(self):
        document = observations()[0]
        document["observations"].append(document["observations"][0])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            parse_filosofi_documents([document])

    def test_rejects_unexpected_reference_year(self):
        document = observations()[0]
        document["observations"][0]["dimensions"]["TIME_PERIOD"] = "2021"
        with self.assertRaisesRegex(ValueError, "reference year"):
            parse_filosofi_documents([document])

    def test_rejects_wrong_geographic_coverage(self):
        document = observations()[0]
        document["observations"] = document["observations"][:-2]
        with self.assertRaisesRegex(ValueError, "Unexpected DEP coverage"):
            parse_filosofi_documents([document])

    def test_loader_checks_archived_bytes_and_retains_retrieval_provenance(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_dir = root / SOURCE_ID
            source_dir.mkdir()
            content = json.dumps(observations()).encode("utf-8")
            archive = source_dir / "snapshot.json"
            archive.write_bytes(content)
            (root / "manifest.json").write_text(json.dumps({"sources": {SOURCE_ID: {
                "path": f"{SOURCE_ID}/snapshot.json",
                "sha256": hashlib.sha256(content).hexdigest(),
                "retrieved_at": "2026-10-26T00:00:00+00:00",
                "source_release": "Filosofi test vintage",
            }}}), encoding="utf-8")
            rows = load_filosofi_series(root)
            self.assertEqual(rows[0]["retrieved_at"], "2026-10-26T00:00:00+00:00")
            self.assertEqual(rows[0]["source_release"], "Filosofi test vintage")
            archive.write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError, "checksum"):
                load_filosofi_series(root)

    def test_rejects_unit_mismatch_or_missing_unit(self):
        for unit in ("PT", None):
            document = observations()[0]
            if unit is None:
                del document["observations"][0]["dimensions"]["UNIT_MEASURE"]
            else:
                document["observations"][0]["dimensions"]["UNIT_MEASURE"] = unit
            with self.subTest(unit=unit), self.assertRaisesRegex(ValueError, "Unexpected unit"):
                parse_filosofi_documents([document])

    def test_does_not_publish_confidential_values(self):
        document = observations()[0]
        document["observations"][0]["attributes"]["CONF_STATUS"] = "C"
        with self.assertRaisesRegex(ValueError, "FRANCE coverage"):
            parse_filosofi_documents([document])


if __name__ == "__main__":
    unittest.main()
