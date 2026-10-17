"""Read only the audited 2024–2025 answers from DREES aggregate tables."""

from __future__ import annotations

import io
import json
import math
from pathlib import Path
from zipfile import BadZipFile

from openpyxl import load_workbook

DREES_SOURCE_ID = "drees_barometer"
DREES_QUESTIONS = {
    "IN02": ("survey_drees_inequality_past", "Globalement, depuis 5 ans, diriez-vous que les inégalités en France...", "Ont plutôt augmenté"),
    "IN03": ("survey_drees_inequality_future", "À l'avenir, pensez-vous que les inégalités en France...", "Vont plutôt augmenter"),
    "PE01": ("survey_drees_poverty_past", "Selon vous, depuis 5 ans, la pauvreté et l'exclusion en France...", "Ont augmenté"),
    "PE02": ("survey_drees_poverty_future", "Et à l'avenir, pensez-vous que la pauvreté et l'exclusion en France...", "Vont plutôt augmenter"),
}
YEARS = ("2024", "2025")
DREES_NOTES = (
    "Part de réponses pondérée ; perception subjective, ni taux de pauvreté ni mesure des inégalités. "
    "Pilote limité à 2024–2025 : les vagues antérieures ne sont pas publiées ici. "
    "Base brute par question, pas un effectif pondéré ; l'institut et les dates de terrain "
    "2024 ne sont pas établis par la note méthodologique 2025. "
    "Source : Baromètre d'opinion Drees, 2024 - 2025."
)


def _title(text):
    return str(text or "").replace("’", "'").replace("…", "...").strip().rstrip(" ?")


def _nonnegative_number(value):
    return (not isinstance(value, bool) and isinstance(value, (int, float))
            and math.isfinite(value) and value >= 0)


def extract_drees_percentages(content: bytes) -> list[dict]:
    """Fail closed on missing questions, years or weighted-percentage columns."""
    try:
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except (OSError, ValueError, TypeError, KeyError, BadZipFile) as error:
        raise ValueError("Invalid DREES aggregate XLSX workbook.") from error
    if "SOMMAIRE" not in workbook:
        raise ValueError("DREES workbook has no SOMMAIRE.")
    summary = {}
    for row in workbook["SOMMAIRE"].iter_rows(values_only=True):
        title = str(row[1] or "") if len(row) > 1 else ""
        code = title.split(".", 1)[0]
        if code in DREES_QUESTIONS:
            if code in summary:
                raise ValueError(f"Duplicate DREES question {code} in SOMMAIRE.")
            summary[code] = (str(row[0]), title)
    if set(summary) != set(DREES_QUESTIONS):
        raise ValueError("DREES SOMMAIRE is missing expected questions.")

    observations = []
    for code, (indicator_id, wording, answer) in DREES_QUESTIONS.items():
        sheet_name, title = summary[code]
        if sheet_name not in workbook or _title(title) != f"{code}. {wording}":
            raise ValueError(f"DREES question {code} has changed or its sheet is missing.")
        sheet = workbook[sheet_name]
        if _title(sheet.cell(9, 2).value) != _title(title) or sheet.cell(10, 2).value != "Base brute":
            raise ValueError(f"DREES question {code} has unexpected sheet headers.")
        years = {}
        for column in range(3, sheet.max_column, 2):
            year = str(sheet.cell(8, column).value or "")
            if year in YEARS:
                if year in years:
                    raise ValueError(f"DREES question {code} duplicates year {year}.")
                years[year] = column
        if set(years) != set(YEARS):
            raise ValueError(f"DREES question {code} is missing a pilot year.")
        matching = [row for row in sheet.iter_rows(min_row=11, values_only=True)
                    if len(row) > 1 and row[1] == answer]
        if len(matching) != 1:
            raise ValueError(f"DREES question {code} changed its response modality.")
        response = matching[0]
        for year in YEARS:
            column = years[year]
            base = sheet.cell(10, column).value
            count = response[column - 1] if len(response) > column - 1 else None
            percent = response[column] if len(response) > column else None
            if (not _nonnegative_number(base) or base == 0
                    or not _nonnegative_number(count)
                    or not _nonnegative_number(percent) or percent > 100):
                raise ValueError(f"DREES question {code} has invalid values for {year}.")
            if abs(count / base * 100 - percent) > 0.01:
                raise ValueError(f"DREES question {code} has an inconsistent percentage for {year}.")
            observations.append({
                "indicator_id": indicator_id, "question_id": code,
                "question_wording": title, "period": year,
                "value": float(percent), "sample_size": int(base),
            })
    return observations


def load_drees_series(raw_root: Path = Path("data/bronze")) -> list[dict]:
    """Normalize an archived XLSX; absence is optional, corruption is fatal."""
    manifest_path = raw_root / "manifest.json"
    if not manifest_path.exists():
        return []
    record = json.loads(manifest_path.read_text(encoding="utf-8")).get("sources", {}).get(DREES_SOURCE_ID)
    if not record:
        return []
    relative_path = record.get("path")
    if not relative_path or not (raw_root / relative_path).is_file():
        raise FileNotFoundError("Archived DREES aggregate workbook is missing.")
    rows = extract_drees_percentages((raw_root / relative_path).read_bytes())
    for row in rows:
        year = row["period"]
        row.update({
            "geography_id": "FR", "geography_name": "France", "unit": "% de réponses pondérées",
            "category": DREES_QUESTIONS[row["question_id"]][2],
            "denominator": "Base brute de la question", "denominator_year": year,
            "population_group": "Population vivant en France métropolitaine (enquête DREES)",
            "source_id": DREES_SOURCE_ID, "survey_id": DREES_SOURCE_ID,
            "source_release": record.get("source_release", "2025"),
            "retrieved_at": record.get("retrieved_at", "not recorded"),
            "status": "published", "break_id": "", "notes": DREES_NOTES,
            "fieldwork_start": "2025-10-13" if year == "2025" else "",
            "fieldwork_end": "2025-12-18" if year == "2025" else "",
            "collection_mode": "face_a_face", "commissioner": "Drees",
            "survey_institute": "Ipsos bva" if year == "2025" else "",
            "response_basis": "weighted_percentage",
        })
    return rows
