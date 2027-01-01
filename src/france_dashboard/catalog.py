"""Indicator and source metadata shown with dashboard charts."""

from .international import ADDICTION_INDICATORS, INTERNATIONAL_SOURCES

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
        "label": "Taux de chômage des 15–74 ans (% de la population active)",
        "area": "Économie",
        "unit": "% de la population active",
        "description": "Chômeurs de 15 à 74 ans rapportés à la population active de ce groupe.",
        "source_id": "eurostat_unemployment",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/une_rt_a/default/table?lang=fr",
        "note": "Définition BIT issue de l’enquête sur les forces de travail. Eurostat signale une définition différente pour la France depuis 2021, année d’entrée en vigueur des définitions opérationnelles du statut d’activité du règlement (UE) 2019/1700; la comparaison entre 2020 et 2021 demande de la prudence.",
    },
    "employment_rate": {
        "label": "Taux d’emploi (20–64 ans)",
        "area": "Économie",
        "unit": "% de la population de 20 à 64 ans",
        "description": "Part des personnes employées parmi la population âgée de 20 à 64 ans.",
        "source_id": "eurostat_employment_rate",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/lfsi_emp_a/default/table?lang=fr",
        "note": "Enquête européenne sur les forces de travail, personnes de 20 à 64 ans; les ruptures et définitions suivent les indicateurs Eurostat. Eurostat signale une définition différente pour la France depuis 2021, année d’entrée en vigueur des définitions opérationnelles du statut d’activité du règlement (UE) 2019/1700; la comparaison entre 2020 et 2021 demande de la prudence.",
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
            "Premiers titres délivrés aux ressortissants couverts par la publication du ministère; "
            "la série 2024 exclut les Britanniques et la publication 2025 les inclut."
        ),
        "source_id": "interior_first_titles_2023",
        "source_url": "https://www.data.gouv.fr/datasets/titres-de-sejour-publication-du-27-juin-2024",
        "note": "Un flux administratif de titres; ce n’est pas le nombre total d’immigrés ni le solde migratoire.",
    },
    "valid_residence_titles": {
        "label": "Titres et documents de séjour valides",
        "area": "Population et immigration",
        "unit": "titres valides au 31 décembre",
        "description": "Stock annuel de titres et documents de séjour valides dans le champ de la publication du ministère.",
        "source_id": "interior_valid_titles_2023",
        "source_url": "https://www.data.gouv.fr/datasets/titres-de-sejour-publication-du-27-juin-2024",
        "note": "Un stock de documents administratifs; il ne mesure pas toute la population immigrée.",
    },
    "rsa_covered_population_share": {
        "label": "Part de la population couverte par le RSA",
        "area": "Aides sociales — RSA",
        "unit": "% de la population résidente",
        "description": (
            "Personnes couvertes par un foyer bénéficiaire du RSA au 31 décembre, "
            "rapportées à la population résidente au 1er janvier suivant."
        ),
        "source_id": "drees_rsa_national",
        "source_url": "https://data.drees.solidarites-sante.gouv.fr/explore/dataset/336_minima-sociaux-rsa-et-prime-d-activite/",
        "note": (
            "Calcul DREES/Insee : stock RSA au 31 décembre N divisé par la population "
            "Insee au 1er janvier N+1 ; il s'agit des personnes couvertes, pas seulement "
            "des allocataires."
        ),
    },
    "rsa_covered_population_count": {
        "label": "Population couverte par le RSA au 31 décembre",
        "area": "Aides sociales — RSA",
        "unit": "personnes couvertes",
        "description": (
            "Allocataires, conjoints et personnes à charge couverts par un foyer "
            "bénéficiaire du RSA au 31 décembre."
        ),
        "source_id": "drees_rsa_national",
        "source_url": "https://data.drees.solidarites-sante.gouv.fr/explore/dataset/336_minima-sociaux-rsa-et-prime-d-activite/",
        "note": (
            "Dénombrement de personnes couvertes, distinct du nombre d'allocataires "
            "et des adultes bénéficiaires; série post-rupture CNAF à partir de 2017."
        ),
    },
    "rsa_recipient_profile_share": {
        "label": "Profil des adultes bénéficiaires du RSA",
        "area": "Aides sociales — RSA",
        "unit": "% des adultes bénéficiaires du RSA",
        "description": (
            "Répartition des allocataires et conjoints bénéficiaires du RSA par sexe "
            "et configuration familiale au 31 décembre."
        ),
        "source_id": "drees_rsa_profiles",
        "source_url": "https://data.drees.solidarites-sante.gouv.fr/explore/dataset/336_minima-sociaux-rsa-et-prime-d-activite/",
        "note": (
            "Les couples contribuent un adulte dans chaque catégorie de sexe; les "
            "profils portent sur les adultes bénéficiaires, pas sur toutes les personnes couvertes."
        ),
    },
    "rsa_minima_presence_years_10y_mean": {
        "label": "Présence passée dans les minima sociaux sur dix ans",
        "area": "Aides sociales — RSA",
        "unit": "fins d’année observées sur 10",
        "description": (
            "Nombre moyen des dix fins d’année précédentes auxquelles les bénéficiaires "
            "du RSA âgés de 35 à 64 ans percevaient un minimum social."
        ),
        "source_id": "drees_rsa_eniacrams_trajectories",
        "source_url": "https://data.drees.solidarites-sante.gouv.fr/explore/dataset/trajectoires-des-beneficiaires-de-minima-sociaux/",
        "note": (
            "Présence dans un minimum social, pas nécessairement le RSA, observée uniquement "
            "au 31 décembre; ce n’est pas une durée mensuelle complète de perception du RSA."
        ),
    },
    "rsa_minima_continuous_seniority_10y_mean": {
        "label": "Ancienneté continue récente dans les minima sociaux",
        "area": "Aides sociales — RSA",
        "unit": "fins d’année consécutives, maximum 10",
        "description": (
            "Nombre moyen de fins d’année consécutives immédiatement antérieures avec un "
            "minimum social parmi les bénéficiaires du RSA âgés de 35 à 64 ans."
        ),
        "source_id": "drees_rsa_eniacrams_trajectories",
        "source_url": "https://data.drees.solidarites-sante.gouv.fr/explore/dataset/trajectoires-des-beneficiaires-de-minima-sociaux/",
        "note": (
            "Indicateur plafonné par la fenêtre décennale et fondé sur les 31 décembre; "
            "il ne mesure pas une durée continue complète au RSA."
        ),
    },
    "rsa_exit_share_1y": {
        "label": "Sortie annuelle du RSA",
        "area": "Aides sociales — RSA",
        "unit": "% des bénéficiaires du RSA à la fin de l’année précédente",
        "description": (
            "Part des bénéficiaires du RSA âgés de 17 ans et plus présents à la fin de "
            "l’année précédente qui ne sont plus dans le dispositif à la fin de l’année."
        ),
        "source_id": "drees_rsa_eniacrams_trajectories",
        "source_url": "https://data.drees.solidarites-sante.gouv.fr/explore/dataset/trajectoires-des-beneficiaires-de-minima-sociaux/",
        "note": (
            "Transition entre deux 31 décembre; elle ne décrit ni les sorties temporaires "
            "entre ces dates ni la probabilité de terminer définitivement un épisode."
        ),
    },
    "recorded_safety_nationality": {
        "label": "Délinquance enregistrée par nationalité",
        "area": "Sécurité",
        "unit": "personnes enregistrées",
        "description": (
            "Victimes enregistrées et personnes mises en cause pour des infractions élucidées, "
            "ventilées entre nationalité française et étrangère."
        ),
        "source_id": "ssmsi_victims_characteristics_2026",
        "source_url": "https://www.data.gouv.fr/datasets/principales-caracteristiques-des-victimes-enregistrees-et-des-mis-en-cause-pour-des-infractions-elucidees-par-la-police-et-la-gendarmerie-nationales",
        "note": (
            "La publication publique distingue la nationalité française et étrangère, pas le pays d’origine. "
            "Une personne mise en cause n’est pas nécessairement condamnée; les petits effectifs sont masqués."
        ),
    },
    "survey_consumer_confidence": {
        "label": "Confiance synthétique des ménages",
        "area": "Opinions et confiance",
        "unit": "solde d’opinion (points)",
        "description": "Indicateur synthétique de confiance des ménages calculé par l’Insee à partir des soldes d’opinion de Camme.",
        "source_id": "insee_camme",
        "source_url": "https://www.insee.fr/fr/metadonnees/source/serie/s1208",
        "note": "Série mensuelle CVS ; le solde d’opinion n’est ni un pourcentage d’approbation ni une mesure objective de la situation des ménages.",
    },
    "survey_price_expectations": {
        "label": "Anticipations de prix des ménages",
        "area": "Opinions et confiance",
        "unit": "solde d’opinion (points)",
        "description": "Solde d’opinion sur l’évolution future des prix : réponses anticipant une hausse moins celles anticipant une baisse.",
        "source_id": "insee_camme",
        "source_url": "https://www.insee.fr/fr/metadonnees/source/serie/s1208",
        "note": "Série mensuelle CVS ; reflète les anticipations des ménages, pas l’inflation mesurée.",
    },
    "survey_unemployment_expectations": {
        "label": "Anticipations de chômage des ménages",
        "area": "Opinions et confiance",
        "unit": "solde d’opinion (points)",
        "description": "Solde d’opinion sur l’évolution future du chômage : réponses anticipant une hausse moins celles anticipant une baisse.",
        "source_id": "insee_camme",
        "source_url": "https://www.insee.fr/fr/metadonnees/source/serie/s1208",
        "note": "Série mensuelle CVS ; reflète les anticipations des ménages, pas le taux de chômage publié.",
    },
    "survey_drees_inequality_past": {
        "label": "Inégalités perçues en hausse depuis cinq ans",
        "area": "Opinions et confiance", "unit": "% de réponses pondérées",
        "description": "Part des répondants estimant que les inégalités en France ont plutôt augmenté depuis cinq ans.",
        "source_id": "drees_barometer",
        "source_url": "https://data.drees.solidarites-sante.gouv.fr/explore/dataset/431_le-barometre-d-opinion/",
        "note": "Vagues 2024 et 2025 seulement ; opinion, pas mesure des inégalités. Source : Baromètre d'opinion Drees, 2024 - 2025.",
    },
    "survey_drees_inequality_future": {
        "label": "Inégalités anticipées en hausse",
        "area": "Opinions et confiance", "unit": "% de réponses pondérées",
        "description": "Part des répondants estimant que les inégalités en France vont plutôt augmenter.",
        "source_id": "drees_barometer",
        "source_url": "https://data.drees.solidarites-sante.gouv.fr/explore/dataset/431_le-barometre-d-opinion/",
        "note": "Vagues 2024 et 2025 seulement ; opinion, pas prévision statistique. Source : Baromètre d'opinion Drees, 2024 - 2025.",
    },
    "survey_drees_poverty_past": {
        "label": "Pauvreté et exclusion perçues en hausse depuis cinq ans",
        "area": "Opinions et confiance", "unit": "% de réponses pondérées",
        "description": "Part des répondants estimant que la pauvreté et l’exclusion en France ont augmenté depuis cinq ans.",
        "source_id": "drees_barometer",
        "source_url": "https://data.drees.solidarites-sante.gouv.fr/explore/dataset/431_le-barometre-d-opinion/",
        "note": "Vagues 2024 et 2025 seulement ; opinion, pas taux de pauvreté. Source : Baromètre d'opinion Drees, 2024 - 2025.",
    },
    "survey_drees_poverty_future": {
        "label": "Pauvreté et exclusion anticipées en hausse",
        "area": "Opinions et confiance", "unit": "% de réponses pondérées",
        "description": "Part des répondants estimant que la pauvreté et l’exclusion en France vont plutôt augmenter.",
        "source_id": "drees_barometer",
        "source_url": "https://data.drees.solidarites-sante.gouv.fr/explore/dataset/431_le-barometre-d-opinion/",
        "note": "Vagues 2024 et 2025 seulement ; opinion, pas prévision statistique. Source : Baromètre d'opinion Drees, 2024 - 2025.",
    },
    "education_primary_age_foreign_share": {
        "label": "Part étrangère — âge du primaire (6–10 ans)",
        "area": "Éducation",
        "unit": "% des enfants scolarisés du groupe d'âge",
        "description": "Part pondérée d'enfants de nationalité étrangère parmi les enfants scolarisés âgés de 6 à 10 ans.",
        "source_id": "insee_rp2021_individuals",
        "source_url": "https://www.data.gouv.fr/datasets/recensement-de-la-population-fichiers-detail-individus-localises-au-canton-ou-ville",
        "note": "Proxy d'âge du primaire, pas niveau scolaire déclaré; géographie de résidence, sans Mayotte; instantané du recensement 2021. Étranger désigne la nationalité actuelle, non l'origine.",
    },
    "education_lower_secondary_age_foreign_share": {
        "label": "Part étrangère — âge du collège (11–14 ans)",
        "area": "Éducation",
        "unit": "% des enfants scolarisés du groupe d'âge",
        "description": "Part pondérée d'enfants de nationalité étrangère parmi les enfants scolarisés âgés de 11 à 14 ans.",
        "source_id": "insee_rp2021_individuals",
        "source_url": "https://www.data.gouv.fr/datasets/recensement-de-la-population-fichiers-detail-individus-localises-au-canton-ou-ville",
        "note": "Proxy d'âge du collège, pas niveau scolaire déclaré; géographie de résidence, sans Mayotte; instantané du recensement 2021. Étranger désigne la nationalité actuelle, non l'origine.",
    },
    "filosofi_median_living_standard": {
        "label": "Niveau de vie médian",
        "area": "Niveau de vie et pauvreté",
        "unit": "€ par an par unité de consommation",
        "description": "Niveau de vie médian publié par l’Insee pour les ménages fiscaux.",
        "source_id": "insee_filosofi_2023",
        "source_url": "https://api.insee.fr/melodi/data/DS_FILOSOFI_CC?TIME_PERIOD=2023",
        "note": "Filosofi 2, revenus 2023. Ne pas comparer aux résultats Filosofi 2021 en raison de la rupture méthodologique; champ métropolitain et Réunion.",
    },
    "filosofi_poverty_rate": {
        "label": "Taux de pauvreté au seuil de 60 %",
        "area": "Niveau de vie et pauvreté",
        "unit": "%",
        "description": "Part des personnes vivant sous le seuil de pauvreté fixé à 60 % du niveau de vie médian métropolitain.",
        "source_id": "insee_filosofi_2023",
        "source_url": "https://api.insee.fr/melodi/data/DS_FILOSOFI_CC?TIME_PERIOD=2023",
        "note": "Filosofi 2, revenus 2023. Ne pas comparer aux résultats Filosofi 2021 en raison de la rupture méthodologique; champ métropolitain et Réunion.",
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
    "life_expectancy_birth_total": {
        "label": "Espérance de vie à la naissance — ensemble",
        "area": "Santé",
        "unit": "années",
        "description": "Nombre moyen d’années que vivrait un nouveau-né si les conditions de mortalité de l’année restaient inchangées.",
        "source_id": "eurostat_life_expectancy_total",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/demo_mlexpec/default/table?lang=fr",
        "note": "Source : Eurostat (demo_mlexpec). Ruptures signalées en 2012 et 2014, années où la source exclut Saint-Barthélemy puis inclut Mayotte; 2023 et 2024 sont provisoires. Ce n’est pas une prévision de la durée de vie d’une génération.",
    },
    "life_expectancy_birth_women": {
        "label": "Espérance de vie à la naissance — femmes",
        "area": "Santé",
        "unit": "années",
        "description": "Nombre moyen d’années que vivrait une fille née dans l’année si les conditions de mortalité de l’année restaient inchangées.",
        "source_id": "eurostat_life_expectancy_women",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/demo_mlexpec/default/table?lang=fr",
        "note": "Source : Eurostat (demo_mlexpec). Ruptures signalées en 2012 et 2014, années où la source exclut Saint-Barthélemy puis inclut Mayotte; 2023 et 2024 sont provisoires. Ce n’est pas une prévision de la durée de vie d’une génération.",
    },
    "life_expectancy_birth_men": {
        "label": "Espérance de vie à la naissance — hommes",
        "area": "Santé",
        "unit": "années",
        "description": "Nombre moyen d’années que vivrait un garçon né dans l’année si les conditions de mortalité de l’année restaient inchangées.",
        "source_id": "eurostat_life_expectancy_men",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/demo_mlexpec/default/table?lang=fr",
        "note": "Source : Eurostat (demo_mlexpec). Ruptures signalées en 2012 et 2014, années où la source exclut Saint-Barthélemy puis inclut Mayotte; 2023 et 2024 sont provisoires. Ce n’est pas une prévision de la durée de vie d’une génération.",
    },
    "hicp_inflation_rate": {
        "label": "Inflation annuelle moyenne (IPCH)",
        "area": "Économie",
        "unit": "% de variation annuelle moyenne",
        "description": "Variation de la moyenne annuelle de l’indice des prix à la consommation harmonisé (IPCH), ensemble des produits, par rapport à l’année précédente.",
        "source_id": "eurostat_hicp_inflation",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_ainr/default/table?lang=fr",
        "note": "Source : Eurostat (prc_hicp_ainr, ECOICOP v2). Indice européen, distinct de l’IPC national de l’Insee. La vue internationale utilise l’inflation du FMI (WEO), qui ajoute des projections; les deux séries ne sont pas fusionnées.",
    },
    "at_risk_of_poverty_rate": {
        "label": "Taux de risque de pauvreté (enquête EU-SILC)",
        "area": "Niveau de vie et pauvreté",
        "unit": "% de la population des ménages ordinaires",
        "description": "Part des personnes dont le revenu disponible équivalent, après transferts sociaux, est inférieur à 60 % de la médiane nationale.",
        "source_id": "eurostat_at_risk_of_poverty",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/ilc_li02/default/table?lang=fr",
        "note": "Source : Eurostat (ilc_li02). L’année est celle de l’enquête; les revenus sont ceux de l’année précédente. Estimation par enquête, non interchangeable avec le taux de pauvreté Filosofi, issu de sources fiscales et sociales. Ruptures en 2001, 2004, 2020 et 2022 (ajout de quatre départements d’outre-mer); 2003 manquante.",
    },
    "tertiary_attainment_25_34": {
        "label": "Diplômés du supérieur parmi les 25–34 ans",
        "area": "Éducation",
        "unit": "% de la population de 25 à 34 ans",
        "description": "Part des personnes de 25 à 34 ans dont le plus haut diplôme obtenu relève de l’enseignement supérieur (CITE 2011, niveaux 5 à 8).",
        "source_id": "eurostat_tertiary_attainment",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/edat_lfse_03/default/table?lang=fr",
        "note": "Source : Eurostat (edat_lfse_03), enquête sur les forces de travail. Ruptures signalées en 2003, 2013, 2014, 2021 et 2024; les niveaux de part et d’autre d’une rupture ne se comparent pas directement.",
    },
    "early_leavers_18_24": {
        "label": "Sortants précoces du système éducatif (18–24 ans)",
        "area": "Éducation",
        "unit": "% de la population de 18 à 24 ans",
        "description": "Part des 18–24 ans ayant au plus un niveau de premier cycle du secondaire (CITE 2011, niveaux 0 à 2) et n’ayant suivi ni études ni formation, formelles ou non, au cours des quatre semaines précédant l’enquête.",
        "source_id": "eurostat_early_leavers",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/edat_lfse_14/default/table?lang=fr",
        "note": "Source : Eurostat (edat_lfse_14), enquête sur les forces de travail. Ruptures signalées en 2003, 2013, 2014, 2021 et 2024; Eurostat signale une définition différente pour la France depuis 2021. Ce n’est pas un décompte annuel d’élèves quittant l’école.",
    },
    "housing_cost_overburden_rate": {
        "label": "Taux de surcharge des coûts du logement",
        "area": "Logement",
        "unit": "% de la population des ménages ordinaires",
        "description": "Part des personnes vivant dans un ménage dont les coûts totaux de logement, nets des allocations logement, dépassent 40 % du revenu disponible, lui aussi net de ces allocations.",
        "source_id": "eurostat_housing_cost_overburden",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/ilc_lvho07a/default/table?lang=fr",
        "note": "Source : Eurostat (ilc_lvho07a), enquête EU-SILC. Ruptures signalées en 2020 et 2022 (ajout de quatre départements d’outre-mer); aucune valeur publiée pour 2021. Le seuil de 40 % est une convention statistique, pas un loyer moyen.",
    },
    "housing_house_median_price": {
        "label": "Prix médian des maisons vendues",
        "area": "Logement",
        "unit": "€",
        "description": "Médiane des prix des ventes d’un seul bien (maisons), dépendances et terrain compris.",
        "source_id": "dgfip_dvf",
        "source_url": "https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres/",
        "note": "DVF (DGFiP), ventes d’un seul bien, terrain compris; France hors Alsace, Moselle et Mayotte; publié à partir de 30 ventes.",
    },
    "housing_house_median_price_m2": {
        "label": "Prix médian au m² des maisons vendues",
        "area": "Logement",
        "unit": "€/m²",
        "description": "Médiane du prix rapporté à la surface bâtie des ventes d’un seul bien (maisons).",
        "source_id": "dgfip_dvf",
        "source_url": "https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres/",
        "note": "DVF (DGFiP), ventes d’un seul bien, terrain compris; France hors Alsace, Moselle et Mayotte; publié à partir de 30 ventes.",
    },
    "housing_house_mean_price": {
        "label": "Prix moyen des maisons vendues",
        "area": "Logement",
        "unit": "€",
        "description": "Moyenne des prix des mêmes ventes (maisons); tirée par les ventes les plus chères, donnée pour le tableau et le CSV.",
        "source_id": "dgfip_dvf",
        "source_url": "https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres/",
        "note": "DVF (DGFiP), ventes d’un seul bien, terrain compris; France hors Alsace, Moselle et Mayotte; publié à partir de 30 ventes.",
    },
    "housing_apartment_median_price": {
        "label": "Prix médian des appartements vendus",
        "area": "Logement",
        "unit": "€",
        "description": "Médiane des prix des ventes d’un seul bien (appartements), dépendances et terrain compris.",
        "source_id": "dgfip_dvf",
        "source_url": "https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres/",
        "note": "DVF (DGFiP), ventes d’un seul bien, terrain compris; France hors Alsace, Moselle et Mayotte; publié à partir de 30 ventes.",
    },
    "housing_apartment_median_price_m2": {
        "label": "Prix médian au m² des appartements vendus",
        "area": "Logement",
        "unit": "€/m²",
        "description": "Médiane du prix rapporté à la surface bâtie des ventes d’un seul bien (appartements).",
        "source_id": "dgfip_dvf",
        "source_url": "https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres/",
        "note": "DVF (DGFiP), ventes d’un seul bien, terrain compris; France hors Alsace, Moselle et Mayotte; publié à partir de 30 ventes.",
    },
    "housing_apartment_mean_price": {
        "label": "Prix moyen des appartements vendus",
        "area": "Logement",
        "unit": "€",
        "description": "Moyenne des prix des mêmes ventes (appartements); tirée par les ventes les plus chères, donnée pour le tableau et le CSV.",
        "source_id": "dgfip_dvf",
        "source_url": "https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres/",
        "note": "DVF (DGFiP), ventes d’un seul bien, terrain compris; France hors Alsace, Moselle et Mayotte; publié à partir de 30 ventes.",
    },
    "housing_tfpb_owner_index": {
        "label": "Taxe foncière pour un bien inchangé",
        "area": "Logement",
        "unit": "indice base 100 en 2022",
        "description": "Coefficient de revalorisation cumulé × évolution du taux total voté de TFPB, communes pondérées par leur base nette 2022.",
        "source_id": "dgfip_rei",
        "source_url": "https://www.data.gouv.fr/fr/datasets/impots-locaux-fichier-de-recensement-des-elements-dimposition-a-la-fiscalite-directe-locale-rei-4/",
        "note": "REI (DGFiP); TEOM exclue; base 100 en 2022.",
    },
    "housing_tfpb_rate_index": {
        "label": "Taux de taxe foncière votés",
        "area": "Logement",
        "unit": "indice base 100 en 2022",
        "description": "Évolution du taux total voté de TFPB (commune, syndicats, EPCI, TSE, GEMAPI), communes pondérées par leur base nette 2022.",
        "source_id": "dgfip_rei",
        "source_url": "https://www.data.gouv.fr/fr/datasets/impots-locaux-fichier-de-recensement-des-elements-dimposition-a-la-fiscalite-directe-locale-rei-4/",
        "note": "REI (DGFiP); ne comprend pas la revalorisation des bases.",
    },
    "housing_tfpb_average_rate": {
        "label": "Taux moyen de taxe foncière",
        "area": "Logement",
        "unit": "%",
        "description": "Produit total de TFPB / base nette communale × 100.",
        "source_id": "dgfip_rei",
        "source_url": "https://www.data.gouv.fr/fr/datasets/impots-locaux-fichier-de-recensement-des-elements-dimposition-a-la-fiscalite-directe-locale-rei-4/",
        "note": "REI (DGFiP); le taux s’applique à des valeurs locatives de 1970, non au prix du bien.",
    },
    "housing_revaluation_coefficient": {
        "label": "Coefficient de revalorisation des valeurs locatives",
        "area": "Logement",
        "unit": "coefficient",
        "description": "1 + glissement de l’IPCH de novembre à novembre (article 1518 bis du CGI), arrondi au millième.",
        "source_id": "eurostat_hicp_monthly_fr",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_minr/default/table",
        "note": "Recalculé depuis l’IPCH et vérifié contre les valeurs publiées 2022–2026.",
    },
    "homicide_victims_rate": {
        "label": "Victimes d’homicide enregistrées pour 100 000 habitants",
        "area": "Sécurité",
        "unit": "victimes pour 100 000 habitants",
        "description": "Victimes d’homicide enregistrées par la police et la gendarmerie dans l’année, y compris les coups et blessures volontaires suivis de mort, rapportées à la population au 1er janvier de la même année.",
        "source_id": "ssmsi_regional_2025",
        "source_url": "https://www.data.gouv.fr/datasets/bases-statistiques-communale-departementale-et-regionale-de-la-delinquance-enregistree-par-la-police-et-la-gendarmerie-nationales",
        "note": "Calcul du projet : somme des 18 régions SSMSI / population nationale Insee. Hors tentatives d’homicide. Les taux régionaux reposent sur un autre dénominateur, les populations régionales du fichier SSMSI (millésime 2023 repris en 2024 et 2025); ils ne se recoupent donc pas exactement avec ce taux national. Population : série Insee 001641586 (population totale au 1er janvier, Mayotte incluse); les années récentes sont provisoires et révisées par l’Insee, et le taux est marqué provisoire comme sa population.",
    },
    "economy_sector_value_added_share": {
        "label": "Part de chaque secteur dans la valeur ajoutée",
        "area": "Économie",
        "unit": "% de la valeur ajoutée",
        "description": "Valeur ajoutée brute d’un secteur (nomenclature A*10) rapportée à la valeur ajoutée brute de toutes les branches, en prix courants.",
        "source_id": "eurostat_sector_value_added",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/nama_10_a10/default/table?lang=fr",
        "note": "Part de la valeur ajoutée, pas du PIB (le PIB ajoute les impôts nets sur les produits). En prix courants, une part industrielle peut baisser sans baisse des volumes, car les prix des biens montent moins vite que ceux des services. L’immobilier inclut les loyers que paieraient les propriétaires occupants (loyers imputés).",
    },
    "car_industry_value_added_share": {
        "label": "Part de la fabrication automobile dans la valeur ajoutée",
        "area": "Économie",
        "unit": "% de la valeur ajoutée",
        "description": "Valeur ajoutée brute de la division C29 (véhicules automobiles, remorques et semi-remorques) rapportée à celle de toutes les branches, en prix courants.",
        "source_id": "eurostat_car_value_added",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/nama_10_a64/default/table?lang=fr",
        "note": "Division C29 seulement, équipementiers classés en C29 compris; la filière automobile de l’Insee, plus large, compte aussi des fournisseurs d’autres branches. Effet prix : voir la part des secteurs.",
    },
    "car_industry_employment_share": {
        "label": "Part de la fabrication automobile dans l’emploi",
        "area": "Économie",
        "unit": "% de l’emploi",
        "description": "Personnes employées dans la division C29 rapportées à l’emploi de toutes les branches (comptes nationaux).",
        "source_id": "eurostat_car_employment",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/nama_10_a64_e/default/table?lang=fr",
        "note": "Les intérimaires travaillant dans les usines sont comptés dans les activités liées à l’emploi (N78), une branche des services, pas dans C29.",
    },
    "car_industry_production_index": {
        "label": "Production de l’industrie automobile (indice mensuel)",
        "area": "Économie",
        "unit": "indice 2021 = 100",
        "description": "Indice de la production industrielle de la division C29, corrigé des variations saisonnières et des jours ouvrables.",
        "source_id": "eurostat_car_production_index",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/sts_inpr_m/default/table?lang=fr",
        "note": "Indice de volume calculé par l’Insee et republié par Eurostat; les derniers mois sont révisés. Ne se convertit pas en euros et ne se compare pas à la valeur ajoutée sur un même axe.",
    },
}


