"""Indicator and source metadata shown with dashboard charts."""

INDICATORS = {
    "public_debt_gdp": {
        "label": "Dette publique / PIB",
        "area": "Économie",
        "unit": "% du PIB",
        "description": (
            "Dette publique brute consolidée des administrations publiques "
            "en fin d’année, rapportée au PIB nominal."
        ),
        "source_id": "eurostat_gov_debt",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/gov_10dd_edpt1/default/table?lang=fr",
        "note": "Dette en stock rapportée au PIB annuel; ce n’est pas le déficit annuel.",
    },
    "real_gdp_per_capita": {
        "label": "PIB réel par habitant",
        "area": "Économie",
        "unit": "€ par habitant (volumes chaînés 2020)",
        "description": "PIB par habitant en volumes chaînés, référence 2020.",
        "source_id": "eurostat_gdp_per_capita",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/nama_10_pc/default/table?lang=fr",
        "note": "Mesure d’activité moyenne par habitant; elle ne décrit pas sa répartition.",
    },
    "unemployment_rate": {
        "label": "Taux de chômage (15–74 ans)",
        "area": "Économie",
        "unit": "% de la population active",
        "description": "Chômeurs de 15 à 74 ans rapportés à la population active de ce groupe.",
        "source_id": "eurostat_unemployment",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/une_rt_a/default/table?lang=fr",
        "note": "Définition BIT issue de l’enquête sur les forces de travail.",
    },
    "employment_rate": {
        "label": "Taux d’emploi (20–64 ans)",
        "area": "Économie",
        "unit": "% de la population de 20 à 64 ans",
        "description": "Part des personnes employées parmi la population âgée de 20 à 64 ans.",
        "source_id": "eurostat_employment_rate",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/lfsi_emp_a/default/table?lang=fr",
        "note": "Enquête européenne sur les forces de travail, personnes de 20 à 64 ans; les ruptures et définitions suivent les indicateurs Eurostat.",
    },
    "immigrant_population_share": {
        "label": "Part de la population immigrée",
        "area": "Population et immigration",
        "unit": "% de la population",
        "description": "Part de la population résidente définie comme immigrée par l’Insee.",
        "source_id": "insee_immigrant_population_2026",
        "source_url": "https://www.insee.fr/fr/statistiques/3633212",
        "note": "L’Insee signale une rupture de série en 2024; la valeur 2024 est provisoire. Le champ géographique historique évolue avant 2014.",
        "max_gap_years": 10,
    },
    "immigrant_population_count": {
        "label": "Population immigrée",
        "area": "Population et immigration",
        "unit": "millions de personnes",
        "description": "Personnes nées à l’étranger avec une nationalité étrangère à la naissance, qu’elles aient ou non acquis la nationalité française depuis.",
        "source_id": "insee_immigrant_population_2026",
        "source_url": "https://www.insee.fr/fr/statistiques/3633212",
        "note": "L’Insee signale une rupture de série en 2024; la valeur 2024 est provisoire. Le champ géographique historique évolue avant 2014.",
        "max_gap_years": 10,
    },
    "foreign_population_share": {
        "label": "Part de la population étrangère",
        "area": "Population et immigration",
        "unit": "% de la population",
        "description": "Part des personnes résidentes qui ne possèdent pas la nationalité française.",
        "source_id": "insee_immigrant_population_2026",
        "source_url": "https://www.insee.fr/fr/statistiques/3633212",
        "note": "Étranger et immigré sont des catégories différentes; l’Insee signale une rupture de série en 2024, une valeur provisoire en 2024 et un champ géographique historique évolutif.",
        "max_gap_years": 10,
    },
    "foreign_population_count": {
        "label": "Population étrangère",
        "area": "Population et immigration",
        "unit": "millions de personnes",
        "description": "Personnes résidentes qui ne possèdent pas la nationalité française; cette population inclut des personnes nées en France.",
        "source_id": "insee_immigrant_population_2026",
        "source_url": "https://www.insee.fr/fr/statistiques/3633212",
        "note": "Étranger et immigré sont des catégories différentes; l’Insee signale une rupture de série en 2024, une valeur provisoire en 2024 et un champ géographique historique évolutif.",
        "max_gap_years": 10,
    },
    "first_residence_titles": {
        "label": "Premiers titres de séjour délivrés",
        "area": "Population et immigration",
        "unit": "titres délivrés dans l’année",
        "description": (
            "Premiers titres délivrés aux ressortissants de pays hors UE-27, EEE et Suisse; "
            "les Britanniques sont exclus de la série publiée."
        ),
        "source_id": "interior_first_titles_2023",
        "source_url": "https://www.data.gouv.fr/datasets/titres-de-sejour-publication-du-27-juin-2024",
        "note": "Un flux administratif de titres; ce n’est pas le nombre total d’immigrés ni le solde migratoire.",
    },
    "valid_residence_titles": {
        "label": "Titres et documents de séjour valides",
        "area": "Population et immigration",
        "unit": "titres valides au 31 décembre",
        "description": "Stock annuel de titres et documents de séjour valides, hors Britanniques.",
        "source_id": "interior_valid_titles_2023",
        "source_url": "https://www.data.gouv.fr/datasets/titres-de-sejour-publication-du-27-juin-2024",
        "note": "Un stock de documents administratifs; il ne mesure pas toute la population immigrée.",
    },
    "recorded_safety": {
        "label": "Délinquance enregistrée",
        "area": "Sécurité",
        "unit": "pour 1 000 habitants ou logements",
        "description": (
            "Indicateurs annuels enregistrés par la police et la gendarmerie, "
            "par région du lieu de commission."
        ),
        "source_id": "ssmsi_regional_2025",
        "source_url": "https://www.data.gouv.fr/datasets/bases-statistiques-communale-departementale-et-regionale-de-la-delinquance-enregistree-par-la-police-et-la-gendarmerie-nationales",
        "note": (
            "Les unités de compte varient selon l’indicateur (victime, infraction, véhicule ou personne mise en cause). "
            "Les faits enregistrés ne couvrent pas toute la délinquance."
        ),
    },
}

INDICATOR_ORDER_BY_AREA = {
    "Économie": ["real_gdp_per_capita", "employment_rate", "unemployment_rate", "public_debt_gdp"],
    "Population et immigration": [
        "immigrant_population_share", "foreign_population_share",
        "first_residence_titles", "valid_residence_titles",
    ],
}

REGIONS = {
    "01": "Guadeloupe",
    "02": "Martinique",
    "03": "Guyane",
    "04": "La Réunion",
    "06": "Mayotte",
    "11": "Île-de-France",
    "24": "Centre-Val de Loire",
    "27": "Bourgogne-Franche-Comté",
    "28": "Normandie",
    "32": "Hauts-de-France",
    "44": "Grand Est",
    "52": "Pays de la Loire",
    "53": "Bretagne",
    "75": "Nouvelle-Aquitaine",
    "76": "Occitanie",
    "84": "Auvergne-Rhône-Alpes",
    "93": "Provence-Alpes-Côte d’Azur",
    "94": "Corse",
}
