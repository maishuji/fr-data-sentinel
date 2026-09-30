"""Reviewed public-data availability for migration and crime dimensions.

This module intentionally describes the public statistical surface, not the
existence of underlying administrative records.  A ``not_identified`` value
means that no official public output was located in the reviewed source set;
it is not evidence that the field is never collected.
"""

from __future__ import annotations

import pandas as pd

from .countries import COUNTRIES, COUNTRY_GROUPS


AVAILABILITY_REVIEWED_AT = "30 septembre 2026"

AVAILABILITY_STATUSES = {
    "public": {
        "label": "Publié",
        "description": "Tableau, série ou étude officielle publiquement accessible.",
        "color": "#2f7d68",
        "background": "#e8f4ef",
    },
    "public_limited": {
        "label": "Publié, limité",
        "description": "Publié, mais périodique, agrégé ou défini par un proxy.",
        "color": "#8a5a00",
        "background": "#fff4dc",
    },
    "proxy_only": {
        "label": "Proxy seulement",
        "description": "La nationalité ou une autre variable proche est disponible, pas la génération.",
        "color": "#8a5a00",
        "background": "#fff4dc",
    },
    "restricted": {
        "label": "Accès encadré",
        "description": "Des fichiers ou appariements peuvent exister sous accès sécurisé, sans tableau public courant.",
        "color": "#6b5b95",
        "background": "#f1edf8",
    },
    "not_identified": {
        "label": "Non identifié publiquement",
        "description": "Aucun output officiel public identifié dans la revue actuelle.",
        "color": "#9a3f3f",
        "background": "#fbecec",
    },
}

AVAILABILITY_DIMENSIONS = {
    "first_generation": {
        "label": "1re génération / né à l’étranger",
        "short_label": "Né à l’étranger",
        "description": "Population née à l’étranger, ou catégorie statistique équivalente.",
    },
    "second_generation": {
        "label": "2e génération / parents nés à l’étranger",
        "short_label": "2e génération",
        "description": "Personnes nées dans le pays avec un ou plusieurs parents nés à l’étranger, ou catégorie nationale équivalente.",
    },
    "crime_nationality": {
        "label": "Délinquance par nationalité",
        "short_label": "Crime / nationalité",
        "description": "Personnes suspectées, mises en cause, condamnées ou victimes ventilées par nationalité.",
    },
    "crime_migration_background": {
        "label": "Délinquance par origine / génération",
        "short_label": "Crime / origine",
        "description": "Délinquance ventilée par origine, ascendance, pays de naissance des parents ou migration background.",
    },
    "individual_linkage": {
        "label": "Appariement individuel immigration × crime",
        "short_label": "Appariement",
        "description": "Possibilité documentée de relier des données individuelles de population et de justice, sous conditions.",
    },
}

