"""Source-transparent religion indicator availability contracts."""

# The contract keeps all provenance and universe fields together by design.
# pylint: disable=too-many-instance-attributes

from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd


@dataclass(frozen=True)
class ReligionAvailability:
    """Describe whether a country/construct is approved for publication."""

    country_code: str
    country_name: str
    construct: str
    source_id: str
    source_label: str
    reference_period: str
    universe: str
    availability_status: str
    decision: str
    limitation: str


COUNTRIES = (
    ("FR", "France"),
    ("DE", "Allemagne"),
    ("BE", "Belgique"),
    ("DK", "Danemark"),
    ("ES", "Espagne"),
    ("IT", "Italie"),
    ("NL", "Pays-Bas"),
    ("PL", "Pologne"),
    ("SE", "Suède"),
    ("CH", "Suisse"),
    ("GB", "Royaume-Uni"),
    ("TW", "Taïwan"),
    ("JP", "Japon"),
    ("KR", "Corée du Sud"),
)

EUROPEAN_CODES = {code for code, _name in COUNTRIES if code not in {"TW", "JP", "KR"}}


def build_religion_availability() -> pd.DataFrame:
    """Return the approved country/construct availability matrix.

    Curated published snapshots are represented explicitly alongside sources
    still under review. Unavailable states prevent substitutions based on
    incompatible administrative counts or inference from origin.
    """
    rows: list[ReligionAvailability] = []
    for code, name in COUNTRIES:
        if code == "FR":
            rows.extend([
                ReligionAvailability(
                    code, name, "Affiliation déclarée", "ess9_round9",
                    "European Social Survey — Round 9, édition 3.3", "2018/19",
                    "Résidents de 15 ans ou plus en ménages privés",
                    "indisponible", "conditionnel",
                    "La couverture finale, les codes, les bases valides et les droits de réutilisation doivent être vérifiés dans les métadonnées ESS9.",
                ),
                ReligionAvailability(
                    code, name, "Contexte France (TeO2)", "ined_insee_teo2",
                    "Ined-Insee — TeO2", "2019-2020",
                    "Personnes de 18 à 59 ans en France métropolitaine, logement ordinaire",
                    "publié", "accepté comme contexte publié",
                    "Instantané numérique TeO2 publié pour la France métropolitaine, 18–59 ans; ce n'est ni un recensement ni un dénominateur pour toute la population française.",
                ),
            ])
        elif code in EUROPEAN_CODES and code != "GB":
            rows.append(
                ReligionAvailability(
                    code, name, "Affiliation déclarée", "ess9_round9",
                    "European Social Survey — Round 9, édition 3.3", "2018/19",
                    "Résidents de 15 ans ou plus en ménages privés",
                    "indisponible", "conditionnel",
                    "La couverture finale, les codes, les bases valides et les droits de réutilisation doivent être vérifiés dans les métadonnées ESS9.",
                )
            )
        elif code == "GB":
            rows.extend([
                ReligionAvailability(
                    "GB-EW", "Angleterre et pays de Galles", "Affiliation déclarée", "ons_census_2021",
                    "Office for National Statistics — Census 2021", "2021-03-21",
                    "Résidents habituels de tous âges en Angleterre et au pays de Galles",
                    "publié", "accepté comme instantané censitaire publié",
                    "Quatre catégories sélectionnées, pas la distribution complète; dénominateur incluant les non-répondants. Ne représente pas tout le Royaume-Uni.",
                ),
                ReligionAvailability(
                    code, name, "Affiliation déclarée", "ess9_round9",
                    "European Social Survey — Round 9, édition 3.3", "2018/19",
                    "Résidents de 15 ans ou plus en ménages privés",
                    "indisponible", "conditionnel",
                    "La couverture finale, les codes, les bases valides et les droits de réutilisation doivent être vérifiés dans les métadonnées ESS9.",
                ),
            ])
        elif code == "TW":
            rows.extend([
                ReligionAvailability(
                    code, name, "Affiliation déclarée", "pew_east_asia_2023",
                    "Pew Research Center — enquête 2023", "2023-06/2023-09",
                    "Adultes interrogés à Taïwan; base et détails nationaux non fournis dans la synthèse",
                    "publié", "accepté comme extrait publié",
                    "Part publiée 27 %; effectif par pays, base de question et marge d'incertitude indisponibles dans la synthèse citée.",
                ),
                ReligionAvailability(
                    code, name, "Infrastructures enregistrées", "taiwan_moi_temples",
                    "Ministère de l'Intérieur — temples enregistrés", "instant administratif",
                    "Entités enregistrées dans le fichier administratif",
                    "contexte", "accepté séparément",
                    "Un temple n'est pas une personne croyante; les coordonnées et champs personnels sont exclus.",
                ),
                ReligionAvailability(
                    code, name, "Affiliation individuelle", "issp_tscs_religion",
                    "ISSP Religion / Taiwan Social Change Survey", "à vérifier",
                    "Univers spécifique au fichier d'enquête",
                    "indisponible", "conditionnel",
                    "La couverture, les pondérations et les droits de publication des agrégats restent à vérifier.",
                ),
            ])
        elif code == "JP":
            rows.extend([
                ReligionAvailability(
                    code, name, "Affiliation déclarée", "pew_east_asia_2023",
                    "Pew Research Center — enquête 2023", "2023-06/2023-09",
                    "Adultes interrogés au Japon; base et détails nationaux non fournis dans la synthèse",
                    "publié", "accepté comme extrait publié",
                    "Part publiée 42 %; effectif par pays, base de question et marge d'incertitude indisponibles dans la synthèse citée.",
                ),
                ReligionAvailability(
                    code, name, "Infrastructures religieuses", "japan_aca_religious_statistics",
                    "Agency for Cultural Affairs / e-Stat", "annuel",
                    "Organisations, personnes morales et lieux déclarés",
                    "contexte", "accepté séparément",
                    "Les adhérents déclarés se chevauchent et ne doivent pas être rapportés à la population.",
                ),
                ReligionAvailability(
                    code, name, "Affiliation individuelle", "issp_religion_japan",
                    "ISSP Religion", "à vérifier",
                    "Univers spécifique au fichier d'enquête",
                    "indisponible", "conditionnel",
                    "La présence du Japon et les conditions de réutilisation doivent être vérifiées dans le fichier source.",
                ),
            ])
        else:
            rows.extend([
                ReligionAvailability(
                    code, name, "Affiliation déclarée", "pew_east_asia_2023",
                    "Pew Research Center — enquête 2023", "2023-06/2023-09",
                    "Adultes interrogés en Corée du Sud; base et détails nationaux non fournis dans la synthèse",
                    "publié", "accepté comme extrait publié",
                    "Part publiée 52 %; effectif par pays, base de question et marge d'incertitude indisponibles dans la synthèse citée.",
                ),
                ReligionAvailability(
                    code, name, "Affiliation déclarée", "kosis_dt_1pm1502",
                    "KOSTAT / KOSIS — DT_1PM1502", "2015",
                    "Nationaux coréens dans le périmètre du tableau; échantillon de 20 % du recensement",
                    "contexte", "accepté séparément",
                    "Snapshot daté; ce tableau ne couvre pas automatiquement toute la population résidente et n'est pas une mesure actuelle.",
                ),
            ])
    return pd.DataFrame(asdict(row) for row in rows)


def religion_rows(data: pd.DataFrame | None = None) -> pd.DataFrame:
    """Return the contract rows, independent of optional Gold data."""
    del data
    return build_religion_availability()


def available_religion_rows(data: pd.DataFrame | None = None) -> pd.DataFrame:
    """Return only rows with a publishable numeric observation, if any."""
    rows = religion_rows(data)
    if data is None or data.empty or "value" not in data:
        return rows.iloc[0:0].copy()
    return data[data.get("indicator_id", pd.Series(dtype=str)).astype(str).str.startswith("religion_")].copy()
