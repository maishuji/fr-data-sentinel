import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from france_dashboard.survey_pipeline import load_survey_series


SDMX_FIXTURE = '''<?xml version="1.0"?>
<StructureSpecificData><DataSet>
<Series IDBANK="001587668" TITLE_FR="Indicateur synthétique de confiance - Données CVS" INDICATEUR="IND_SYNT_CONF" FREQ="M" CORRECTION="CVS" UNIT_MEASURE="SO" UNIT_MULT="0">
<Obs TIME_PERIOD="2025-02" OBS_VALUE="92" OBS_STATUS="A" />
<Obs TIME_PERIOD="2025-01" OBS_VALUE="91" OBS_STATUS="A" />
<Obs TIME_PERIOD="2024-12" OBS_VALUE="" OBS_STATUS="M" />
</Series>
<Series IDBANK="000857192" TITLE_FR="Prix futurs - Données CVS" INDICATEUR="CAMME_PF" FREQ="M" CORRECTION="CVS" UNIT_MEASURE="SO" UNIT_MULT="0">
<Obs TIME_PERIOD="2025-02" OBS_VALUE="-4" OBS_STATUS="A" />
</Series>
<Series IDBANK="000857190" TITLE_FR="Chômage futur - Données CVS" INDICATEUR="CAMME_EF" FREQ="M" CORRECTION="CVS" UNIT_MEASURE="SO" UNIT_MULT="0">
<Obs TIME_PERIOD="2025-02" OBS_VALUE="38" OBS_STATUS="A" />
</Series>
</DataSet></StructureSpecificData>'''.encode("utf-8")


class SurveyPipelineTests(unittest.TestCase):
    def test_loads_selected_camme_series_and_preserves_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "insee_camme" / "release.xml"
            path.parent.mkdir()
            path.write_bytes(SDMX_FIXTURE)
            (root / "manifest.json").write_text(json.dumps({"sources": {"insee_camme": {
                "path": "insee_camme/release.xml", "source_release": "fixture release",
                "retrieved_at": "2026-10-15T00:00:00+00:00",
            }}}))

            frames = load_survey_series(root)

        self.assertEqual(len(frames), 3)
        frame = pd.concat(frames, ignore_index=True)
        self.assertEqual(set(frame["indicator_id"]), {
            "survey_consumer_confidence", "survey_price_expectations", "survey_unemployment_expectations"
        })
        confidence = frame[frame["indicator_id"].eq("survey_consumer_confidence")].sort_values("period")
        self.assertEqual(list(confidence["period"]), ["2024-12", "2025-01", "2025-02"])
        self.assertTrue(pd.isna(confidence.iloc[0]["value"]))
        self.assertEqual(confidence.iloc[-1]["value"], 92)
        self.assertEqual(confidence.iloc[-1]["survey_id"], "insee_camme")
        self.assertEqual(confidence.iloc[-1]["collection_mode"], "telephone")
        self.assertEqual(confidence.iloc[-1]["source_release"], "fixture release")

    def test_rejects_unknown_or_non_monthly_observations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "insee_camme" / "release.xml"
            path.parent.mkdir()
            path.write_bytes(SDMX_FIXTURE.replace(b"2025-02", b"2025"))
            (root / "manifest.json").write_text(json.dumps({"sources": {"insee_camme": {
                "path": "insee_camme/release.xml"
            }}}))
            with self.assertRaisesRegex(ValueError, "monthly period"):
                load_survey_series(root)


if __name__ == "__main__":
    unittest.main()