_INDICATOR_CONTRACT_ROWS = [
    ("public_debt_gdp", "included", "stock_rate", "Dette brute consolidée du secteur S13 en fin d’année / PIB nominal annuel × 100.", "PIB nominal annuel", "France entière (FR)", "2000–2025 dans le millésime actuel; annuel", "Stock de dette, distinct du déficit; les comptes nationaux peuvent être révisés."),
    ("real_gdp_per_capita", "included", "per_capita", "PIB en volumes chaînés 2020 rapporté à la population; valeur publiée par Eurostat.", "Population résidente", "France entière (FR)", "2000–2025 dans le millésime actuel; annuel", "Moyenne par habitant; ne mesure ni le revenu disponible ni sa répartition."),
    ("unemployment_rate", "included", "rate", "Nombre de chômeurs âgés de 15 à 74 ans / population active âgée de 15 à 74 ans × 100.", "Population active âgée de 15 à 74 ans", "France entière (FR)", "2003–2025 dans le millésime actuel; annuel", "Indicateur BIT issu de l’enquête sur les forces de travail; il ne mesure pas toute l’inactivité."),
    ("employment_rate", "included", "rate", "Personnes employées âgées de 20 à 64 ans / population âgée de 20 à 64 ans × 100.", "Population âgée de 20 à 64 ans", "France entière (FR)", "2003–2025 dans le millésime actuel; annuel", "Enquête sur les forces de travail; les ruptures et révisions suivent la série Eurostat."),
    ("immigrant_population_share", "included", "share", "Population immigrée / population totale résidente × 100.", "Population totale résidente de l’Insee", "France entière; champ historique variable avant 2014", "1921–2024 dans le millésime actuel; annuel", "Rupture de série signalée en 2024; 2024 est provisoire dans la publication actuelle."),
    ("immigrant_population_count", "supporting", "count", "Estimation Insee du nombre de personnes immigrées, convertie de milliers en millions.", "Aucun; dénombrement de personnes", "France entière; champ historique variable avant 2014", "1921–2024 dans le millésime actuel; annuel", "Rupture de série signalée en 2024; 2024 est provisoire dans la publication actuelle."),
    ("foreign_population_share", "included", "share", "Population étrangère / population totale résidente × 100.", "Population totale résidente de l’Insee", "France entière; champ historique variable avant 2014", "1921–2024 dans le millésime actuel; annuel", "Étranger et immigré sont des catégories différentes; rupture de série signalée en 2024."),
    ("foreign_population_count", "supporting", "count", "Estimation Insee du nombre de personnes étrangères, convertie de milliers en millions.", "Aucun; dénombrement de personnes", "France entière; champ historique variable avant 2014", "1921–2024 dans le millésime actuel; annuel", "Étranger et immigré sont des catégories différentes; rupture de série signalée en 2024."),
    ("first_residence_titles", "included", "flow", "Total annuel des premiers titres de séjour de la ligne Total de chaque publication.", "Aucun; flux administratif de titres", "France entière", "2011–2025 dans les vintages actuels; annuel", "Ne mesure ni tous les immigrants, ni les entrées, ni le solde migratoire; rupture de couverture en 2025 et 2025 provisoire."),
    ("valid_residence_titles", "included", "stock", "Total annuel de la ligne Total des stocks valides au 31 décembre.", "Aucun; stock administratif de documents", "France entière", "2013–2025 dans les vintages actuels; annuel", "Ne mesure pas toute la population immigrée; 2024 exclut les Britanniques, 2025 les inclut et reste provisoire."),
    ("education_primary_age_foreign_share", "included", "weighted_share", "Somme des poids IPONDI des personnes étrangères scolarisées âgées de 6 à 10 ans / somme des poids IPONDI de toutes les personnes scolarisées âgées de 6 à 10 ans × 100.", "Population pondérée scolarisée âgée de 6 à 10 ans.", "France hors Mayotte et 17 régions de résidence; départements différés en attente d'une revue de précision; aucun niveau d'école identifié.", "Recensement 2021; instantané, pas série annuelle.", "Proxy d'âge du primaire, non niveau fréquenté; nationalité condensée française/étrangère; aucune nationalité détaillée."),
    ("education_lower_secondary_age_foreign_share", "included", "weighted_share", "Somme des poids IPONDI des personnes étrangères scolarisées âgées de 11 à 14 ans / somme des poids IPONDI de toutes les personnes scolarisées âgées de 11 à 14 ans × 100.", "Population pondérée scolarisée âgée de 11 à 14 ans.", "France hors Mayotte et 17 régions de résidence; départements différés en attente d'une revue de précision; aucun niveau d'école identifié.", "Recensement 2021; instantané, pas série annuelle.", "Proxy d'âge du collège, non niveau fréquenté; nationalité condensée française/étrangère; aucune nationalité détaillée."),
    ("filosofi_median_living_standard", "included", "median_per_consumption_unit", "Niveau de vie médian directement publié par l’Insee, en euros annuels par unité de consommation.", "Personnes vivant dans des ménages fiscaux avec revenu disponible non négatif.", "Valeur France pour France métropolitaine; 14 régions dont La Réunion et 97 départements selon la géographie Filosofi 2.", "Année de revenu 2023 uniquement.", "Instantané; rupture méthodologique avec Filosofi 2021; ne pas calculer d’évolution à travers la rupture."),
    ("filosofi_poverty_rate", "included", "poverty_rate", "Part des personnes sous 60 % du niveau de vie médian métropolitain, directement publiée.", "Personnes vivant dans des ménages fiscaux avec revenu disponible non négatif.", "Valeur France pour France métropolitaine; 14 régions dont La Réunion et 97 départements selon la géographie Filosofi 2.", "Année de revenu 2023 uniquement.", "Instantané; seuil national métropolitain; ne pas comparer à Filosofi 2021; communes exclues car la majorité des valeurs est confidentielle."),
    ("recorded_safety", "included", "count_and_rate", "Comptes SSMSI par catégorie; taux publié ou calculé comme compte / dénominateur × 1 000.", "Habitants ou logements selon la catégorie et le millésime du dénominateur.", "Régions et France agrégée à partir des régions", "2016–2025 dans le millésime actuel; annuel", "Faits enregistrés, non exhaustifs; unités, dénominateurs et pratiques d’enregistrement varient selon les catégories."),
    ("recorded_safety_nationality", "supporting", "count", "Nombre publié de victimes enregistrées ou de personnes mises en cause, ventilé par nationalité française ou étrangère.", "Aucun; décompte de personnes, sans taux de risque par nationalité.", "France entière (FR); pas de ventilation régionale dans cette publication", "2016–2025 dans le millésime actuel; annuel", "La nationalité n’est pas le pays de naissance; une personne mise en cause n’est pas une personne condamnée; petits effectifs masqués par le secret statistique."),
    ("rsa_covered_population_share", "included", "share", "Population couverte par le RSA au 31 décembre N / population résidente Insee au 1er janvier N+1 × 100.", "Population résidente Insee au 1er janvier suivant.", "France, DROM et Mayotte inclus sur la période publiée", "Annuel, 2017–2024", "Calcul à deux sources ; dénominateurs 2023–2025 provisoires dans le millésime Insee 2025-11-28 ; personnes couvertes, pas seulement allocataires."),
    ("rsa_covered_population_count", "supporting", "count", "Nombre publié de personnes couvertes par un foyer bénéficiaire du RSA au 31 décembre.", "Aucun; dénombrement de personnes couvertes.", "France, y compris les DROM et Mayotte selon le champ du tableau DREES", "Annuel, 2017–2024 dans le classeur audité", "Allocataire, conjoint et personnes à charge; distinct des allocataires et adultes bénéficiaires; rupture CNAF en 2016."),
    ("rsa_recipient_profile_share", "supporting", "profile_share", "Effectif de la catégorie / total des adultes bénéficiaires du RSA × 100; pourcentage publié contrôlé contre les effectifs.", "Adultes bénéficiaires du RSA (allocataires et conjoints).", "France", "Annuel, 2017–2024 dans le classeur audité", "Les dimensions sexe et sexe × configuration familiale sont séparées; ce profil ne décrit ni les raisons d’entrée ni toutes les personnes couvertes."),
    ("rsa_minima_presence_years_10y_mean", "supporting", "trajectory_mean", "Moyenne du nombre de fins d’année avec un minimum social sur n-10 à n-1.", "Bénéficiaires du RSA âgés de 35 à 64 ans au 31 décembre n.", "France", "Annuel, 2016–2024; fenêtre rétrospective de dix ans", "Tout minimum social aux 31 décembre; ni présence RSA spécifique à chaque année ni durée mensuelle complète."),
    ("rsa_minima_continuous_seniority_10y_mean", "supporting", "trajectory_mean", "Moyenne du nombre de fins d’année immédiatement antérieures consécutives avec un minimum social.", "Bénéficiaires du RSA âgés de 35 à 64 ans au 31 décembre n.", "France", "Annuel, 2016–2024; ancienneté plafonnée à dix ans", "Tout minimum social aux 31 décembre; ne mesure pas une durée continue complète au RSA."),
    ("rsa_exit_share_1y", "supporting", "transition_share", "Bénéficiaires RSA en n-1 absents du RSA en n / bénéficiaires RSA en n-1 × 100.", "Bénéficiaires du RSA âgés de 17 ans et plus au 31 décembre n-1.", "France", "Transitions annuelles, 2018–2024", "Compare deux 31 décembre; ne mesure pas les mouvements entre ces dates ni une sortie définitive."),
    ("survey_consumer_confidence", "supporting", "opinion_balance", "Valeur publiée par l’Insee pour l’indicateur synthétique de confiance des ménages.", "Répondants à l’enquête Camme; solde publié par l’Insee.", "Ménages de France métropolitaine", "Mensuel depuis 1987 dans le flux Camme utilisé; CVS", "Perception subjective; couverture de chaque indicateur et méthode à interpréter selon la source."),
    ("survey_price_expectations", "supporting", "opinion_balance", "Valeur publiée par l’Insee pour le solde d’opinion sur l’évolution future des prix.", "Répondants à l’enquête Camme; solde publié par l’Insee.", "Ménages de France métropolitaine", "Mensuel depuis 1987 dans le flux Camme utilisé; CVS", "Anticipations subjectives, distinctes de l’indice des prix mesuré."),
    ("survey_unemployment_expectations", "supporting", "opinion_balance", "Valeur publiée par l’Insee pour le solde d’opinion sur l’évolution future du chômage.", "Répondants à l’enquête Camme; solde publié par l’Insee.", "Ménages de France métropolitaine", "Mensuel depuis 1987 dans le flux Camme utilisé; CVS", "Anticipations subjectives, distinctes du taux de chômage mesuré."),
    ("survey_drees_inequality_past", "supporting", "weighted_response_share", "Pourcentage pondéré de la réponse « Ont plutôt augmenté » pour IN02.", "Base brute de la question DREES.", "France métropolitaine", "Annuel, 2024–2025 seulement", "Opinions sur les inégalités, pas une mesure objective."),
    ("survey_drees_inequality_future", "supporting", "weighted_response_share", "Pourcentage pondéré de la réponse « Vont plutôt augmenter » pour IN03.", "Base brute de la question DREES.", "France métropolitaine", "Annuel, 2024–2025 seulement", "Anticipations subjectives, pas une prévision."),
    ("survey_drees_poverty_past", "supporting", "weighted_response_share", "Pourcentage pondéré de la réponse « Ont augmenté » pour PE01.", "Base brute de la question DREES.", "France métropolitaine", "Annuel, 2024–2025 seulement", "Opinions sur la pauvreté, pas un taux de pauvreté ; 2020–2021 exclus du pilote."),
    ("survey_drees_poverty_future", "supporting", "weighted_response_share", "Pourcentage pondéré de la réponse « Vont plutôt augmenter » pour PE02.", "Base brute de la question DREES.", "France métropolitaine", "Annuel, 2024–2025 seulement", "Anticipations subjectives, pas une prévision."),
    ("life_expectancy_birth_total", "included", "period_life_expectancy", "Valeur publiée par Eurostat à l’âge « moins d’un an », calculée à partir des taux de mortalité par âge de l’ensemble de la population de l’année.", "Aucun; nombre moyen d’années issu d’une table de mortalité du moment", "France y compris départements d’outre-mer; Mayotte incluse depuis 2014, Saint-Barthélemy exclue depuis 2012", "2000–2024 dans le millésime du 10 décembre 2026; annuel", "Indicateur conjoncturel, sensible aux épisodes comme l’épidémie de Covid-19; ne mesure ni l’espérance de vie en bonne santé ni les écarts sociaux; ruptures en 2012 et 2014; 2023–2024 provisoires."),
    ("life_expectancy_birth_women", "supporting", "period_life_expectancy", "Valeur publiée par Eurostat à l’âge « moins d’un an », calculée à partir des taux de mortalité par âge des femmes de l’année.", "Aucun; nombre moyen d’années issu d’une table de mortalité du moment", "France y compris départements d’outre-mer; Mayotte incluse depuis 2014, Saint-Barthélemy exclue depuis 2012", "2000–2024 dans le millésime du 10 décembre 2026; annuel", "Indicateur conjoncturel, sensible aux épisodes comme l’épidémie de Covid-19; ne mesure ni l’espérance de vie en bonne santé ni les écarts sociaux; ruptures en 2012 et 2014; 2023–2024 provisoires."),
    ("life_expectancy_birth_men", "supporting", "period_life_expectancy", "Valeur publiée par Eurostat à l’âge « moins d’un an », calculée à partir des taux de mortalité par âge des hommes de l’année.", "Aucun; nombre moyen d’années issu d’une table de mortalité du moment", "France y compris départements d’outre-mer; Mayotte incluse depuis 2014, Saint-Barthélemy exclue depuis 2012", "2000–2024 dans le millésime du 10 décembre 2026; annuel", "Indicateur conjoncturel, sensible aux épisodes comme l’épidémie de Covid-19; ne mesure ni l’espérance de vie en bonne santé ni les écarts sociaux; ruptures en 2012 et 2014; 2023–2024 provisoires."),
    ("hicp_inflation_rate", "included", "annual_rate_of_change", "Moyenne annuelle de l’IPCH de l’année N / moyenne annuelle de N-1, moins 1, × 100; taux publié par Eurostat.", "Moyenne annuelle de l’IPCH de l’année précédente", "France (code FR de l’IPCH); dépenses monétaires de consommation finale des ménages", "2000–2025 dans le millésime du 17 septembre 2026; annuel", "Publié à une décimale; diffère de l’IPC de l’Insee par son champ et sa méthode; ne décrit pas l’inflation vécue par chaque ménage. Une baisse du taux n’est pas une baisse des prix."),
    ("at_risk_of_poverty_rate", "included", "poverty_rate", "Personnes sous 60 % du revenu disponible équivalent médian national / population des ménages ordinaires × 100; valeur publiée.", "Population vivant en ménage ordinaire", "France métropolitaine jusqu’en 2021; depuis 2022, inclut aussi la Guadeloupe, la Martinique, la Guyane et La Réunion, sans Mayotte", "Enquêtes 2000–2025 (revenus de l’année précédente), 2003 manquante; annuel", "Enquête par sondage, soumise à une marge d’erreur; ménages ordinaires seulement. Seuil relatif : mesure un bas revenu par rapport à la médiane, pas la privation matérielle. Non comparable à Filosofi; 2000–2002 antérieures à EU-SILC et arrondies à l’unité; ruptures en 2001, 2004, 2020 et 2022."),
    ("tertiary_attainment_25_34", "included", "share", "Personnes de 25 à 34 ans diplômées du supérieur (CITE 5–8) / population du même âge × 100; valeur publiée.", "Population de 25 à 34 ans vivant en ménage ordinaire", "France; départements d’outre-mer inclus depuis 2014 et Mayotte depuis 2024", "2000–2025 dans le millésime du 10 décembre 2026; annuel", "Mesure le stock de diplômés résidents, quel que soit le pays du diplôme; ne dit rien du niveau des acquis ni de l’insertion; ruptures en 2003, 2013, 2014, 2021 et 2024."),
    ("early_leavers_18_24", "included", "share", "Personnes de 18 à 24 ans au plus diplômées du premier cycle du secondaire et sans formation récente / population du même âge × 100; valeur publiée.", "Population de 18 à 24 ans vivant en ménage ordinaire, hors non-réponses sur le diplôme ou la formation", "France; départements d’outre-mer inclus depuis 2014 et Mayotte depuis 2024", "2000–2025 dans le millésime du 10 décembre 2026; annuel", "Stock dans une tranche d’âge, pas un flux annuel de décrocheurs; définition différente signalée depuis 2021; ruptures en 2003, 2013, 2014, 2021 et 2024."),
    ("housing_cost_overburden_rate", "included", "share", "Personnes des ménages consacrant plus de 40 % du revenu disponible au logement, allocations logement déduites / population des ménages ordinaires × 100; valeur publiée.", "Population vivant en ménage ordinaire", "France métropolitaine jusqu’en 2021; depuis 2022, inclut aussi la Guadeloupe, la Martinique, la Guyane et La Réunion, sans Mayotte", "Enquêtes 2004–2025, 2021 manquante; annuel", "Enquête par sondage, soumise à une marge d’erreur; ménages ordinaires seulement. Ne distingue pas ici locataires et propriétaires; le remboursement du capital d’emprunt n’est pas compté dans les coûts; ruptures en 2020 et 2022."),
    ("homicide_victims_rate", "included", "rate", "Victimes d’homicide enregistrées, somme des 18 régions SSMSI / population Insee au 1er janvier de la même année × 100 000.", "Population totale Insee au 1er janvier de l’année (série 001641586)", "France métropolitaine et cinq départements et régions d’outre-mer, Mayotte incluse; lieu de commission", "Années du fichier SSMSI dont la population Insee au 1er janvier est publiée; annuel. Une année sans les 18 régions serait omise.", "Faits enregistrés dans l’année, révisables; petits effectifs, donc variations annuelles à interpréter avec prudence. Champ plus large que l’homicide intentionnel diffusé par Eurostat : les niveaux ne sont pas interchangeables."),
    ('housing_house_median_price', 'included', 'median', 'Médiane des valeurs foncières des ventes d’un seul bien (maisons) de l’année.', 'Ventes retenues d’un seul bien (maisons)', 'France hors Bas-Rhin, Haut-Rhin, Moselle et Mayotte (absents de DVF); régions et départements couverts', '2022–2025 dans les fichiers DVF utilisés; annuel', 'Prix des actes, sans les ventes de plusieurs biens ni les locaux commerciaux; dépendances et terrain compris. Une cellule de moins de 30 ventes n’est pas publiée. La composition des ventes change d’une année à l’autre : une hausse de la médiane n’est pas un indice de prix à qualité constante.'),
    ('housing_house_median_price_m2', 'included', 'median', 'Médiane, sur les ventes d’un seul bien (maisons), de la valeur foncière / surface réelle bâtie.', 'Ventes retenues d’un seul bien (maisons) avec une surface bâtie', 'France hors Bas-Rhin, Haut-Rhin, Moselle et Mayotte (absents de DVF); régions et départements couverts', '2022–2025 dans les fichiers DVF utilisés; annuel', 'Prix des actes, sans les ventes de plusieurs biens ni les locaux commerciaux; dépendances et terrain compris. Une cellule de moins de 30 ventes n’est pas publiée. La composition des ventes change d’une année à l’autre : une hausse de la médiane n’est pas un indice de prix à qualité constante. Le terrain est compté dans le prix mais pas dans la surface.'),
    ('housing_house_mean_price', 'supporting', 'mean', 'Somme des valeurs foncières / nombre de ventes d’un seul bien (maisons).', 'Ventes retenues d’un seul bien (maisons)', 'France hors Bas-Rhin, Haut-Rhin, Moselle et Mayotte (absents de DVF); régions et départements couverts', '2022–2025 dans les fichiers DVF utilisés; annuel', 'Prix des actes, sans les ventes de plusieurs biens ni les locaux commerciaux; dépendances et terrain compris. Une cellule de moins de 30 ventes n’est pas publiée. La composition des ventes change d’une année à l’autre : une hausse de la médiane n’est pas un indice de prix à qualité constante. La moyenne est tirée par les ventes les plus chères.'),
    ('housing_apartment_median_price', 'included', 'median', 'Médiane des valeurs foncières des ventes d’un seul bien (appartements) de l’année.', 'Ventes retenues d’un seul bien (appartements)', 'France hors Bas-Rhin, Haut-Rhin, Moselle et Mayotte (absents de DVF); régions et départements couverts', '2022–2025 dans les fichiers DVF utilisés; annuel', 'Prix des actes, sans les ventes de plusieurs biens ni les locaux commerciaux; dépendances et terrain compris. Une cellule de moins de 30 ventes n’est pas publiée. La composition des ventes change d’une année à l’autre : une hausse de la médiane n’est pas un indice de prix à qualité constante.'),
    ('housing_apartment_median_price_m2', 'included', 'median', 'Médiane, sur les ventes d’un seul bien (appartements), de la valeur foncière / surface réelle bâtie.', 'Ventes retenues d’un seul bien (appartements) avec une surface bâtie', 'France hors Bas-Rhin, Haut-Rhin, Moselle et Mayotte (absents de DVF); régions et départements couverts', '2022–2025 dans les fichiers DVF utilisés; annuel', 'Prix des actes, sans les ventes de plusieurs biens ni les locaux commerciaux; dépendances et terrain compris. Une cellule de moins de 30 ventes n’est pas publiée. La composition des ventes change d’une année à l’autre : une hausse de la médiane n’est pas un indice de prix à qualité constante. Le terrain est compté dans le prix mais pas dans la surface.'),
    ('housing_apartment_mean_price', 'supporting', 'mean', 'Somme des valeurs foncières / nombre de ventes d’un seul bien (appartements).', 'Ventes retenues d’un seul bien (appartements)', 'France hors Bas-Rhin, Haut-Rhin, Moselle et Mayotte (absents de DVF); régions et départements couverts', '2022–2025 dans les fichiers DVF utilisés; annuel', 'Prix des actes, sans les ventes de plusieurs biens ni les locaux commerciaux; dépendances et terrain compris. Une cellule de moins de 30 ventes n’est pas publiée. La composition des ventes change d’une année à l’autre : une hausse de la médiane n’est pas un indice de prix à qualité constante. La moyenne est tirée par les ventes les plus chères.'),
    ('housing_tfpb_owner_index', 'included', 'index', 'Coefficients de revalorisation cumulés depuis 2023 × (taux total voté N / taux total voté 2022) × 100, moyenne des communes pondérée par leur base nette 2022.', 'Taux total voté de TFPB en 2022 (base 100)', 'Communes présentes dans le REI chaque année de 2022 à N; France et départements', '2022–2025 dans les fichiers REI utilisés; annuel', 'Bien et abattements supposés inchangés; ne mesure ni la facture d’un ménage donné ni la TEOM. Les communes dont le périmètre change sont exclues.'),
    ('housing_tfpb_rate_index', 'included', 'index', 'Taux total voté de TFPB N / taux 2022 × 100, moyenne des communes pondérée par leur base nette 2022.', 'Taux total voté de TFPB en 2022 (base 100)', 'Communes présentes dans le REI chaque année de 2022 à N; France et départements', '2022–2025 dans les fichiers REI utilisés; annuel', 'Décisions des collectivités seulement, sans la revalorisation des bases; TEOM exclue.'),
    ('housing_tfpb_average_rate', 'supporting', 'rate', 'Produit total de TFPB / base nette communale × 100.', 'Base nette communale de TFPB', 'Toutes les communes du REI de l’année; France et départements', '2022–2025 dans les fichiers REI utilisés; annuel', 'S’applique à des valeurs locatives cadastrales de 1970, non au prix du bien : un taux plus élevé ne veut pas dire un impôt plus élevé.'),
    ('housing_revaluation_coefficient', 'supporting', 'coefficient', '1 + glissement de l’IPCH de novembre N-2 à novembre N-1 (article 1518 bis du CGI), arrondi au millième, plancher 1.', 'Aucun; coefficient légal', 'France (IPCH mensuel Eurostat, code FR)', '2022–2026; annuel', 'Recalculé depuis l’IPCH et contrôlé contre les valeurs publiées; s’applique aux locaux d’habitation, pas aux locaux professionnels.'),
    ("economy_sector_value_added_share", "included", "share", "Valeur ajoutée brute du secteur / valeur ajoutée brute de toutes les branches (TOTAL) × 100, même pays, même année, millions d’euros courants; calcul du projet.", "Valeur ajoutée brute de toutes les branches (TOTAL)", "France et Union européenne (27 pays)", "Depuis 1995; annuel; dernière année selon le millésime Eurostat", "Part de la valeur ajoutée, pas du PIB; prix courants, donc effet prix entre biens et services; l’industrie manufacturière (C) est une partie de l’industrie (B-E), pas un secteur de plus."),
    ("car_industry_value_added_share", "included", "share", "Valeur ajoutée brute de C29 / valeur ajoutée brute de toutes les branches (TOTAL) × 100, même pays, même année, millions d’euros courants; calcul du projet.", "Valeur ajoutée brute de toutes les branches (TOTAL)", "France, Allemagne, Espagne, Italie", "Depuis 1995; annuel; le détail par branche paraît environ un an après les grands secteurs", "Division C29 seulement; les fournisseurs classés dans d’autres branches n’y sont pas; prix courants; valeur de l’UE confidentielle depuis 2015, donc absente."),
    ("car_industry_employment_share", "included", "share", "Personnes employées dans C29 / personnes employées dans toutes les branches (TOTAL) × 100, même pays, même année; calcul du projet.", "Emploi de toutes les branches (TOTAL), comptes nationaux", "France, Allemagne, Espagne, Italie", "Depuis 1995; annuel", "Intérimaires comptés dans les services (N78); personnes, pas équivalents temps plein."),
    ("car_industry_production_index", "included", "index", "Indice publié (CVS-CJO, base 100 en 2021), sans recalcul.", "Aucun; indice de volume", "France", "Mensuel depuis janvier 2015; environ deux mois de délai", "Mesure la production en volume, pas la valeur ajoutée ni l’emploi; révisé pendant plusieurs mois."),
]
INDICATOR_CONTRACTS = {
    indicator_id: {
        "scope": scope,
        "measure_type": measure_type,
        "calculation": calculation,
        "denominator": denominator,
        "geography": geography,
        "time_coverage": time_coverage,
        "limitations": limitations,
    }
    for indicator_id, scope, measure_type, calculation, denominator, geography, time_coverage, limitations
    in _INDICATOR_CONTRACT_ROWS
}
for _indicator_id, _contract in INDICATOR_CONTRACTS.items():
    INDICATORS[_indicator_id].update(_contract)

