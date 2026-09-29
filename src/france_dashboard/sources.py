"""Authoritative source registry and Eurostat API query definitions."""

INTERNATIONAL_DOWNLOADS = {
    "imf_weo": {
        "url": "https://data.imf.org/-/media/iData/External-Storage/Documents/2F78EE59F79143A7921E5E203D3AAA80/en/WEOApr2026all.xlsx",
        "dataset_url": "https://data.imf.org/Datasets/WEO",
        "publisher": "International Monetary Fund",
        "license": "IMF terms of use; see the dataset page",
        "filename": "WEOApr2026all.xlsx",
        "fallback": "imf_weo/WEOApr2026all.xlsx",
        "release": "2026-04",
    },
    "unesco_uis_sdg": {
        "url": "https://download.uis.unesco.org/bdds/202602/SDG.zip",
        "dataset_url": "https://databrowser.uis.unesco.org/resources/bulk",
        "publisher": "UNESCO Institute for Statistics",
        "license": "UIS terms of use; see the dataset page",
        "filename": "SDG.zip",
        "fallback": "unesco_uis_sdg/SDG.zip",
        "release": "2026-02",
    },
    "oecd_pisa_2025": {
        "url": "https://www.oecd.org/content/dam/oecd/en/publications/reports/2026/09/pisa-2025-results-volume-i_5265bfb1/73451bc5-en.pdf",
        "dataset_url": "https://www.oecd.org/en/data/datasets/pisa-2025-database.html",
        "publisher": "Organisation for Economic Co-operation and Development",
        "license": "OECD terms of use; see the dataset page",
        "filename": "pisa_2025_results_volume_i.pdf",
        "fallback": "oecd_pisa_2025/pisa_2025_results_volume_i.pdf",
        "release": "2026-09",
    },
    "ilostat_unemployment": {
        "url": "https://sdmx.ilo.org/rest/data/ILO,DF_UNE_5EAP_SEX_AGE_RT/FRA+DEU+ITA+ESP+GBR+BEL+NLD+SWE+CHE+POL+TWN+JPN+KOR+CHN.....?format=csvfile",
        "dataset_url": "https://ilostat.ilo.org/data/?cat_mode=database",
        "publisher": "International Labour Organization",
        "license": "ILO terms of use; see the dataset page",
        "filename": "ilostat_unemployment.csv",
        "fallback": "ilostat_unemployment.csv",
        "release": "2026-09; 19th ICLS",
    },
    "ilostat_employment": {
        "url": "https://sdmx.ilo.org/rest/data/ILO,DF_EMP_5WAP_SEX_AGE_RT/FRA+DEU+ITA+ESP+GBR+BEL+NLD+SWE+CHE+POL+TWN+JPN+KOR+CHN.....?format=csvfile",
        "dataset_url": "https://ilostat.ilo.org/data/?cat_mode=database",
        "publisher": "International Labour Organization",
        "license": "ILO terms of use; see the dataset page",
        "filename": "ilostat_employment.csv",
        "fallback": "ilostat_employment.csv",
        "release": "2026-09; 19th ICLS",
    },
}