AVAILABILITY_SOURCES = {
    "eurostat_migrant_integration": {
        "label": "Eurostat — migrant integration",
        "url": "https://ec.europa.eu/eurostat/web/migration-asylum/migrant-integration/methodology",
        "note": "Les variables de pays de naissance des parents existent dans les sources harmonisées, mais la fréquence, le champ et la précision varient selon le dispositif.",
    },
    "insee_population": {
        "label": "Insee — lieu de naissance et nationalité",
        "url": "https://www.insee.fr/fr/statistiques/2865118",
        "note": "La série française documente les personnes immigrées et étrangères; Insee signale une rupture de série en 2024.",
    },
    "insee_second_generation": {
        "label": "Insee — descendants d’immigrés",
        "url": "https://www.insee.fr/fr/statistiques/6793230?sommaire=6793391",
        "note": "Les descendants sont mesurés par enquête; ce n’est pas une ventilation annuelle de la délinquance.",
    },
    "ssmsi_nationality": {
        "label": "SSMSI — caractéristiques par nationalité",
        "url": "https://www.data.gouv.fr/datasets/principales-caracteristiques-des-victimes-enregistrees-et-des-mis-en-cause-pour-des-infractions-elucidees-par-la-police-et-la-gendarmerie-nationales",
        "note": "La publication française distingue notamment nationalité française/étrangère; elle ne donne pas la génération au sens des parents nés à l’étranger.",
    },
    "bka_nationality": {
        "label": "BKA — PKS par nationalité",
        "url": "https://www.bka.de/DE/AktuelleInformationen/StatistikenLagebilder/PolizeilicheKriminalstatistik/PKS2024/PKSTabellen/BundTVNationalitaet/bundTVNationalitaet.html",
        "note": "La table publique consultée est structurée par nationalité et statut de séjour, pas par pays de naissance des parents.",
    },
    "cbs_migration_background": {
        "label": "CBS — suspects par migration background",
        "url": "https://www.cbs.nl/nl-nl/cijfers/detail/81947NED",
        "note": "CBS publie des tables de suspects par migration background, sexe, âge et groupe d’infraction.",
    },
    "cbs_population": {
        "label": "CBS — population et migration background",
        "url": "https://www.cbs.nl/en-gb/figures/detail/85469ENG",
        "note": "La statistique néerlandaise documente le lieu de naissance et le migration background; les concepts ont été révisés.",
    },
    "bra_background": {
        "label": "Brå — registered offending by background",
        "url": "https://bra.se/english/publications/archive/2021-08-25-registered-offending-among-persons-of-native-and-non-native-background",
        "note": "Étude officielle descriptive par groupes de naissance et de naissance des parents; ce n’est pas une série internationale harmonisée.",
    },
    "dst_population": {
        "label": "Statistics Denmark — immigrants and descendants",
        "url": "https://www.dst.dk/en/Statistik/emner/borgere/befolkning/indvandrere-og-efterkommere",
        "note": "Les registres danois publient immigrants, descendants, origine et pays d’origine.",
    },
    "dst_crime": {
        "label": "Statistics Denmark — convicted persons",
        "url": "https://www.dst.dk/en/Statistik/emner/sociale-forhold/kriminalitet/doemte-personer",
        "note": "Les statistiques de condamnations sont classées par national origin, country of origin et ancestry.",
    },
    "dst_access": {
        "label": "Statistics Denmark — access and clarity",
        "url": "https://www.dst.dk/en/Statistik/dokumentation/documentationofstatistics/convicted-persons/accessibility-and-clarity",
        "note": "Les microdonnées de personnes condamnées sont conservées comme fichiers prêts pour les usages autorisés; ce n’est pas un tableau public libre de tout appariement.",
    },
    "uk_moj_ethnicity": {
        "label": "UK Ministry of Justice — ethnicity and criminal justice",
        "url": "https://www.gov.uk/government/statistics/ethnicity-and-the-criminal-justice-system-2024",
        "note": "Le Royaume-Uni publie une ventilation par ethnicité dans la chaîne pénale; ethnicité et génération migratoire ne sont pas synonymes.",
    },
    "uk_ons_population": {
        "label": "UK ONS — migration and ethnicity",
        "url": "https://www.ons.gov.uk/peoplepopulationandcommunity/culturalidentity/ethnicity",
        "note": "Les recensements et enquêtes ONS mesurent plusieurs proxys de l’origine et de la génération, avec des définitions propres au Royaume-Uni.",
    },
}


def _entry(status: str, detail: str, *source_ids: str) -> dict[str, object]:
    if status not in AVAILABILITY_STATUSES:
        raise ValueError(f"Unknown availability status: {status}")
    return {"status": status, "detail": detail, "source_ids": tuple(source_ids)}