for _indicator_id, _contract in ADDICTION_INDICATORS.items():
    INDICATORS[_indicator_id] = {
        **_contract,
        "description": _contract["definition"],
        "note": _contract["coverage_note"],
        "source_url": INTERNATIONAL_SOURCES[_contract["source_id"]]["dataset_url"],
        "scope": "supporting" if _contract["comparability"] == "not_comparable" else "included",
        "calculation": "Valeur publiée par la source, sans interpolation ni substitution de source.",
        "geography": (
            "Contexte national de Taiwan (ROC) uniquement" if _contract["source_id"] == "taiwan_hpa_smoking"
            else _contract.get("cohort_label", "Observations de l’OMS par pays; Taiwan (ROC) indisponible")
        ),
        "time_coverage": (
            "Enquête nationale, instantané 2013–2018" if _contract["source_id"] == "taiwan_hpa_smoking"
            else "2000, 2010, 2015, 2019–2023 dans le classeur OMS GHE audité" if _contract["source_id"] == "who_ghe_cause_mortality"
            else "2011–2023 dans l’instantané Eurostat audité" if _contract["source_id"] == "eurostat_addiction_drug_dependence_mortality"
            else "Années de référence publiées depuis 2000; estimations marquées comme projections exclues"
        ),
        "limitations": _contract["coverage_note"],
    }

