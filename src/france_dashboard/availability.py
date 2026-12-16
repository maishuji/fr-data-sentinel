"""Reviewed public-data availability for migration, government and crime KPIs.

This module describes the public statistical surface, not the existence of
underlying administrative records.  ``not_identified`` means that no
official public output was located in the reviewed source set; it is not
evidence that the field is never collected.
"""

from __future__ import annotations

import pandas as pd

from .countries import COUNTRIES, COUNTRY_GROUPS


AVAILABILITY_REVIEWED_AT = "30 septembre 2026"
ASIAN_AVAILABILITY_REVIEWED_AT = "11 octobre 2026"

AVAILABILITY_STATUSES = {
    "public": {
        "label": "Publié",
        "description": "Tableau, série ou étude officielle publiquement accessible.",
        "color": "#2f7d68",
        "background": "#e8f4ef",
    },
    "public_limited": {
        "label": "Publié, limité",
        "description": "Publié, mais périodique, agrégé ou défini par un indicateur approché.",
        "color": "#8a5a00",
        "background": "#fff4dc",
    },
    "proxy_only": {
        "label": "Indicateur approché seulement",
        "description": "Une variable ou une population proche est publiée, sans mesurer directement la dimension visée.",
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
    "not_reviewed": {
        "label": "Non examiné",
        "description": "Revue absente ou insuffisante pour conclure sur cette dimension ; ne signifie pas indisponible.",
        "color": "#66717d",
        "background": "#eef1f3",
    },
    "not_comparable": {
        "label": "Pas comparable",
        "description": "La catégorie existe, mais sa définition nationale ne permet pas une comparaison directe.",
        "color": "#66717d",
        "background": "#eef1f3",
    },
}

AVAILABILITY_AREAS = {
    "migration_and_labour": {
        "label": "Immigration et marché du travail",
        "description": "Population immigrée, descendants, chômage et accès au service public.",
    },
    "crime_and_linkage": {
        "label": "Sécurité et justice",
        "description": "Délinquance par nationalité, origine ou génération et accès aux appariements.",
    },
    "public_employment": {
        "label": "Emploi public et rémunération",
        "description": "Effectifs publics, distinction fonctionnaire/contractuel et comparaisons salariales.",
    },
    "public_finance": {
        "label": "Finances publiques",
        "description": "Dépenses publiques, rémunération des agents et achats de biens et services.",
    },
    "state_owned_enterprises": {
        "label": "Entreprises contrôlées par l’État",
        "description": "Empreinte des entreprises publiques et limites des comparaisons public/privé.",
    },
}

AVAILABILITY_DIMENSIONS = {
    "first_generation": {
        "area_id": "migration_and_labour",
        "label": "1re génération / né à l’étranger",
        "short_label": "Né à l’étranger",
        "description": "Population née à l’étranger, ou catégorie statistique équivalente.",
    },
    "second_generation": {
        "area_id": "migration_and_labour",
        "label": "2e génération / parents nés à l’étranger",
        "short_label": "2e génération",
        "description": "Personnes nées dans le pays avec un ou plusieurs parents nés à l’étranger, ou catégorie nationale équivalente.",
    },
    "first_generation_unemployment": {
        "area_id": "migration_and_labour",
        "label": "Taux de chômage — né à l’étranger",
        "short_label": "Chômage / 1re gén.",
        "description": "Taux de chômage selon le statut migratoire ou le pays de naissance.",
    },
    "second_generation_unemployment": {
        "area_id": "migration_and_labour",
        "label": "Taux de chômage — 2e génération",
        "short_label": "Chômage / 2e gén.",
        "description": "Taux de chômage des personnes nées dans le pays avec des parents nés à l’étranger.",
    },
    "second_generation_public_service": {
        "area_id": "migration_and_labour",
        "label": "Emploi public — 2e génération",
        "short_label": "Service public / 2e gén.",
        "description": "Part des jeunes actifs de 15 à 34 ans employés dans le service public selon l’origine parentale.",
    },
    "crime_nationality": {
        "area_id": "crime_and_linkage",
        "label": "Délinquance par nationalité",
        "short_label": "Crime / nationalité",
        "description": "Personnes suspectées, mises en cause, condamnées ou victimes ventilées par nationalité.",
    },
    "crime_migration_background": {
        "area_id": "crime_and_linkage",
        "label": "Délinquance par origine / génération",
        "short_label": "Crime / origine",
        "description": "Délinquance ventilée par origine, ascendance, pays de naissance des parents ou migration background.",
    },
    "individual_linkage": {
        "area_id": "crime_and_linkage",
        "label": "Accès aux données individuelles appariées (accès sécurisé)",
        "short_label": "Appariement",
        "description": "Possibilité documentée de relier des données individuelles de population et de justice, sous conditions.",
    },
    "general_government_employment": {
        "area_id": "public_employment",
        "label": "Emploi des administrations publiques / emploi total",
        "short_label": "Emploi public / total",
        "description": "Emploi directement fourni par les administrations publiques rapporté à l’emploi total.",
    },
    "public_private_employment": {
        "area_id": "public_employment",
        "label": "Emploi public / privé",
        "short_label": "Public / privé",
        "description": "Emploi ventilé selon le secteur public ou privé, sans confondre secteur public et statut de fonctionnaire.",
    },
    "civil_servant_share": {
        "area_id": "public_employment",
        "label": "Part des fonctionnaires statutaires",
        "short_label": "Fonctionnaires",
        "description": "Part des agents relevant d’un statut légal spécifique parmi les agents publics.",
    },
    "public_employee_remuneration": {
        "area_id": "public_employment",
        "label": "Rémunération des agents publics",
        "short_label": "Rémunération publique",
        "description": "Rémunération ou coût du travail des agents publics, généralement au niveau de l’administration centrale.",
    },
    "public_private_wage_gap": {
        "area_id": "public_employment",
        "label": "Écart salarial public / privé",
        "short_label": "Écart salarial",
        "description": "Écart de salaire entre secteurs après contrôle de l’âge, du diplôme, du métier, du temps de travail et du lieu.",
    },
    "government_expenditure": {
        "area_id": "public_finance",
        "label": "Dépenses publiques / PIB",
        "short_label": "Dépenses / PIB",
        "description": "Dépenses des administrations publiques rapportées au PIB, y compris transferts et intérêts.",
    },
    "government_compensation": {
        "area_id": "public_finance",
        "label": "Rémunération des agents publics / dépenses",
        "short_label": "Agents / dépenses",
        "description": "Salaires et cotisations employeur des agents publics rapportés aux dépenses publiques.",
    },
    "government_intermediate_consumption": {
        "area_id": "public_finance",
        "label": "Achats publics / dépenses",
        "short_label": "Achats / dépenses",
        "description": "Consommation intermédiaire des administrations, c’est-à-dire les biens et services achetés hors investissement.",
    },
    "state_owned_enterprise_footprint": {
        "area_id": "state_owned_enterprises",
        "label": "Empreinte des entreprises contrôlées par l’État",
        "short_label": "Entreprises publiques",
        "description": "Nombre, emploi, actifs, chiffre d’affaires ou valeur des entreprises contrôlées par l’État.",
    },
    "public_private_enterprise_share": {
        "area_id": "state_owned_enterprises",
        "label": "Part des entreprises publiques / privées",
        "short_label": "Entreprises public / privé",
        "description": "Part des entreprises ou de l’emploi marchand selon le contrôle public ou privé.",
    },
}

AVAILABILITY_SOURCES = {
    "eurostat_migrant_integration": {
        "label": "Eurostat — migrant integration",
        "url": "https://ec.europa.eu/eurostat/web/migration-asylum/migrant-integration/information-data",
        "note": "Les variables de pays de naissance des parents existent dans les sources harmonisées, mais la fréquence, le champ et la précision varient selon le dispositif.",
    },
    "oecd_immigrant_integration": {
        "label": "OCDE — Indicators of Immigrant Integration",
        "url": "https://www.oecd.org/en/data/dashboards/indicators-of-immigrant-integration.html",
        "note": "La base compare les résultats d’immigrés et de descendants dans plus de 40 pays, mais plusieurs indicateurs sont périodiques ou limités aux jeunes.",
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
        "note": "Les recensements et enquêtes ONS mesurent plusieurs indicateurs approchés de l’origine et de la génération, avec des définitions propres au Royaume-Uni.",
    },
    "oecd_government_at_a_glance": {
        "label": "OCDE — Government at a Glance 2025",
        "url": "https://www.oecd.org/en/data/datasets/oecd-government-at-a-glance-database.html",
        "note": "La base couvre l’emploi public, les finances publiques et des indicateurs de représentation; l’emploi public reste défini par les comptes nationaux.",
    },
    "ilostat_public_private": {
        "label": "OIT — ILOSTAT public/private sector employment",
        "url": "https://ilostat.ilo.org/data/",
        "note": "ILOSTAT publie l’emploi par secteur public/privé, mais les catégories et la couverture doivent être vérifiées pays par pays.",
    },
    "eurostat_civil_servants": {
        "label": "Eurostat — rémunération des fonctionnaires",
        "url": "https://ec.europa.eu/eurostat/web/civil-servants-remuneration/database",
        "note": "Les indicateurs ciblent principalement les fonctionnaires de l’administration centrale; ils ne décrivent pas toute la fonction publique.",
    },
    "eurostat_government_finance": {
        "label": "Eurostat — COFOG et finances publiques",
        "url": "https://webgate.ec.europa.eu/eurostat/cache/metadata/en/gov_10a_exp_esms.htm",
        "note": "Les comptes ESA 2010/COFOG permettent de distinguer dépenses, rémunération des agents et consommation intermédiaire.",
    },
    "oecd_soe": {
        "label": "OCDE — State-owned enterprises",
        "url": "https://www.oecd.org/en/publications/ownership-and-governance-of-state-owned-enterprises-2024_395c9956-en/full-report/component-4.html",
        "note": "Les données sur les entreprises publiques existent pour de nombreux pays, mais la couverture des actifs, de l’emploi et du portefeuille varie.",
    },
    "insee_public_employment": {
        "label": "Insee — emploi dans la fonction publique",
        "url": "https://www.insee.fr/fr/statistiques/8732435",
        "note": "La France distingue fonctionnaires, contractuels et autres statuts dans les trois versants de la fonction publique.",
    },
    "insee_public_private_wages": {
        "label": "Insee — salaires public/privé",
        "url": "https://www.insee.fr/fr/statistiques/8386049",
        "note": "La comparaison française contrôle plusieurs caractéristiques, mais les métiers disponibles dans chaque secteur ne sont pas identiques.",
    },
    "insee_soe": {
        "label": "Insee — sociétés contrôlées par l’État",
        "url": "https://www.insee.fr/fr/statistiques/8252208",
        "note": "Le répertoire français mesure les sociétés contrôlées majoritairement par l’État et leurs effectifs.",
    },
    "tw_soe_budget": {
        "label": "DGBAS — budget des entreprises publiques, exercice 110",
        "url": "https://www.dgbas.gov.tw/News_Content.aspx?n=3626&s=103839",
        "note": "Budget prévisionnel central 2021 ; recettes et dépenses, pas un inventaire exhaustif ni des résultats réalisés.",
    },
    "tw_soe_definition": {
        "label": "DGBAS — définition des entreprises publiques",
        "url": "https://www.dgbas.gov.tw/News_Content.aspx?n=3595&s=102935",
        "note": "Entreprises relevant du gouvernement central, notamment avec plus de 50 % du capital central pour les sociétés mixtes de droit commun.",
    },
    "tw_census_nationality": {
        "label": "DGBAS — recensement 2020, tableaux 58 et 60",
        "url": "https://www.stat.gov.tw/News_Content.aspx?Create=1&n=2755&state=1327FD6AD8DCDA52&s=230300&ccms_cs=1&sms=11065",
        "note": "Résidents habituels par nationalité ; la table 60 distingue en emploi et sans travail, pas le chômage des nés à l’étranger.",
    },
    "tw_new_residents_survey": {
        "label": "NIA — enquête 2023 sur les nouveaux résidents (PDF)",
        "url": "https://www.immigration.gov.tw/media/107730/112%E5%B9%B4%E6%96%B0%E4%BD%8F%E6%B0%91%E7%94%9F%E6%B4%BB%E9%9C%80%E6%B1%82%E8%AA%BF%E6%9F%A5%E5%A0%B1%E5%91%8A.pdf",
        "note": "Conjoints étrangers/continentaux ou de Hong Kong et Macao et leurs enfants renseignés ; pas la population entière née à l’étranger ou sa descendance.",
    },
    "tw_npa_suspects": {
        "label": "Police nationale — tableaux statistiques, suspects étrangers par nationalité (table 10)",
        "url": "https://www.npa.gov.tw/ch/app/data/view?module=wg056&id=2217&serno=fbf5a752-9c50-4eb1-a3ac-8d4f7112c70a",
        "note": "Personnes suspectées de nationalité étrangère ; ni condamnations ni taux rapporté à une population compatible.",
    },
    "tw_public_finance": {
        "label": "Ministère des Finances — annuaire 2025, tableau 1-6",
        "url": "https://www.mof.gov.tw/Eng/singlehtml/260?cntId=ccc118dfc0c14b93ab479c94471c1dfb",
        "note": "Dépenses nettes des gouvernements centraux et locaux / PIB, mais pas de toute l’administration publique.",
    },
    "tw_public_finance_glossary": {
        "label": "Ministère des Finances — glossaire du champ des dépenses (PDF)",
        "url": "https://service.mof.gov.tw/public/Data/statistic/Year_Fin_e/114電子書/enhtm/名詞解釋.pdf",
        "note": "La série de l’annuaire n’intègre pas les fonds de sécurité sociale, pourtant inclus dans les administrations publiques.",
    },
    "tw_business_census": {
        "label": "DGBAS — recensement industrie et services 2021, tableau 3",
        "url": "https://www.stat.gov.tw/News_Content.aspx?Create=1&n=2740&state=1327FD6AD8DCDA52&s=233298&ccms_cs=1&sms=11059",
        "note": "Unités d’entreprise et personnes occupées par secteur et type d’organisation publique/privée ; pas toutes les administrations.",
    },
    "tw_business_census_scope": {
        "label": "DGBAS — champ du recensement de l’industrie et des services",
        "url": "https://www.stat.gov.tw/News.aspx?n=2738&sms=11057",
        "note": "Activités énumérées sur le territoire Taiwan–Kinmen–Matsu, avec exclusions sectorielles ; établissements et unités d’entreprise distingués.",
    },
    "jp_foreign_residents": {
        "label": "Agence japonaise d’immigration — résidents étrangers fin 2024",
        "url": "https://www.moj.go.jp/isa/publications/press/13_00052.html",
        "note": "Nationalité et statut de résidence, pas pays de naissance.",
    },
    "jp_npa_visiting_foreigners": {
        "label": "National Police Agency — rapport 2025 sur la criminalité organisée (PDF)",
        "url": "https://www.npa.go.jp/publications/statistics/kikakubunseki/r7jyousei_shuusei.pdf",
        "note": "Interpellations par nationalité parmi les visiting foreigners ; résidents permanents exclus.",
    },
    "jp_npa_remuneration": {
        "label": "National Personnel Authority — rémunérations nationales (PDF)",
        "url": "https://www.jinji.go.jp/content/000004774.pdf",
        "note": "Exemples pour les personnels nationaux, pas l’ensemble des administrations.",
    },
    "jp_national_accounts": {
        "label": "Cabinet Office — National Accounts for 2024",
        "url": "https://www.esri.cao.go.jp/en/sna/data/kakuhou/files/2024/2024annual_report_e.html",
        "note": "Index des comptes 2024 ; les tableaux emploi, GFS, PIB et sociétés sont distincts et leurs périodes doivent être alignées.",
    },
    "jp_sna_employment": {
        "label": "Cabinet Office — comptes 2024, tableau 3 : emplois par secteur institutionnel (XLSX)",
        "url": "https://www.esri.cao.go.jp/en/sna/data/kakuhou/files/2024/tables/2024s3_en.xlsx",
        "note": "Année civile 2024, feuille C.Y(1)Employed ; administrations générales et emploi total, pas une ventilation public/privé des sociétés marchandes.",
    },
    "jp_sna_gfs": {
        "label": "Cabinet Office — comptes 2024, tableau 6-2 : finances publiques GFS (XLSX)",
        "url": "https://www.esri.cao.go.jp/en/sna/data/kakuhou/files/2024/tables/2024s6_2_en.xlsx",
        "note": "Année fiscale 2024, feuille Current & Capital ; dépenses et salaires GFS, use of goods and services non confirmé comme consommation intermédiaire SNA.",
    },
    "jp_sna_gdp_fy": {
        "label": "Cabinet Office — PIB nominal par année fiscale 2024 (XLSX)",
        "url": "https://www.esri.cao.go.jp/en/sna/data/kakuhou/files/2024/tables/2024ffm1n_en.xlsx",
        "note": "PIB nominal fiscal de même période que les comptes GFS ; le PIB de l’année civile 2024 n’est pas un dénominateur interchangeable.",
    },
    "jp_npa_staff": {
        "label": "National Personnel Authority — effectifs et catégories des agents nationaux (PDF)",
        "url": "https://www.jinji.go.jp/content/000004768.pdf",
        "note": "Regular Service et Special Service parmi les agents nationaux FY2026 ; pas une part des titulaires de toutes les administrations.",
    },
    "jp_npa_wage_comparison": {
        "label": "National Personnel Authority — comparaison salariale public/privé 2024 (PDF)",
        "url": "https://www.jinji.go.jp/content/000006281.pdf",
        "note": "Différentiel de rémunération dans un champ d’enquête sélectionné ; pas l’écart ajusté national selon âge, diplôme, métier, temps de travail et lieu.",
    },
    "kr_migration_background": {
        "label": "MODS — Population with a Migration Background in 2024",
        "url": "https://mods.go.kr/board.es?mid=a20101000000&bid=11739&act=view&list_no=443044",
        "note": "Le communiqué 2024 compte 2,715 millions de personnes issues de l’immigration et 14,0 % dans la catégorie second generation ; il n’explicite pas le lieu de naissance des parents.",
    },
    "kr_immigrant_labour": {
        "label": "MODS — 2025 Survey on Immigrants’ Living Conditions and Labour Force",
        "url": "https://mods.go.kr/board.es?mid=a20105030000&bid=11733&act=view&list_no=443413",
        "note": "Résidents étrangers et naturalisés récents, pas l’ensemble des personnes nées à l’étranger.",
    },
    "kr_crime_nationality": {
        "label": "Parquet coréen — 2025 Statistical Analysis on Crime, tableau 3-1-6-A (PDF)",
        "url": "https://www.spo.go.kr/common/files/Download.do?cfIdx=CF00000448&cfGroup=COMMON&cfRename=2bde417e-a8d4-4652-92cc-8fdb5bf17643.zip",
        "note": "Tableau p. 521 : fiches de suspects de 2024 selon la nationalité ; ni condamnations ni personnes distinctes dédupliquées.",
    },
    "kr_crime_methodology": {
        "label": "Parquet coréen — 2025 Statistical Analysis on Crime, notes méthodologiques (PDF)",
        "url": "https://www.spo.go.kr/common/files/Download.do?cfIdx=CF00000443&cfGroup=COMMON&cfRename=62cdae0a-7a0d-42e1-9a8c-9ea79bbd236b.zip",
        "note": "Fiches de suspects saisies et validées en 2024, personnes physiques ; le millésime ne désigne pas nécessairement l’année des faits.",
    },
    "kr_alio_employees": {
        "label": "ALIO — effectifs des organismes publics",
        "url": "https://alio.go.kr/statistics/employeeStatues.do",
        "note": "Effectifs des organismes publics désignés, avec une catégorie entreprises publiques ; hors administrations non désignées.",
    },
    "kr_alio_definition": {
        "label": "ALIO — définition des organismes publics désignés",
        "url": "https://alio.go.kr/guide/publicAgencyStatus.do",
        "note": "Périmètre institutionnel désigné chaque année, pas un recensement de toutes les sociétés contrôlées.",
    },
    "cn_general_government": {
        "label": "Ministère chinois des Finances — General Government Operations",
        "url": "https://www.mof.gov.cn/en/data/202309/t20230915_3907533.htm",
        "note": "Ligne Expenditure 2022 : 37 835,8 milliards CNY, quatre budgets consolidés ; pas de ratio au PIB ni de ventilation salaires/consommation intermédiaire.",
    },
    "cn_gdp_2022": {
        "label": "NBS — communiqué économique 2022, PIB nominal et notes 1–2",
        "url": "https://www.stats.gov.cn/english/PressRelease/202302/t20230227_1918979.html",
        "note": "PIB 2022 préliminaire de 121 020,7 milliards CNY, à prix courants ; hors Hong Kong, Macao et Taiwan.",
    },
    "cn_gdp_2022_final": {
        "label": "NBS — vérification finale du PIB nominal 2022, tableau annexe 1",
        "url": "https://www.stats.gov.cn/sj/zxfb/202312/t20231229_1946058.html",
        "note": "PIB 2022 à prix courants : 1 204 724 centaines de millions CNY, soit 120 472,4 milliards CNY ; hors Hong Kong, Macao et Taiwan (annexe 2, section 1.2.2).",
    },
    "cn_census_foreign_nationals": {
        "label": "NBS — 7e recensement, communiqué n° 8",
        "url": "https://www.stats.gov.cn/sj/tjgb/rkpcgb/qgrkpcgb/202302/t20230206_1902008.html",
        "note": "Ressortissants étrangers et résidents de Hong Kong, Macao et Taiwan sur le continent ; pas personnes nées à l’étranger.",
    },
}


def _entry(status: str, detail: str, *source_ids: str) -> dict[str, object]:
    if status not in AVAILABILITY_STATUSES:
        raise ValueError(f"Unknown availability status: {status}")
    return {"status": status, "detail": detail, "source_ids": tuple(source_ids)}


COMMON_PROFILE = {
    "first_generation_unemployment": _entry("public", "Eurostat et l’OCDE publient des taux de chômage par pays de naissance ou statut migratoire.", "eurostat_migrant_integration", "oecd_immigrant_integration"),
    "second_generation_unemployment": _entry("public_limited", "Disponible dans des enquêtes et comparaisons OCDE/Eurostat, mais souvent par âge, période ou module d’enquête.", "eurostat_migrant_integration", "oecd_immigrant_integration"),
    "second_generation_public_service": _entry("public_limited", "L’OCDE publie une part des jeunes employés dans le service public par origine parentale; ce n’est pas une série annuelle pour toute la population active.", "oecd_immigrant_integration"),
    "general_government_employment": _entry("public", "L’OCDE publie l’emploi des administrations générales rapporté à l’emploi total selon les comptes nationaux.", "oecd_government_at_a_glance"),
    "public_private_employment": _entry("public_limited", "ILOSTAT fournit l’emploi public/privé, mais les concepts de secteur et la couverture doivent être vérifiés avant comparaison.", "ilostat_public_private"),
    "public_employee_remuneration": _entry("public_limited", "Des séries de rémunération ou de coût du travail existent, mais l’indicateur européen cible surtout l’administration centrale.", "eurostat_civil_servants", "oecd_government_at_a_glance"),
    "public_private_wage_gap": _entry("not_identified", "Aucun écart salarial public/privé ajusté et harmonisé n’a été retenu dans la revue commune; des études nationales peuvent exister.", "oecd_government_at_a_glance"),
    "government_expenditure": _entry("public", "Les comptes publics publient les dépenses totales rapportées au PIB ou aux dépenses totales.", "eurostat_government_finance", "oecd_government_at_a_glance"),
    "government_compensation": _entry("public", "La rémunération des agents comprend salaires et cotisations employeur dans les comptes nationaux.", "eurostat_government_finance", "oecd_government_at_a_glance"),
    "government_intermediate_consumption": _entry("public", "La consommation intermédiaire mesure les biens et services achetés par les administrations hors investissement.", "eurostat_government_finance", "oecd_government_at_a_glance"),
    "state_owned_enterprise_footprint": _entry("public_limited", "L’OCDE documente les entreprises publiques dans de nombreux pays, mais les portefeuilles et les variables publiées ne sont pas uniformes.", "oecd_soe"),
    "public_private_enterprise_share": _entry("not_identified", "Aucune part public/privé des entreprises entièrement harmonisée n’a été retenue; les statistiques d’entreprises excluent notamment plusieurs activités non marchandes.", "oecd_soe", "ilostat_public_private"),
}

AVAILABILITY_PROFILES = {
    "FR": {
        **COMMON_PROFILE,
        "first_generation": _entry("public", "Insee publie annuellement les personnes immigrées et étrangères, avec une rupture de série récente.", "insee_population"),
        "second_generation": _entry("public_limited", "Insee mesure les descendants d’immigrés par enquête et par origine, mais pas comme une ventilation administrative annuelle de la délinquance.", "insee_second_generation", "eurostat_migrant_integration"),
        "crime_nationality": _entry("public", "Le SSMSI publie des personnes mises en cause et des victimes selon la nationalité, avec des cellules masquées.", "ssmsi_nationality"),
        "crime_migration_background": _entry("not_identified", "La publication publique examinée ne croise pas les faits enregistrés avec le pays de naissance des parents ou la 2e génération.", "ssmsi_nationality"),
        "individual_linkage": _entry("restricted", "Aucun appariement individuel public courant n’a été identifié dans la revue; la protection des données et le secret statistique limitent la diffusion.", "insee_second_generation", "ssmsi_nationality"),
        "civil_servant_share": _entry("public", "Insee distingue fonctionnaires, militaires, contractuels et autres statuts dans les trois versants de la fonction publique.", "insee_public_employment"),
        "public_private_wage_gap": _entry("public", "Insee publie une comparaison public/privé ajustée pour plusieurs caractéristiques et le volume annuel de travail.", "insee_public_private_wages"),
        "state_owned_enterprise_footprint": _entry("public", "Insee recense les sociétés contrôlées majoritairement par l’État, leur emploi et leur activité.", "insee_soe"),
        "public_private_enterprise_share": _entry("public", "Le répertoire Insee permet une mesure nationale des sociétés contrôlées par l’État; elle n’est pas directement internationale.", "insee_soe"),
    },
    "DE": {
        **COMMON_PROFILE,
        "first_generation": _entry("public", "Les statistiques européennes et nationales publient le lieu de naissance et la nationalité.", "eurostat_migrant_integration"),
        "second_generation": _entry("public_limited", "Les enquêtes harmonisées permettent d’identifier la génération, mais avec un champ et une fréquence moins directs qu’un registre de population.", "eurostat_migrant_integration"),
        "crime_nationality": _entry("public", "Le BKA publie la PKS par nationalité et motif de séjour.", "bka_nationality"),
        "crime_migration_background": _entry("not_identified", "La table PKS examinée ne fournit pas le croisement public avec le pays de naissance des parents.", "bka_nationality"),
        "individual_linkage": _entry("restricted", "Un appariement public récurrent n’a pas été identifié dans les sorties examinées.", "bka_nationality", "eurostat_migrant_integration"),
        "civil_servant_share": _entry("public_limited", "Une distinction existe dans les sources de gestion publique, mais les périmètres de fonctionnaire et d’administration centrale restent spécifiques.", "oecd_government_at_a_glance"),
    },
    "NL": {
        **COMMON_PROFILE,
        "first_generation": _entry("public", "CBS publie le lieu de naissance, la nationalité et des catégories de migration background.", "cbs_population"),
        "second_generation": _entry("public", "CBS distingue la naissance de la personne et celle des parents dans ses catégories de migration background.", "cbs_population"),
        "crime_nationality": _entry("public", "CBS publie des enregistrements de suspects par nationalité et groupe d’infraction.", "cbs_migration_background"),
        "crime_migration_background": _entry("public", "CBS publie des suspects par migration background, âge, sexe et groupe d’infraction.", "cbs_migration_background"),
        "individual_linkage": _entry("restricted", "Les tableaux agrégés sont publics; l’accès aux microdonnées et aux appariements relève d’un cadre séparé.", "cbs_migration_background"),
        "civil_servant_share": _entry("public_limited", "Les sources internationales couvrent l’emploi public, mais le statut de fonctionnaire n’est pas une catégorie parfaitement équivalente.", "oecd_government_at_a_glance"),
    },
    "SE": {
        **COMMON_PROFILE,
        "first_generation": _entry("public", "Les statistiques de population utilisent le pays de naissance et la nationalité.", "eurostat_migrant_integration"),
        "second_generation": _entry("public", "Statistics Sweden et Brå utilisent des groupes fondés sur le pays de naissance des parents.", "bra_background", "eurostat_migrant_integration"),
        "crime_nationality": _entry("proxy_only", "Les sources examinées privilégient la classification native/non-native background plutôt qu’une série comparable par nationalité.", "bra_background"),
        "crime_migration_background": _entry("public_limited", "Brå publie des études et enquêtes officielles par background, mais pas une série annuelle harmonisée comparable à un tableau de registre.", "bra_background"),
        "individual_linkage": _entry("restricted", "L’étude Brå repose sur des données de registres; l’appariement individuel n’est pas diffusé comme tableau public courant.", "bra_background"),
        "civil_servant_share": _entry("not_comparable", "La Suède distingue peu une catégorie statutaire de fonctionnaires comparable au modèle français.", "oecd_government_at_a_glance"),
    },
    "DK": {
        **COMMON_PROFILE,
        "first_generation": _entry("public", "Statistics Denmark publie les immigrants par origine, pays de naissance et caractéristiques démographiques.", "dst_population"),
        "second_generation": _entry("public", "Les registres distinguent explicitement immigrants, descendants et personnes d’origine danoise.", "dst_population"),
        "crime_nationality": _entry("public", "Les statistiques de condamnations comprennent la nationalité et le pays d’origine.", "dst_crime"),
        "crime_migration_background": _entry("public", "Les statistiques de condamnations comprennent l’ancestry, dont immigrant, descendant et origine danoise.", "dst_crime"),
        "individual_linkage": _entry("restricted", "Les fichiers individuels et l’accès recherche sont documentés séparément des tables publiques.", "dst_access"),
        "civil_servant_share": _entry("not_comparable", "Le Danemark distingue peu une catégorie statutaire de fonctionnaires comparable au modèle français.", "oecd_government_at_a_glance"),
    },
    "GB": {
        **COMMON_PROFILE,
        "first_generation": _entry("public_limited", "Les recensements et enquêtes mesurent le pays de naissance, avec des découpages propres au Royaume-Uni.", "uk_ons_population"),
        "second_generation": _entry("public_limited", "Les catégories d’ethnicité et les variables de naissance des parents sont des indicateurs approchés, pas une définition unique de 2e génération.", "uk_ons_population"),
        "crime_nationality": _entry("proxy_only", "La publication pénale examinée est ventilée par ethnicité; cela ne remplace pas une ventilation par génération migratoire.", "uk_moj_ethnicity"),
        "crime_migration_background": _entry("public_limited", "Le ministère publie des résultats par ethnicité dans la justice pénale, mais le concept n’est pas harmonisé avec les catégories françaises.", "uk_moj_ethnicity"),
        "individual_linkage": _entry("restricted", "Les sorties publiques examinées ne constituent pas un appariement individuel ouvert entre génération et crime.", "uk_moj_ethnicity"),
        "first_generation_unemployment": _entry("public_limited", "L’OCDE couvre le Royaume-Uni, mais la série doit être vérifiée avec les découpages propres à l’ONS.", "oecd_immigrant_integration", "uk_ons_population"),
        "civil_servant_share": _entry("public_limited", "Le Royaume-Uni publie des informations de Civil Service, mais ce périmètre ne couvre pas toutes les administrations publiques.", "oecd_government_at_a_glance"),
        "government_expenditure": _entry("public_limited", "Les indicateurs OCDE existent; la ventilation COFOG Eurostat n’est pas celle d’un État membre actuel.", "oecd_government_at_a_glance"),
        "government_compensation": _entry("public_limited", "Une mesure par comptes nationaux existe, mais la définition doit rester celle de l’OCDE.", "oecd_government_at_a_glance"),
        "government_intermediate_consumption": _entry("public_limited", "Une mesure par comptes nationaux existe, mais la définition doit rester celle de l’OCDE.", "oecd_government_at_a_glance"),
    },
}

ASIAN_PROFILE_FINDINGS = {
    "TW": {
        "first_generation": _entry(
            "proxy_only", "Le recensement 2020 dénombre 919 419 résidents habituels de nationalité non ROC (table 58) ; la nationalité ne donne ni le lieu de naissance ni les personnes naturalisées.",
            "tw_census_nationality",
        ),
        "second_generation": _entry(
            "proxy_only", "L’enquête NIA 2023 renseigne 17 222 enfants des conjoints « nouveaux résidents » interrogés ; elle ne vérifie ni la naissance des enfants à Taiwan ni celle des parents, et ne couvre pas tous les descendants.",
            "tw_new_residents_survey",
        ),
        "first_generation_unemployment": _entry(
            "proxy_only", "L’enquête NIA de juin 2023 publie 1,4 % de chômage parmi les conjoints « nouveaux résidents » actifs interrogés (10 430 répondants au total), pas parmi l’ensemble des personnes nées à l’étranger ; 1,0 % des répondants sont sans emploi.",
            "tw_new_residents_survey",
        ),
        "crime_nationality": _entry(
            "public_limited", "La police publie les suspects étrangers par nationalité (table 10 : 11 186 en 2025). Il s’agit de personnes suspectées, pas de condamnations ni d’un taux pour tous les résidents : le dénominateur de population comparable manque.",
            "tw_npa_suspects",
        ),
        "crime_migration_background": _entry(
            "proxy_only", "La table policière 10 ventile les suspects étrangers par nationalité ; elle ne donne ni l’ascendance, ni le pays de naissance des parents, ni la génération des suspects, y compris de nationalité ROC.",
            "tw_npa_suspects",
        ),
        "public_private_employment": _entry(
            "public_limited", "Le recensement 2021 de l’industrie et des services distingue les effectifs des unités d’entreprise par type d’organisation publique/privée (table 3) ; il ne mesure pas tous les emplois des administrations ni l’emploi total de Taiwan.",
            "tw_business_census", "tw_business_census_scope",
        ),
        "government_expenditure": _entry(
            "proxy_only", "L’annuaire 2025 publie 14,5 % du PIB pour les dépenses nettes des gouvernements centraux et locaux (table 1-6, comptes définitifs) ; les fonds de sécurité sociale sont exclus du numérateur, donc ce n’est pas le ratio de toutes les administrations publiques.",
            "tw_public_finance", "tw_public_finance_glossary",
        ),
        "state_owned_enterprise_footprint": _entry(
            "public_limited", "Le recensement 2021 de l’industrie et des services relève 68 sociétés classées publiques et 114 261 personnes occupées (table 3) ; séparément, la DGBAS publie des budgets d’entreprises centrales, non des résultats réalisés. Champs et critères de contrôle non interchangeables.",
            "tw_business_census", "tw_soe_budget", "tw_soe_definition",
        ),
        "public_private_enterprise_share": _entry(
            "public_limited", "Le recensement 2021 (table 3) ventile les sociétés classées publiques (68) et privées (596 613) dans l’industrie et les services ; une part peut être calculée dans ce seul champ, pas pour toutes les entreprises ni selon un seuil de contrôle vérifié.",
            "tw_business_census", "tw_business_census_scope",
        ),
    },
    "JP": {
        "first_generation": _entry(
            "proxy_only", "L’agence d’immigration publie 3 768 977 résidents de nationalité étrangère fin 2024 ; la nationalité ne mesure pas le lieu de naissance et omet les naturalisés.",
            "jp_foreign_residents",
        ),
        "crime_nationality": _entry(
            "public_limited", "La police ventile par nationalité les affaires élucidées et personnes interpellées parmi les « visiting foreigners » en 2025 ; les résidents permanents sont exclus. Ce n’est ni l’ensemble des infractions ni un taux pour tous les résidents.",
            "jp_npa_visiting_foreigners",
        ),
        "crime_migration_background": _entry(
            "proxy_only", "Le rapport de police ventile par nationalité les interpellations de « visiting foreigners » ; il ne croise ni pays de naissance des parents ni génération et exclut notamment les résidents permanents.",
            "jp_npa_visiting_foreigners",
        ),
        "general_government_employment": _entry(
            "public", "Les comptes nationaux mesurent 4,23 millions d’emplois des administrations générales sur 69,284 millions d’emplois au total en année civile 2024 (table 3, même unité) ; ne pas confondre avec la branche « administration publique ».",
            "jp_sna_employment",
        ),
        "public_private_employment": _entry(
            "proxy_only", "Le tableau 3 des comptes 2024 distingue emplois des administrations, producteurs marchands et organismes sans but lucratif ; les producteurs marchands comprennent aussi des sociétés publiques, pas uniquement le secteur privé.",
            "jp_sna_employment",
        ),
        "civil_servant_share": _entry(
            "proxy_only", "La National Personnel Authority distingue environ 295 000 agents « Regular Service » sur 593 000 agents nationaux (FY2026), mais pas la part des titulaires statutaires parmi tous les agents publics, notamment locaux.",
            "jp_npa_staff",
        ),
        "public_employee_remuneration": _entry(
            "public_limited", "La National Personnel Authority publie des exemples de rémunération des personnels nationaux selon le profil, pas la moyenne de tous les agents des administrations locales et centrales ni toutes les indemnités.",
            "jp_npa_remuneration",
        ),
        "public_private_wage_gap": _entry(
            "proxy_only", "La comparaison NPA 2024 publie un différentiel mensuel public/privé de 11 183 JPY (2,76 %) sur son champ de comparaison, pas un écart ajusté couvrant âge, diplôme, métier, temps de travail et lieu pour tous les agents.",
            "jp_npa_wage_comparison",
        ),
        "government_expenditure": _entry(
            "public_limited", "Les comptes GFS (table 6-2) donnent pour l’année fiscale 2024 241 468,5 milliards JPY de charges et 3 175,1 d’acquisitions nettes d’actifs non financiers ; le PIB fiscal est 642 414,7. Le ratio dépenses élargies/PIB est calculable (~38,1 %), non publié tel quel.",
            "jp_sna_gfs", "jp_sna_gdp_fy",
        ),
        "government_compensation": _entry(
            "public_limited", "Les comptes GFS donnent 30 877,8 milliards JPY de rémunération des salariés en FY2024 (table 6-2) ; la part des dépenses est calculable avec le même total (charges + acquisitions nettes), pas fournie directement ; les sous-lignes salaires/cotisations ne sont pas renseignées.",
            "jp_sna_gfs",
        ),
        "government_intermediate_consumption": _entry(
            "proxy_only", "Le GFS 2024 publie 25 140 milliards JPY de « Use of goods and services » hors FISIM (table 6-2), mais son équivalence exacte avec la consommation intermédiaire SNA des administrations n’est pas vérifiée ; la consommation de capital fixe est distincte.",
            "jp_sna_gfs",
        ),
        "state_owned_enterprise_footprint": _entry(
            "public_limited", "Les comptes nationaux 2024 distinguent les comptes de sociétés publiques ; leurs flux ne constituent pas un décompte exhaustif des sociétés contrôlées ni une part de l’emploi marchand.",
            "jp_national_accounts",
        ),
    },
    "KR": {
        "first_generation": _entry(
            "proxy_only", "L’enquête 2025 couvre les résidents étrangers et les naturalisés récents, pas toutes les personnes nées à l’étranger ; nationalité et lieu de naissance diffèrent.",
            "kr_immigrant_labour",
        ),
        "second_generation": _entry(
            "proxy_only", "Le communiqué MODS 2024 classe 14,0 % des 2,715 millions de personnes issues de l’immigration comme « second generation » (pas 14,0 % de la population totale) ; le PDF ne précise pas le lieu de naissance des parents ni celui des enfants.",
            "kr_migration_background",
        ),
        "first_generation_unemployment": _entry(
            "proxy_only", "L’enquête 2025 donne 6,4 % de chômage pour les résidents étrangers et 4,7 % pour les naturalisés récents : la naturalisation récente ne définit pas les personnes nées à l’étranger.",
            "kr_immigrant_labour",
        ),
        "crime_nationality": _entry(
            "public_limited", "Le parquet publie pour 2024 (2025 Statistical Analysis on Crime, tableau 3-1-6-A, p. 521) 36 609 fiches de suspects étrangers sur 1 405 185 fiches de suspects, ventilées par nationalité ; ce ne sont ni des condamnations ni des personnes distinctes dédupliquées. La part de 2,6 % porte sur les fiches, pas sur la population résidente ; année de validation, pas nécessairement année des faits. Aucune ventilation par origine ou génération.",
            "kr_crime_nationality", "kr_crime_methodology",
        ),
        "state_owned_enterprise_footprint": _entry(
            "public_limited", "ALIO compte 143 850 personnes en poste dans les organismes classés entreprises publiques fin juin 2026 ; sa désignation annuelle ne couvre pas toutes les administrations ni toutes les sociétés contrôlées.",
            "kr_alio_employees", "kr_alio_definition",
        ),
    },
    "CN": {
        "first_generation": _entry(
            "proxy_only", "Le 7e recensement publié par le NBS compte les ressortissants étrangers et les résidents de Hong Kong, Macao et Taiwan sur le continent ; leur nationalité/origine n’établit pas le lieu de naissance. Les chiffres officiels n’ont pas été vérifiés indépendamment dans cet audit.",
            "cn_census_foreign_nationals",
        ),
        "government_expenditure": _entry(
            "public_limited", "En 2022, la ligne Expenditure des quatre budgets consolidés du ministère des Finances est de 37 835,8 milliards CNY ; le PIB nominal NBS vérifié en décembre 2023 est de 120 472,4 milliards CNY (hors Hong Kong, Macao et Taiwan), contre 121 020,7 milliards préliminaires. Leur quotient indicatif est de 31,4 %, non publié comme ratio officiel ; ces chiffres produits par l’État chinois n’ont pas été vérifiés indépendamment ici. Le périmètre territorial du tableau de dépenses n’est pas précisé ; vérifier éventuelles révisions ultérieures, périmètres comptables et sources externes avant comparaison.",
            "cn_general_government", "cn_gdp_2022_final", "cn_gdp_2022",
        ),
    },
}

for _country_code, _findings in ASIAN_PROFILE_FINDINGS.items():
    AVAILABILITY_PROFILES[_country_code] = {
        **{
            dimension_id: _entry(
                "not_reviewed",
                "La revue reste insuffisante pour conclure sur la disponibilité publique de cette dimension pour ce pays.",
            )
            for dimension_id in AVAILABILITY_DIMENSIONS
        },
        **_findings,
    }

AVAILABILITY_COUNTRIES = tuple(AVAILABILITY_PROFILES)
AVAILABILITY_REGION_CODES = {
    region: tuple(code for code in AVAILABILITY_COUNTRIES if code in country_codes)
    for region, country_codes in COUNTRY_GROUPS.items()
}


def _country_name(country_code: str) -> str:
    if country_code in COUNTRIES:
        return COUNTRIES[country_code]["display_name"]
    if country_code == "DK":
        return "Denmark"
    raise KeyError(f"Unknown availability country code: {country_code}")


def availability_area_options() -> list[dict[str, str]]:
    """Return the KPI-family selector in a stable order."""
    return [
        {"label": definition["label"], "value": area_id, "title": definition["label"]}
        for area_id, definition in AVAILABILITY_AREAS.items()
    ]


def availability_country_options(region: str = "all") -> list[dict[str, str]]:
    """Return reviewed countries grouped by the existing country registry."""
    if region == "all":
        codes = AVAILABILITY_COUNTRIES
    else:
        group_codes = AVAILABILITY_REGION_CODES.get(region, COUNTRY_GROUPS.get(region, ()))
        codes = tuple(code for code in AVAILABILITY_COUNTRIES if code in group_codes)
    return [{"label": _country_name(code), "value": code, "title": _country_name(code)} for code in codes]


def default_availability_country_codes(region: str = "all") -> list[str]:
    """Select all reviewed countries in the requested region."""
    return [option["value"] for option in availability_country_options(region)]


def availability_dimension_options(area_id: str | None = None) -> list[dict[str, str]]:
    """Return the KPI selector, optionally filtered to one family."""
    dimensions = (
        (dimension_id, definition)
        for dimension_id, definition in AVAILABILITY_DIMENSIONS.items()
        if area_id is None or definition["area_id"] == area_id
    )
    return [{"label": definition["label"], "value": dimension_id, "title": definition["label"]} for dimension_id, definition in dimensions]


def availability_rows(
    country_codes: list[str] | tuple[str, ...] | None = None,
    dimension_id: str | None = None,
    area_id: str | None = None,
) -> pd.DataFrame:
    """Flatten the reviewed availability contract for tables and downloads."""
    selected = tuple(country_codes) if country_codes else AVAILABILITY_COUNTRIES
    unknown = set(selected) - set(AVAILABILITY_COUNTRIES)
    if unknown:
        raise KeyError(f"Unknown availability country codes: {sorted(unknown)}")
    if area_id is not None and area_id not in AVAILABILITY_AREAS:
        raise KeyError(f"Unknown availability area: {area_id}")
    if dimension_id is not None and dimension_id not in AVAILABILITY_DIMENSIONS:
        raise KeyError(f"Unknown availability dimension: {dimension_id}")
    dimensions = [
        current_dimension
        for current_dimension, definition in AVAILABILITY_DIMENSIONS.items()
        if (dimension_id is None or current_dimension == dimension_id)
        and (area_id is None or definition["area_id"] == area_id)
    ]
    records = []
    for country_code in AVAILABILITY_COUNTRIES:
        if country_code not in selected:
            continue
        for current_dimension in dimensions:
            entry = AVAILABILITY_PROFILES[country_code][current_dimension]
            source_ids = entry["source_ids"]
            records.append(
                {
                    "country_code": country_code,
                    "country_name": _country_name(country_code),
                    "area_id": AVAILABILITY_DIMENSIONS[current_dimension]["area_id"],
                    "area_label": AVAILABILITY_AREAS[AVAILABILITY_DIMENSIONS[current_dimension]["area_id"]]["label"],
                    "dimension_id": current_dimension,
                    "dimension_label": AVAILABILITY_DIMENSIONS[current_dimension]["label"],
                    "status": entry["status"],
                    "status_label": AVAILABILITY_STATUSES[entry["status"]]["label"],
                    "detail": entry["detail"],
                    "source_ids": ";".join(source_ids),
                    "source_labels": "; ".join(AVAILABILITY_SOURCES[source_id]["label"] for source_id in source_ids),
                    "source_urls": ";".join(AVAILABILITY_SOURCES[source_id]["url"] for source_id in source_ids),
                }
            )
    return pd.DataFrame(records)


def availability_status_counts(
    country_codes: list[str] | tuple[str, ...] | None = None,
    area_id: str | None = None,
) -> pd.DataFrame:
    """Return one stacked-bar record per country and status."""
    rows = availability_rows(country_codes, area_id=area_id)
    return (
        rows.groupby(["country_code", "country_name", "status", "status_label"], as_index=False)
        .size()
        .rename(columns={"size": "count"})
    )