# This is a reviewed source inventory, not a claim that the underlying data
# cannot be collected.  The profiles deliberately include different kinds of
# publication so that the dashboard can show the gap between public output,
# proxy variables, and controlled-access linkage.
AVAILABILITY_PROFILES = {
    "FR": {
        "first_generation": _entry("public", "Insee publie annuellement les personnes immigrées et étrangères, avec une rupture de série récente.", "insee_population"),
        "second_generation": _entry("public_limited", "Insee mesure les descendants d’immigrés par enquête et par origine, mais pas comme une ventilation administrative annuelle de la délinquance.", "insee_second_generation", "eurostat_migrant_integration"),
        "crime_nationality": _entry("public", "Le SSMSI publie des personnes mises en cause et des victimes selon la nationalité, avec des cellules masquées.", "ssmsi_nationality"),
        "crime_migration_background": _entry("not_identified", "La publication publique examinée ne croise pas les faits enregistrés avec le pays de naissance des parents ou la 2e génération.", "ssmsi_nationality"),
        "individual_linkage": _entry("restricted", "Aucun appariement individuel public courant n’a été identifié dans la revue; la protection des données et le secret statistique limitent la diffusion.", "insee_second_generation", "ssmsi_nationality"),
    },
    "DE": {
        "first_generation": _entry("public", "Les statistiques européennes et nationales publient le lieu de naissance et la nationalité.", "eurostat_migrant_integration"),
        "second_generation": _entry("public_limited", "Les enquêtes harmonisées permettent d’identifier la génération, mais avec un champ et une fréquence moins directs qu’un registre de population.", "eurostat_migrant_integration"),
        "crime_nationality": _entry("public", "Le BKA publie la PKS par nationalité et motif de séjour.", "bka_nationality"),
        "crime_migration_background": _entry("not_identified", "La table PKS examinée ne fournit pas le croisement public avec le pays de naissance des parents.", "bka_nationality"),
        "individual_linkage": _entry("restricted", "Un appariement public récurrent n’a pas été identifié dans les sorties examinées.", "bka_nationality", "eurostat_migrant_integration"),
    },
    "NL": {
        "first_generation": _entry("public", "CBS publie le lieu de naissance, la nationalité et des catégories de migration background.", "cbs_population"),
        "second_generation": _entry("public", "CBS distingue la naissance de la personne et celle des parents dans ses catégories de migration background.", "cbs_population"),
        "crime_nationality": _entry("public", "CBS publie des enregistrements de suspects par nationalité et groupe d’infraction.", "cbs_migration_background"),
        "crime_migration_background": _entry("public", "CBS publie des suspects par migration background, âge, sexe et groupe d’infraction.", "cbs_migration_background"),
        "individual_linkage": _entry("restricted", "Les tableaux agrégés sont publics; l’accès aux microdonnées et aux appariements relève d’un cadre séparé.", "cbs_migration_background"),
    },
    "SE": {
        "first_generation": _entry("public", "Les statistiques de population utilisent le pays de naissance et la nationalité.", "eurostat_migrant_integration"),
        "second_generation": _entry("public", "Statistics Sweden et Brå utilisent des groupes fondés sur le pays de naissance des parents.", "bra_background", "eurostat_migrant_integration"),
        "crime_nationality": _entry("proxy_only", "Les sources examinées privilégient la classification native/non-native background plutôt qu’une série comparable par nationalité.", "bra_background"),
        "crime_migration_background": _entry("public_limited", "Brå publie des études et enquêtes officielles par background, mais pas une série annuelle harmonisée comparable à un tableau de registre.", "bra_background"),
        "individual_linkage": _entry("restricted", "L’étude Brå repose sur des données de registres; l’appariement individuel n’est pas diffusé comme tableau public courant.", "bra_background"),
    },
    "DK": {
        "first_generation": _entry("public", "Statistics Denmark publie les immigrants par origine, pays de naissance et caractéristiques démographiques.", "dst_population"),
        "second_generation": _entry("public", "Les registres distinguent explicitement immigrants, descendants et personnes d’origine danoise.", "dst_population"),
        "crime_nationality": _entry("public", "Les statistiques de condamnations comprennent la nationalité et le pays d’origine.", "dst_crime"),
        "crime_migration_background": _entry("public", "Les statistiques de condamnations comprennent l’ancestry, dont immigrant, descendant et origine danoise.", "dst_crime"),
        "individual_linkage": _entry("restricted", "Les fichiers individuels et l’accès recherche sont documentés séparément des tables publiques.", "dst_access"),
    },
    "GB": {
        "first_generation": _entry("public_limited", "Les recensements et enquêtes mesurent le pays de naissance, avec des découpages propres au Royaume-Uni.", "uk_ons_population"),
        "second_generation": _entry("public_limited", "Les catégories d’ethnicité et les variables de naissance des parents sont des proxys, pas une définition unique de 2e génération.", "uk_ons_population"),
        "crime_nationality": _entry("proxy_only", "La publication pénale examinée est ventilée par ethnicité; cela ne remplace pas une ventilation par génération migratoire.", "uk_moj_ethnicity"),
        "crime_migration_background": _entry("public_limited", "Le ministère publie des résultats par ethnicité dans la justice pénale, mais le concept n’est pas harmonisé avec les catégories françaises.", "uk_moj_ethnicity"),
        "individual_linkage": _entry("restricted", "Les sorties publiques examinées ne constituent pas un appariement individuel ouvert entre génération et crime.", "uk_moj_ethnicity"),
    },
}