INDICATOR_ORDER_BY_AREA = {
    "Économie": [
        "real_gdp_per_capita", "employment_rate", "unemployment_rate",
        "hicp_inflation_rate", "public_debt_gdp",
        "economy_sector_value_added_share", "car_industry_value_added_share",
        "car_industry_employment_share", "car_industry_production_index",
    ],
    "Population et immigration": [
        "immigrant_population_share", "foreign_population_share",
        "first_residence_titles", "valid_residence_titles",
    ],
    "Niveau de vie et pauvreté": [
        "filosofi_median_living_standard", "filosofi_poverty_rate", "at_risk_of_poverty_rate",
    ],
    "Santé": [
        "life_expectancy_birth_total", "life_expectancy_birth_women", "life_expectancy_birth_men",
    ],
    "Logement": [
        "housing_cost_overburden_rate",
        "housing_house_median_price", "housing_house_median_price_m2", "housing_house_mean_price",
        "housing_apartment_median_price", "housing_apartment_median_price_m2", "housing_apartment_mean_price",
        "housing_tfpb_owner_index", "housing_tfpb_rate_index", "housing_tfpb_average_rate",
        "housing_revaluation_coefficient",
    ],
    "Éducation": ["tertiary_attainment_25_34", "early_leavers_18_24"],
    "Sécurité": ["homicide_victims_rate"],
    "Aides sociales — RSA": [
        "rsa_covered_population_share", "rsa_covered_population_count",
        "rsa_minima_presence_years_10y_mean",
        "rsa_minima_continuous_seniority_10y_mean", "rsa_exit_share_1y",
        "rsa_recipient_profile_share",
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

# Official department labels keyed by the codes returned in Filosofi 2 geography 2026.
DEPARTMENTS = {
    "01": "Ain", "02": "Aisne", "03": "Allier", "04": "Alpes-de-Haute-Provence",
    "05": "Hautes-Alpes", "06": "Alpes-Maritimes", "07": "Ardèche", "08": "Ardennes",
    "09": "Ariège", "10": "Aube", "11": "Aude", "12": "Aveyron", "13": "Bouches-du-Rhône",
    "14": "Calvados", "15": "Cantal", "16": "Charente", "17": "Charente-Maritime",
    "18": "Cher", "19": "Corrèze", "21": "Côte-d'Or", "22": "Côtes-d'Armor",
    "23": "Creuse", "24": "Dordogne", "25": "Doubs", "26": "Drôme", "27": "Eure",
    "28": "Eure-et-Loir", "29": "Finistère", "2A": "Corse-du-Sud", "2B": "Haute-Corse",
    "30": "Gard", "31": "Haute-Garonne", "32": "Gers", "33": "Gironde", "34": "Hérault",
    "35": "Ille-et-Vilaine", "36": "Indre", "37": "Indre-et-Loire", "38": "Isère",
    "39": "Jura", "40": "Landes", "41": "Loir-et-Cher", "42": "Loire", "43": "Haute-Loire",
    "44": "Loire-Atlantique", "45": "Loiret", "46": "Lot", "47": "Lot-et-Garonne",
    "48": "Lozère", "49": "Maine-et-Loire", "50": "Manche", "51": "Marne", "52": "Haute-Marne",
    "53": "Mayenne", "54": "Meurthe-et-Moselle", "55": "Meuse", "56": "Morbihan",
    "57": "Moselle", "58": "Nièvre", "59": "Nord", "60": "Oise", "61": "Orne",
    "62": "Pas-de-Calais", "63": "Puy-de-Dôme", "64": "Pyrénées-Atlantiques", "65": "Hautes-Pyrénées",
    "66": "Pyrénées-Orientales", "67": "Bas-Rhin", "68": "Haut-Rhin", "69": "Rhône",
    "70": "Haute-Saône", "71": "Saône-et-Loire", "72": "Sarthe", "73": "Savoie",
    "74": "Haute-Savoie", "75": "Paris", "76": "Seine-Maritime", "77": "Seine-et-Marne",
    "78": "Yvelines", "79": "Deux-Sèvres", "80": "Somme", "81": "Tarn", "82": "Tarn-et-Garonne",
    "83": "Var", "84": "Vaucluse", "85": "Vendée", "86": "Vienne", "87": "Haute-Vienne",
    "88": "Vosges", "89": "Yonne", "90": "Territoire de Belfort", "91": "Essonne",
    "92": "Hauts-de-Seine", "93": "Seine-Saint-Denis", "94": "Val-de-Marne", "95": "Val-d'Oise",
    "974": "La Réunion",
}
