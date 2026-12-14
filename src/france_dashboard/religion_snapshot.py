"""Curated national TeO2 affiliation figures, separate from source availability."""

from __future__ import annotations

import pandas as pd


SOURCE_URL = "https://www.insee.fr/fr/statistiques/6793308"
WORKBOOK_URL = "https://www.insee.fr/fr/statistiques/fichier/6793308/IMMFRA23-D2.xlsx"
LICENSE_URL = "https://www.insee.fr/fr/information/2008466"
ONS_SOURCE_URL = "https://www.ons.gov.uk/peoplepopulationandcommunity/culturalidentity/religion/bulletins/religionenglandandwales/census2021"
ONS_DATASET_URL = "https://api.beta.ons.gov.uk/v1/datasets/TS030/editions/2021/versions/3"
ONS_CSV_URL = "https://download.ons.gov.uk/downloads/datasets/TS030/editions/2021/versions/3.csv"
PEW_SOURCE_URL = "https://www.pewresearch.org/religion/2024/06/17/religion-and-spirituality-in-east-asian-societies/"
PEW_FACTS_URL = "https://www.pewresearch.org/religion/2024/06/17/6-facts-about-religion-and-spirituality-in-east-asian-societies/"
PEW_TRANSLATION_DISCLAIMER = "Pew Research Center has published the original content in English but has not reviewed or approved this translation."
PEW_METHOD = "Adult probability sample; interviews by telephone; weighted to demographic benchmarks"
ONS_CATEGORIES = (
    ("Christian", 46.2),
    ("Sans religion", 37.2),
    ("Muslim", 6.5),
    ("Hindu", 1.7),
)
UNIVERSE = "France métropolitaine, 18–59 ans vivant en logement ordinaire"

# Figure 2, sheet 2, row 46 (Ensemble). These are published rounded
# percentages, not a calculation from respondent-level data.
_CATEGORIES = (
    ("Sans religion", 51),
    ("Catholiques", 29),
    ("Autres chrétiens", 9),
    ("Musulmans", 10),
)


def pew_no_religion_rows() -> pd.DataFrame:
    """Return a small excerpt of Pew's published 2023 adult survey findings."""
    observations = (("Taïwan", 27), ("Japon", 42), ("Corée du Sud", 52))
    return pd.DataFrame([
        {
            "geography": country,
            "construct": "Affiliation déclarée — sans religion",
            "category": "Sans religion",
            "value": value,
            "unit": "% des adultes (valeur publiée arrondie)",
            "reference_period": "2023-06/2023-09",
            "universe": "Adultes interrogés dans chaque société; population adulte visée par pondération",
            "denominator": "Base de répondants à la question, détails nationaux non fournis dans la synthèse citée",
            "missingness": "Non détaillée dans la synthèse citée",
            "sample_size": "Effectif par pays non indiqué dans la synthèse citée; enquête totale n=10 390 pour cinq sociétés",
            "uncertainty": "Marge d'erreur propre au pays non fournie dans la synthèse citée",
            "method": PEW_METHOD,
            "source": "Pew Research Center, Religion and Spirituality in East Asian Societies (2024), synthèse publiée",
            "source_url": PEW_SOURCE_URL,
            "summary_url": PEW_FACTS_URL,
            "license": "Conditions d'utilisation Pew; extrait de quelques résultats publiés, attribution requise",
            "attribution": "Evans et al., ‘Religion and Spirituality in East Asian Societies,’ Pew Research Center, June 17, 2024",
            "translation_disclaimer": PEW_TRANSLATION_DISCLAIMER,
            "publication_date": "2024-06-17",
        }
        for country, value in observations
    ])


def ons_religion_rows() -> pd.DataFrame:
    """Return selected ONS national estimates, with the all-resident denominator."""
    return pd.DataFrame([
        {
            "geography": "Angleterre et pays de Galles",
            "construct": "Affiliation déclarée",
            "category": category,
            "value": value,
            "unit": "% de tous les résidents habituels (publié)",
            "reference_period": "2021-03-21",
            "universe": "Tous les résidents habituels d'Angleterre et du pays de Galles, tous âges",
            "denominator": "Population totale, y compris les personnes n'ayant pas répondu à la question",
            "missingness": "94,0 % ont répondu à la question; non-réponses incluses dans le dénominateur",
            "sample_size": "Recensement; effectif des répondants indiqué dans la publication, pas de base spécifique par catégorie ici",
            "uncertainty": "Estimation censitaire; perturbations/confidentialité décrites dans la documentation ONS",
            "source": "Office for National Statistics, Census 2021, Religion, main points and figure 1",
            "source_url": ONS_SOURCE_URL,
            "dataset_url": ONS_DATASET_URL,
            "download_url": ONS_CSV_URL,
            "license": "Open Government Licence v3.0, sauf mention contraire",
            "license_attribution": "Contains public sector information licensed under the Open Government Licence v3.0.",
            "publication_date": "2022-11-29",
        }
        for category, value in ONS_CATEGORIES
    ])