AVAILABILITY_COUNTRIES = tuple(AVAILABILITY_PROFILES)
AVAILABILITY_REGION_CODES = {"Europe": AVAILABILITY_COUNTRIES}



def _country_name(country_code: str) -> str:
    if country_code in COUNTRIES:
        return COUNTRIES[country_code]["display_name"]
    if country_code == "DK":
        return "Denmark"
    raise KeyError(f"Unknown availability country code: {country_code}")


def availability_country_options(region: str = "all") -> list[dict[str, str]]:
    """Return reviewed countries grouped by the existing country registry."""
    if region == "all":
        codes = AVAILABILITY_COUNTRIES
    else:
        group_codes = AVAILABILITY_REGION_CODES.get(region, COUNTRY_GROUPS.get(region, ()))
        codes = tuple(code for code in AVAILABILITY_COUNTRIES if code in group_codes)
    return [{"label": _country_name(code), "value": code} for code in codes]


def default_availability_country_codes(region: str = "all") -> list[str]:
    """Select all reviewed countries in the requested region."""
    return [option["value"] for option in availability_country_options(region)]


def availability_dimension_options() -> list[dict[str, str]]:
    """Return the dimension selector in a stable order."""
    return [
        {"label": definition["label"], "value": dimension_id}
        for dimension_id, definition in AVAILABILITY_DIMENSIONS.items()
    ]


def availability_rows(
    country_codes: list[str] | tuple[str, ...] | None = None,
    dimension_id: str | None = None,
) -> pd.DataFrame:
    """Flatten the reviewed availability contract for tables and downloads."""
    selected = tuple(country_codes) if country_codes else AVAILABILITY_COUNTRIES
    unknown = set(selected) - set(AVAILABILITY_COUNTRIES)
    if unknown:
        raise KeyError(f"Unknown availability country codes: {sorted(unknown)}")
    dimensions = (dimension_id,) if dimension_id else tuple(AVAILABILITY_DIMENSIONS)
    unknown_dimensions = set(dimensions) - set(AVAILABILITY_DIMENSIONS)
    if unknown_dimensions:
        raise KeyError(f"Unknown availability dimensions: {sorted(unknown_dimensions)}")

    records = []
    for country_code in AVAILABILITY_COUNTRIES:
        if country_code not in selected:
            continue
        for current_dimension in dimensions:
            entry = AVAILABILITY_PROFILES[country_code][current_dimension]
            source_ids = entry["source_ids"]
            source_labels = [AVAILABILITY_SOURCES[source_id]["label"] for source_id in source_ids]
            source_urls = [AVAILABILITY_SOURCES[source_id]["url"] for source_id in source_ids]
            records.append(
                {
                    "country_code": country_code,
                    "country_name": _country_name(country_code),
                    "dimension_id": current_dimension,
                    "dimension_label": AVAILABILITY_DIMENSIONS[current_dimension]["label"],
                    "status": entry["status"],
                    "status_label": AVAILABILITY_STATUSES[entry["status"]]["label"],
                    "detail": entry["detail"],
                    "source_ids": ";".join(source_ids),
                    "source_labels": "; ".join(source_labels),
                    "source_urls": ";".join(source_urls),
                }
            )
    return pd.DataFrame(records)


def availability_status_counts(country_codes: list[str] | tuple[str, ...] | None = None) -> pd.DataFrame:
    """Return one stacked-bar record per country and status."""
    rows = availability_rows(country_codes)
    return (
        rows.groupby(["country_code", "country_name", "status", "status_label"], as_index=False)
        .size()
        .rename(columns={"size": "count"})
    )
