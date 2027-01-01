#!/usr/bin/env python3
"""Extract the committed demo sample from a locally prepared Gold table.

Rows are copied verbatim: values and provenance columns are never edited. Only
sources listed in ``REDISTRIBUTABLE`` are kept; every other source found in the
input is dropped and listed in the demo manifest.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from france_dashboard.quality import validate_international_observations, validate_observations  # noqa: E402
from france_dashboard.sources import HOUSING_DATA_GOUV_DOWNLOADS  # noqa: E402

LICENCE_OUVERTE = "Licence Ouverte / Open Licence 2.0 (Etalab)"
LICENCE_OUVERTE_URL = "https://www.etalab.gouv.fr/licence-ouverte-open-licence"
INSEE_TERMS_URL = "https://www.insee.fr/fr/information/2008466"
EUROSTAT_TERMS_URL = "https://ec.europa.eu/eurostat/web/main/help/copyright-notice"
CC_BY = "Creative Commons Attribution 4.0 International"


def _terms(publisher: str, license_name: str, license_url: str) -> dict[str, str]:
    return {"publisher": publisher, "license": license_name, "license_url": license_url}


_DREES = _terms("Drees", LICENCE_OUVERTE, LICENCE_OUVERTE_URL)
_INTERIOR = _terms("Ministère de l’Intérieur — DSED", LICENCE_OUVERTE, LICENCE_OUVERTE_URL)
_SSMSI = _terms("Ministère de l’Intérieur — SSMSI", LICENCE_OUVERTE, LICENCE_OUVERTE_URL)
_INSEE = _terms("Insee", LICENCE_OUVERTE, INSEE_TERMS_URL)
_EUROSTAT = _terms("Eurostat", "Eurostat reuse policy (source acknowledgement)", EUROSTAT_TERMS_URL)
_DGFIP_DVF = _terms(
    "DGFiP", "Licence Ouverte / Open Licence 2.0 (Etalab) and DGFiP DVF terms of use",
    HOUSING_DATA_GOUV_DOWNLOADS["dgfip_dvf"]["license_url"],
)

REDISTRIBUTABLE = {
    # Housing: Gold holds only France, region and department aggregates with n >= 30 (ADR 0006).
    "dgfip_dvf": _DGFIP_DVF,
    "dgfip_rei": _terms("DGFiP", LICENCE_OUVERTE, LICENCE_OUVERTE_URL),
    "eurostat_hicp_monthly_fr": _EUROSTAT,
    "drees_barometer": _DREES,
    "drees_rsa_eniacrams_trajectories": _DREES,
    "drees_rsa_national": _DREES,
    "drees_rsa_profiles": _DREES,
    "eurostat_demography": _EUROSTAT,
    "eurostat_employment_rate": _EUROSTAT,
    "eurostat_gdp_per_capita": _EUROSTAT,
    "eurostat_gov_debt": _EUROSTAT,
    "eurostat_unemployment": _EUROSTAT,
    "eurostat_at_risk_of_poverty": _EUROSTAT,
    "eurostat_early_leavers": _EUROSTAT,
    "eurostat_hicp_inflation": _EUROSTAT,
    "eurostat_housing_cost_overburden": _EUROSTAT,
    "eurostat_life_expectancy_men": _EUROSTAT,
    "eurostat_life_expectancy_total": _EUROSTAT,
    "eurostat_life_expectancy_women": _EUROSTAT,
    "eurostat_tertiary_attainment": _EUROSTAT,
    # Economy sectors: national accounts shares and the monthly car output index (ADR 0014, 0015).
    "eurostat_sector_value_added": _EUROSTAT,
    "eurostat_car_value_added": _EUROSTAT,
    "eurostat_car_employment": _EUROSTAT,
    "eurostat_car_production_index": _EUROSTAT,
    "ilostat": _terms("International Labour Organization", CC_BY, "https://www.ilo.org/rights-and-permissions"),
    "insee_camme": _INSEE,
    "insee_filosofi_2023": _INSEE,
    "insee_immigrant_population_2026": _INSEE,
    "insee_rp2021_individuals": _INSEE,
    "interior_first_titles_2023": _INTERIOR,
    "interior_titles_2025": _INTERIOR,
    "interior_valid_titles_2023": _INTERIOR,
    "ssmsi_regional_2025": _SSMSI,
    "ssmsi_suspects_characteristics_2026": _SSMSI,
    "ssmsi_victims_characteristics_2026": _SSMSI,
    "taiwan_hpa_smoking": _terms(
        "Taiwan (ROC) Health Promotion Administration", "Open Government Data License 1.0",
        "https://data.gov.tw/license",
    ),
    "world_bank_wdi": _terms("World Bank", CC_BY, "https://datacatalog.worldbank.org/public-licenses"),
}

# Reasons are limited to what the registry or the publisher's terms establish.
EXCLUDED = {
    "imf_weo": "IMF terms restrict commercial reuse; no open licence established.",
    "oecd_pisa": "Licence of the PISA 2025 report not established; earlier PISA content was non-commercial.",
    "taiwan_dgbas_sector_shares": "Registry records only generic website terms.",
    "taiwan_dgbas_unemployment": "Registry records only generic website terms.",
    "taiwan_moe": "Registry records only generic website terms.",
    "taiwan_moi": "Registry asks to verify reuse conditions before redistribution.",
    "unesco_uis": "Registry records only generic terms; share-alike obligations not reviewed.",
    "who_gho_recorded_alcohol": "WHO legacy dataset terms restrict reuse.",
    "who_gho_smoking": "WHO legacy dataset terms restrict reuse.",
}
NOT_REVIEWED = "Redistribution terms not reviewed for the demo sample."

SAFETY_GEOGRAPHIES = ("FR", "11", "93")
INTERNATIONAL_COUNTRIES = ("FR", "DE", "NL", "SE", "DK", "ES", "IT", "JP", "KR")
INTERNATIONAL_SOURCES = ("eurostat_demography", "ilostat", "world_bank_wdi")
INTERNATIONAL_START = "2018"
SURVEY_START = "2020-01"
HOUSING_SOURCES = ("dgfip_dvf", "dgfip_rei")
HOUSING_NATIONAL = ("FR", "FRANCE-DVF")
HOUSING_DETAIL_PERIOD = "2025"
SECTOR_SOURCES = ("eurostat_sector_value_added", "eurostat_car_value_added", "eurostat_car_employment")
SECTOR_BASE_YEAR = "1995"
SECTOR_START = "2015"
CAR_INDEX_START = "2023-01"
SELECTION_RULES = [
    "All rows are kept for redistributable sources unless a rule below applies.",
    f"ssmsi_regional_2025: all categories and years, geographies {', '.join(SAFETY_GEOGRAPHIES)} only.",
    f"insee_camme: months from {SURVEY_START}.",
    f"{', '.join(INTERNATIONAL_SOURCES)}: years from {INTERNATIONAL_START}, countries "
    f"{', '.join(INTERNATIONAL_COUNTRIES)} where the source covers them.",
    "eurostat_demography: GB excluded because Eurostat restricts commercial reuse of data for "
    "countries outside the EU, EFTA and candidate countries.",
    f"{', '.join(HOUSING_SOURCES)}: France ({', '.join(HOUSING_NATIONAL)}) for every year; regions and "
    f"departments for {HOUSING_DETAIL_PERIOD} only. No finer geography is ever kept.",
    f"{', '.join(SECTOR_SOURCES)}: base year {SECTOR_BASE_YEAR} and years from {SECTOR_START}.",
    f"eurostat_car_production_index: months from {CAR_INDEX_START}.",
]


def select_demo_rows(gold: pd.DataFrame) -> pd.DataFrame:
    """Return the sample using source, geography and period only, never values."""
    source, geography, period = gold["source_id"], gold["geography_id"], gold["period"]
    keep = source.isin(REDISTRIBUTABLE)
    keep &= ~source.eq("ssmsi_regional_2025") | geography.isin(SAFETY_GEOGRAPHIES)
    keep &= ~source.eq("insee_camme") | period.ge(SURVEY_START)
    keep &= ~source.isin(INTERNATIONAL_SOURCES) | (
        geography.isin(INTERNATIONAL_COUNTRIES) & period.ge(INTERNATIONAL_START)
    )
    detail = geography.str.match(r"(DEP|REG)-(?:[0-9]{2,3}|2[AB])$") & period.eq(HOUSING_DETAIL_PERIOD)
    keep &= ~source.isin(HOUSING_SOURCES) | geography.isin(HOUSING_NATIONAL) | detail
    keep &= ~source.isin(SECTOR_SOURCES) | period.eq(SECTOR_BASE_YEAR) | period.ge(SECTOR_START)
    keep &= ~source.eq("eurostat_car_production_index") | period.ge(CAR_INDEX_START)
    return gold[keep]


def build_demo_fixture(gold_dir: Path, output_dir: Path) -> dict:
    """Write the sample and its manifest, and return the manifest."""
    if output_dir.resolve() == gold_dir.resolve():
        raise ValueError("The demo output must differ from the Gold input directory.")
    gold = pd.read_csv(gold_dir / "indicators.csv", dtype=str, keep_default_na=False)
    parent = json.loads((gold_dir / "manifest.json").read_text(encoding="utf-8"))
    sample = select_demo_rows(gold)
    typed = sample.copy()
    for column in ("value", "value_lower", "value_upper", "count", "denominator_value"):
        typed[column] = pd.to_numeric(typed[column], errors="coerce")
    validate_observations(typed)
    validate_international_observations(typed)

    content = sample.to_csv(index=False, lineterminator="\n").encode("utf-8")
    digest = hashlib.sha256(content).hexdigest()
    present = set(gold["source_id"])
    manifest = {
        "demo": True,
        "dataset_version": digest[:16],
        "parent_dataset_version": parent["dataset_version"],
        "built_at": parent["built_at"],
        "schema": parent["schema"],
        "rows": len(sample),
        "indicators": int(sample["indicator_id"].nunique()),
        "sha256": digest,
        "modification_notice": "Subset of normalized public data; values and provenance columns are unchanged "
                               "from the parent Gold table. Publishers do not endorse this extract.",
        "selection_rules": SELECTION_RULES,
        "sources": {key: REDISTRIBUTABLE[key] for key in sorted(set(sample["source_id"]))},
        "excluded_sources": {key: EXCLUDED.get(key, NOT_REVIEWED) for key in sorted(present - set(REDISTRIBUTABLE))},
        "missing_from_parent": sorted(set(REDISTRIBUTABLE) - present),
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "indicators.csv").write_bytes(content)
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold-dir", type=Path, default=Path("data/gold"))
    parser.add_argument("--output-dir", type=Path, default=Path("demo/gold"))
    args = parser.parse_args()
    try:
        manifest = build_demo_fixture(args.gold_dir, args.output_dir)
    except (OSError, KeyError, ValueError) as error:
        print(f"Unable to build the demo sample: {error}")
        return 1
    print(f"Demo sample {manifest['dataset_version']}: {manifest['rows']:,} rows in {args.output_dir}")
    print("Excluded sources: " + ", ".join(manifest["excluded_sources"]))
    print("Absent from the Gold input: " + (", ".join(manifest["missing_from_parent"]) or "none"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