def teo2_affiliation_rows() -> pd.DataFrame:
    """Return the four selected published categories with provenance for export."""
    return pd.DataFrame([
        {
            "geography": "France métropolitaine",
            "construct": "Affiliation déclarée",
            "category": category,
            "value": value,
            "unit": "% (arrondi publié)",
            "reference_period": "2019–2020",
            "universe": UNIVERSE,
            "denominator": "Population du champ de l'enquête TeO2; base de la figure non publiée",
            "missingness": "1 % n'ont pas souhaité répondre à la question (article Insee)",
            "sample_size": "Non publié pour la ligne Ensemble de la figure 2",
            "uncertainty": "Non publiée pour la ligne Ensemble de la figure 2",
            "source": "Ined–Insee, TeO2, figure 2, ligne Ensemble, classeur IMMFRA23-D2.xlsx",
            "source_url": SOURCE_URL,
            "workbook_url": WORKBOOK_URL,
            "license": "Licence Ouverte 2.0 (Insee, sauf mention contraire)",
            "license_url": LICENSE_URL,
            "publication_date": "2023-03-30",
        }
        for category, value in _CATEGORIES
    ])


RELIGION_SNAPSHOT_COLUMNS = (
    "source_id", "geography", "construct", "category", "value", "unit",
    "reference_period", "universe", "denominator", "weighting", "sample_size",
    "uncertainty", "missingness", "source", "source_url", "license",
    "attribution", "source_maturity",
)


def religion_snapshot_observations() -> pd.DataFrame:
    """Return the cited published observations under one explicit local schema.

    This is a curated static snapshot, not a Bronze/Silver/Gold pipeline input.
    Missing source precision stays represented as explanatory text, not an estimate.
    """
    frames = (
        ("ined_insee_teo2", teo2_affiliation_rows()),
        ("ons_census_2021", ons_religion_rows()),
        ("pew_east_asia_2023", pew_no_religion_rows()),
    )
    rows: list[dict[str, object]] = []
    for source_id, frame in frames:
        for record in frame.to_dict(orient="records"):
            source = str(record["source"])
            if source_id == "ined_insee_teo2":
                weighting = "Pondération de l'estimation non détaillée pour cette ligne publiée"
                license_text = str(record["license"])
                attribution = "Ined–Insee; Source : Insee; publication du 30/03/2023"
            elif source_id == "ons_census_2021":
                weighting = "Recensement; pondération d'enquête non applicable"
                license_text = str(record["license"])
                attribution = str(record["license_attribution"])
            else:
                weighting = PEW_METHOD
                license_text = str(record["license"])
                attribution = str(record["attribution"])
            rows.append({
                "source_id": source_id,
                "geography": record["geography"],
                "construct": record["construct"],
                "category": record["category"],
                "value": record["value"],
                "unit": record["unit"],
                "reference_period": record["reference_period"],
                "universe": record["universe"],
                "denominator": record["denominator"],
                "weighting": weighting,
                "sample_size": record["sample_size"],
                "uncertainty": record["uncertainty"],
                "missingness": record["missingness"],
                "source": source,
                "source_url": record["source_url"],
                "license": license_text,
                "attribution": attribution,
                "source_maturity": "curated_published_snapshot",
            })
    observations = pd.DataFrame(rows, columns=RELIGION_SNAPSHOT_COLUMNS)
    validate_religion_snapshot_observations(observations)
    return observations


def validate_religion_snapshot_observations(observations: pd.DataFrame) -> None:
    """Reject malformed or untraceable rows in the curated snapshot contract."""
    if tuple(observations.columns) != RELIGION_SNAPSHOT_COLUMNS:
        raise ValueError("Religion snapshot columns do not match the approved contract")
    if observations.empty:
        raise ValueError("Religion snapshot must contain published observations")
    required_text = [column for column in RELIGION_SNAPSHOT_COLUMNS if column != "value"]
    if observations[required_text].isna().any().any():
        raise ValueError("Religion snapshot is missing required provenance fields")
    if observations[required_text].astype(str).apply(lambda column: column.str.strip().eq("")).any().any():
        raise ValueError("Religion snapshot has blank provenance fields")
    approved_sources = {"ined_insee_teo2", "ons_census_2021", "pew_east_asia_2023"}
    if not observations["source_id"].isin(approved_sources).all():
        raise ValueError("Religion snapshot contains an unapproved source")
    approved_pairs = {
        "ined_insee_teo2": {
            ("France métropolitaine", category)
            for category, _value in _CATEGORIES
        },
        "ons_census_2021": {
            ("Angleterre et pays de Galles", category)
            for category, _value in ONS_CATEGORIES
        },
        "pew_east_asia_2023": {
            (geography, "Sans religion")
            for geography in ("Taïwan", "Japon", "Corée du Sud")
        },
    }
    for row in observations.itertuples(index=False):
        if (row.geography, row.category) not in approved_pairs[row.source_id]:
            raise ValueError("Religion snapshot has an unapproved source/geography/category combination")
    values = pd.to_numeric(observations["value"], errors="coerce")
    if values.isna().any() or not values.between(0, 100).all():
        raise ValueError("Religion snapshot percentage must be finite and between 0 and 100")
    if not observations["source_maturity"].eq("curated_published_snapshot").all():
        raise ValueError("Religion snapshot maturity must remain explicitly curated and static")
    keys = ["source_id", "geography", "construct", "category", "reference_period"]
    if observations.duplicated(keys).any():
        raise ValueError("Religion snapshot contains duplicate source observations")