RAW_DOWNLOADS = {
    "insee_immigrant_population_2026": {
        "url": "https://www.insee.fr/fr/statistiques/fichier/3633212/Essentiel_Immigres-Etrangers_donnees.xlsx",
        "dataset_url": "https://www.insee.fr/fr/statistiques/3633212",
        "publisher": "Insee",
        "license": "Conditions de réutilisation Insee (voir la page source)",
        "filename": "insee_immigres_etrangers_juin_2026.xlsx",
        "fallback": "insee_immigres_etrangers_juin_2026.xlsx",
        "release": "2026-06; estimations to 2025",
    },
    "interior_first_titles_2023": {
        "url": "https://www.data.gouv.fr/api/1/datasets/r/c94fe165-fdc3-4dbe-b2ab-698f60daf574",
        "dataset_url": "https://www.data.gouv.fr/datasets/titres-de-sejour-publication-du-27-juin-2024",
        "publisher": "Ministère de l’Intérieur — DSED",
        "license": "Licence Ouverte / Open Licence 2.0",
        "filename": "admission_motif_juin_2024.csv",
        "fallback": "admission_motif_juin_2024.csv",
        "release": "2024-06",
    },
    "interior_valid_titles_2023": {
        "url": "https://www.data.gouv.fr/api/1/datasets/r/09683b68-0519-44d6-aa0a-30b1cdeab144",
        "dataset_url": "https://www.data.gouv.fr/datasets/titres-de-sejour-publication-du-27-juin-2024",
        "publisher": "Ministère de l’Intérieur — DSED",
        "license": "Licence Ouverte / Open Licence 2.0",
        "filename": "stock_titres_valides_juin_2024.csv",
        "fallback": "stock_titres_valides_juin_2024.csv",
        "release": "2024-06",
    },
    "interior_titles_2025": {
        "url": "https://www.immigration.interieur.gouv.fr/sites/dgef/files/medias/documents/2026-06/Les%20titres%20de%20s%C3%A9jour%20au%2030%20juin%202026.xlsx",
        "dataset_url": "https://www.immigration.interieur.gouv.fr/documentation/etudes-et-statistiques/titres-de-sejour-en-2025-protections-subsidiaires-ont-plus-que-double.html",
        "publisher": "Ministère de l’Intérieur — DGEF/DSED",
        "license": "Licence Ouverte / Open Licence 2.0",
        "filename": "titres_sejour_2025.xlsx",
        "fallback": "interior_titles_2025/titres_sejour_2025.xlsx",
        "release": "2026-06; 2025 provisoire; couverture élargie aux ressortissants britanniques",
    },
    "ssmsi_victims_characteristics_2026": {
        "url": "https://www.data.gouv.fr/api/1/datasets/r/80756b55-7c13-4609-80f6-a6655d228c6f",
        "dataset_url": "https://www.data.gouv.fr/datasets/principales-caracteristiques-des-victimes-enregistrees-et-des-mis-en-cause-pour-des-infractions-elucidees-par-la-police-et-la-gendarmerie-nationales",
        "publisher": "Ministère de l’Intérieur — SSMSI",
        "license": "Licence Ouverte / Open Licence 2.0",
        "filename": "ssmsi_victimes_caracteristiques_2026.xlsx",
        "fallback": "ssmsi_victimes_caracteristiques_2026.xlsx",
        "release": "2026-01-29; années 2016–2025",
    },
    "ssmsi_suspects_characteristics_2026": {
        "url": "https://www.data.gouv.fr/api/1/datasets/r/dedf224c-b2a3-4f27-a4d2-7de4108ae29d",
        "dataset_url": "https://www.data.gouv.fr/datasets/principales-caracteristiques-des-victimes-enregistrees-et-des-mis-en-cause-pour-des-infractions-elucidees-par-la-police-et-la-gendarmerie-nationales",
        "publisher": "Ministère de l’Intérieur — SSMSI",
        "license": "Licence Ouverte / Open Licence 2.0",
        "filename": "ssmsi_mis_en_cause_caracteristiques_2026.xlsx",
        "fallback": "ssmsi_mis_en_cause_caracteristiques_2026.xlsx",
        "release": "2026-01-29; années 2016–2025",
    },
    "ssmsi_regional_2025": {
        "url": "https://www.data.gouv.fr/api/1/datasets/r/75753852-aca0-4c53-bfd4-a29513358d2f",
        "dataset_url": "https://www.data.gouv.fr/datasets/bases-statistiques-communale-departementale-et-regionale-de-la-delinquance-enregistree-par-la-police-et-la-gendarmerie-nationales",
        "publisher": "Ministère de l’Intérieur — SSMSI",
        "license": "Licence Ouverte / Open Licence 2.0",
        "filename": "donnee-reg-data.gouv-2025-geographie2026-produit-le2026-06-25.csv",
        "fallback": "delinquance_reg_2025.csv",
        "release": "2026-07-09 / années 2016–2025",
    },
}

EUROSTAT_SERIES = {
    "eurostat_gov_debt": {
        "dataset": "gov_10dd_edpt1",
        "filters": {"freq": "A", "unit": "PC_GDP", "sector": "S13", "na_item": "GD", "geo": "FR"},
        "indicator_id": "public_debt_gdp",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/gov_10dd_edpt1/default/table?lang=fr",
    },
    "eurostat_gdp_per_capita": {
        "dataset": "nama_10_pc",
        "filters": {"freq": "A", "unit": "CLV20_EUR_HAB", "na_item": "B1GQ", "geo": "FR"},
        "indicator_id": "real_gdp_per_capita",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/nama_10_pc/default/table?lang=fr",
    },
    "eurostat_unemployment": {
        "dataset": "une_rt_a",
        "filters": {"freq": "A", "age": "Y15-74", "unit": "PC_ACT", "sex": "T", "geo": "FR"},
        "indicator_id": "unemployment_rate",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/une_rt_a/default/table?lang=fr",
    },
    "eurostat_employment_rate": {
        "dataset": "lfsi_emp_a",
        "filters": {"freq": "A", "indic_em": "EMP_LFS", "sex": "T", "age": "Y20-64", "unit": "PC_POP", "geo": "FR"},
        "indicator_id": "employment_rate",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/lfsi_emp_a/default/table?lang=fr",
    },
}

EUROSTAT_API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
