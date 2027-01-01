"""Authoritative source registry and Eurostat API query definitions."""

from typing import Any
from urllib.parse import urlencode


INTERNATIONAL_DOWNLOADS: dict[str, dict[str, Any]] = {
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
    "taiwan_dgbas_unemployment": {
        "url": "https://nstatdb.dgbas.gov.tw/dgbasall/webMain.aspx?sys=220&funid=A040107010&outmode=8&jsonplus=1&ym=10900&ymt=11400&cycle=4&outkind=1&compmode=0&fldlst=000000000001&codlst0=100",
        "dataset_url": "https://nstatdb.dgbas.gov.tw/dgbasall/webMain.aspx?sys=210&funid=A040107010",
        "publisher": "Directorate-General of Budget, Accounting and Statistics, Taiwan",
        "license": "Taiwan government website terms of use",
        "filename": "taiwan_unemployment_2020_2025.json",
        "fallback": "taiwan_dgbas_unemployment.json",
        "release": "annual table through 2025",
    },
}


WDI_SECTOR_COUNTRIES = (
    "FRA", "DEU", "ITA", "ESP", "GBR", "BEL", "NLD", "SWE", "DNK",
    "CHE", "POL", "JPN", "KOR", "CHN",
)
WDI_SECTOR_INDICATORS = {
    "wdi_sector_agriculture": ("NV.AGR.TOTL.ZS", "international_agriculture_value_added_gdp"),
    "wdi_sector_industry": ("NV.IND.TOTL.ZS", "international_industry_value_added_gdp"),
    "wdi_sector_services": ("NV.SRV.TOTL.ZS", "international_services_value_added_gdp"),
}
_WDI_SECTOR_QUERY_COUNTRIES = ";".join(WDI_SECTOR_COUNTRIES)
for _source_id, (_wdi_code, _indicator_id) in WDI_SECTOR_INDICATORS.items():
    INTERNATIONAL_DOWNLOADS[_source_id] = {
        "url": (
            "https://api.worldbank.org/v2/country/" + _WDI_SECTOR_QUERY_COUNTRIES
            + "/indicator/" + _wdi_code
            + "?date=1960:2026&format=json&per_page=2000"
        ),
        "dataset_url": "https://databank.worldbank.org/source/world-development-indicators",
        "publisher": "World Bank",
        "license": "World Bank terms of use; see the dataset page",
        "filename": _source_id + ".json",
        "fallback": _source_id + ".json",
        "release": "WDI current release",
        "wdi_indicator": _wdi_code,
        "wdi_countries": WDI_SECTOR_COUNTRIES,
        "international_indicator": _indicator_id,
    }
INTERNATIONAL_DOWNLOADS["taiwan_moe_completion"] = {
    "url": "https://stats.moe.gov.tw/files/analysis/2025_SDG%204%20indicator_analysis.pdf",
    "dataset_url": "https://stats.moe.gov.tw/files/analysis/2025_SDG%204%20indicator_analysis.pdf",
    "publisher": "Ministry of Education, Taiwan",
    "license": "Taiwan government website terms of use",
    "filename": "taiwan_moe_sdg4_completion.pdf",
    "fallback": "taiwan_moe_sdg4_completion.pdf",
    "release": "2025 SDG 4 indicator analysis",
    "taiwan_moe_completion_parser": True,
}
INTERNATIONAL_DOWNLOADS["taiwan_dgbas_sector_shares"] = {
    "url": "https://ws.dgbas.gov.tw/001/Upload/464/relfile/10866/236584/nep16.xlsx",
    "dataset_url": "https://eng.stat.gov.tw/cp.aspx?n=2334",
    "publisher": "Directorate-General of Budget, Accounting and Statistics, Taiwan",
    "license": "Taiwan government website terms of use",
    "filename": "taiwan_sector_shares.xlsx",
    "fallback": "taiwan_sector_shares.xlsx",
    "release": "National Accounts Yearbook, August 2026",
    "taiwan_sector_parser": True,
}


ADDICTION_ISO3_COUNTRIES = {
    "FRA": "FR", "DEU": "DE", "ITA": "IT", "ESP": "ES", "GBR": "GB",
    "BEL": "BE", "NLD": "NL", "SWE": "SE", "DNK": "DK", "CHE": "CH",
    "POL": "PL", "TWN": "TW", "JPN": "JP", "KOR": "KR", "CHN": "CN",
}
WHO_GHO_API = "https://ghoapi.azureedge.net/api/"
WHO_GHO_TERMS = "https://www.who.int/about/policies/publishing/data-policy/terms-and-conditions"
for _source, _indicator, _dimension, _dimension_type in (
    ("who_gho_smoking", "M_Est_smk_curr_std", "SEX_BTSX", "SEX"),
    ("who_gho_recorded_alcohol", "SA_0000001400", "ALCOHOLTYPE_SA_TOTAL", "ALCOHOLTYPE"),
):
    _gho_filter = (
        f"TimeDim ge 2000 and Dim1 eq '{_dimension}' and Dim1Type eq '{_dimension_type}' and ("
        + " or ".join(f"SpatialDim eq '{iso}'" for iso in ADDICTION_ISO3_COUNTRIES)
        + ")"
    )
    INTERNATIONAL_DOWNLOADS[_source] = {
        "url": WHO_GHO_API + _indicator + "?" + urlencode({
            "$filter": _gho_filter, "$top": 1000, "$count": "true", "$format": "json",
        }),
        "dataset_url": WHO_GHO_API + "Indicator('" + _indicator + "')",
        "publisher": "World Health Organization",
        "license": "WHO legacy GHO dataset terms: public-health use and attribution; restricted reuse, see terms",
        "license_url": WHO_GHO_TERMS,
        "filename": _indicator + ".json", "release": "live GHO snapshot; extraction and API update timestamps, not a publication date",
        "addiction_parser": "who_gho", "gho_indicator": _indicator,
        "filters": _gho_filter, "gho_dimension": _dimension, "gho_dimension_type": _dimension_type,
    }
INTERNATIONAL_DOWNLOADS["taiwan_hpa_smoking"] = {
    "url": "https://data.gov.tw/qc_download/dq_download_csv.php?nid=14462&md5_url=df0c81128fe792a3aae39bad57e6a36e",
    "original_source_url": "https://www.hpa.gov.tw/Pages/ashx/GetFile.ashx?lang=c&type=1&sid=199da8f3eb7640828c59c0dd4196da2f",
    "dataset_url": "https://data.gov.tw/dataset/14462", "publisher": "Taiwan (ROC) Health Promotion Administration",
    "license": "Open Government Data License 1.0", "license_url": "https://data.gov.tw/license",
    "filename": "taiwan_hpa_smoking.csv", "release": "national survey 2013–2018; extraction timestamp, publication date not provided",
    "addiction_parser": "taiwan_hpa_smoking",
}
EUROSTAT_ADDICTION_GEOGRAPHIES = {
    "BE": "BE", "DK": "DK", "DE": "DE", "ES": "ES", "FR": "FR", "IT": "IT",
    "NL": "NL", "PL": "PL", "SE": "SE", "CH": "CH", "UK": "GB",
}
_EUROSTAT_ADDICTION_PARAMS = [
    ("freq", "A"), ("unit", "RT"), ("sex", "T"), ("age", "TOTAL"), ("icd10", "TOXICO"),
    *(("geo", country) for country in EUROSTAT_ADDICTION_GEOGRAPHIES),
    ("sinceTimePeriod", "2011"), ("lang", "EN"),
]
INTERNATIONAL_DOWNLOADS["eurostat_addiction_drug_dependence_mortality"] = {
    "url": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/hlth_cd_asdr2?" + urlencode(_EUROSTAT_ADDICTION_PARAMS),
    "dataset_url": "https://ec.europa.eu/eurostat/databrowser/view/hlth_cd_asdr2/default/table?lang=en",
    "publisher": "Eurostat", "license": "Eurostat reuse policy",
    "filename": "hlth_cd_asdr2_drug_dependence.json", "release": "live Eurostat snapshot; update timestamp retained",
    "addiction_parser": "eurostat_drug_mortality", "geographies": EUROSTAT_ADDICTION_GEOGRAPHIES,
}
WHO_GHE_MORTALITY_COUNTRIES = {
    "FRA": "FR", "DEU": "DE", "ITA": "IT", "ESP": "ES", "GBR": "GB",
    "BEL": "BE", "NLD": "NL", "SWE": "SE", "DNK": "DK", "CHE": "CH",
    "POL": "PL", "JPN": "JP", "KOR": "KR", "CHN": "CN",
}
WHO_GHE_MORTALITY_URL = (
    "https://cdn.who.int/media/docs/default-source/gho-documents/global-health-estimates/"
    "crude-death-rates-2000-2023_bycountry_2026-10-01.xlsx?sfvrsn=8ccbc771_1"
)
INTERNATIONAL_DOWNLOADS["who_ghe_cause_mortality"] = {
    "url": WHO_GHE_MORTALITY_URL,
    "dataset_url": "https://www.who.int/data/gho/data/themes/mortality-and-global-health-estimates/ghe-leading-causes-of-death",
    "publisher": "World Health Organization",
    "license": "WHO data terms: public-health use, attribution; restrictions on reuse and modification",
    "license_url": WHO_GHO_TERMS,
    "filename": "who_ghe_crude_death_rates_2000_2023.xlsx",
    "release": "Global Health Estimates 2023 summary tables; September 2026 workbook",
    "addiction_parser": "who_ghe_mortality",
}


FILOSOFI_DOWNLOADS = {
    "insee_filosofi_2023": {
        "url": "https://api.insee.fr/melodi/data/DS_FILOSOFI_CC?TIME_PERIOD=2023",
        "dataset_url": "https://www.insee.fr/fr/metadonnees/source/operation/s2286/presentation",
        "publisher": "Insee",
        "license": "Licence Ouverte / Open Licence 2.0 (Etalab)",
        "license_url": "https://www.insee.fr/fr/information/2008466",
        "attribution": "Source : Insee — Filosofi 2, revenus 2023",
        "release": "Filosofi 2, revenus 2023 (géographie 2026)",
        "measures": ("MED_SL", "PR_MD60"),
        "levels": ("FRANCE-FM", "REG", "DEP"),
    },
}

INSEE_RSA_POPULATION_DOWNLOADS = {
    "insee_population_monthly_rsa": {
        "url": "https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/001641607?startPeriod=2018",
        "dataset_url": "https://www.insee.fr/fr/statistiques/serie/001641607",
        "publisher": "Insee",
        "license": "Licence Ouverte v2.0 (Etalab)",
        "filename": "population_monthly_001641607.xml",
        "release": "from LAST_UPDATE",
    },
}

# Denominator of the national homicide rate. It replaces the monthly series
# above, which Insee stopped in November 2025, for that rate only.
INSEE_ANNUAL_POPULATION_DOWNLOADS = {
    "insee_population_annual": {
        "url": "https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/001641586?startPeriod=2016",
        "dataset_url": "https://www.insee.fr/fr/statistiques/serie/001641586",
        "publisher": "Insee",
        "license": "Licence Ouverte v2.0 (Etalab)",
        "filename": "population_annual_001641586.xml",
        "release": "from LAST_UPDATE",
    },
}


DREES_RSA_DOWNLOADS = {
    "drees_rsa_eniacrams_trajectories": {
        "url": (
            "https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/"
            "trajectoires-des-beneficiaires-de-minima-sociaux/attachments/donnees_csv"
        ),
        "dataset_url": (
            "https://data.drees.solidarites-sante.gouv.fr/explore/dataset/"
            "trajectoires-des-beneficiaires-de-minima-sociaux/"
        ),
        "publisher": "Drees",
        "license": "Licence Ouverte v2.0 (Etalab)",
        "filename": "rsa_eniacrams_trajectoires_2024.csv",
        "release": "2024",
    },
    "drees_rsa_national": {
        "url": (
            "https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/"
            "336_minima-sociaux-rsa-et-prime-d-activite/attachments/"
            "rsa_et_prime_d_activite_donnees_nationales_xlsx"
        ),
        "dataset_url": (
            "https://data.drees.solidarites-sante.gouv.fr/explore/dataset/"
            "336_minima-sociaux-rsa-et-prime-d-activite/"
        ),
        "publisher": "Drees",
        "license": "Licence Ouverte v2.0 (Etalab)",
        "filename": "rsa_donnees_nationales_2024.xlsx",
        "release": "2024",
    },
    "drees_rsa_profiles": {
        "url": (
            "https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/"
            "336_minima-sociaux-rsa-et-prime-d-activite/attachments/"
            "rsa_et_prime_d_activite_donnees_par_sexe_et_configuration_familiale_xlsx"
        ),
        "dataset_url": (
            "https://data.drees.solidarites-sante.gouv.fr/explore/dataset/"
            "336_minima-sociaux-rsa-et-prime-d-activite/"
        ),
        "publisher": "Drees",
        "license": "Licence Ouverte v2.0 (Etalab)",
        "filename": "rsa_sexe_configuration_familiale_2024.xlsx",
        "release": "2024",
    },
}


DREES_SURVEY_DOWNLOAD = {
    "drees_barometer": {
        "url": (
            "https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/"
            "431_le-barometre-d-opinion/attachments/2025_barometre_drees_tap_complets_v2_xlsx"
        ),
        "dataset_url": "https://data.drees.solidarites-sante.gouv.fr/explore/dataset/431_le-barometre-d-opinion/",
        "publisher": "Drees",
        "license": "Licence Ouverte v2.0 (Etalab)",
        "filename": "barometre_2025_tap.xlsx",
        "release": "2025",
    },
}


SURVEY_DOWNLOADS = {
    "insee_camme": {
        "url": (
            "https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/"
            "001587668+000857192+000857190?startPeriod=1987-01"
        ),
        "dataset_url": "https://www.insee.fr/fr/metadonnees/source/serie/s1208",
        "publisher": "Insee",
        "license": "Conditions de réutilisation Insee (voir la page source)",
        "filename": "camme.xml",
        "release": "Live INSEE BDM SDMX snapshot; retrieval timestamp retained",
        "series": {
            "001587668": "survey_consumer_confidence",
            "000857192": "survey_price_expectations",
            "000857190": "survey_unemployment_expectations",
        },
    },
}


RAW_DOWNLOADS = {
    "insee_rp2021_individuals": {
        "url": "https://static.data.gouv.fr/resources/recensement-de-la-population-fichiers-detail-individus-localises-au-canton-ou-ville-2020-1/20250211-164757/rp2021-indcvi.parquet",
        "dataset_url": "https://www.data.gouv.fr/datasets/recensement-de-la-population-fichiers-detail-individus-localises-au-canton-ou-ville",
        "publisher": "Insee — Recensement de la population",
        "license": "Conditions de réutilisation Insee (voir la documentation de la source)",
        "filename": "rp2021-indcvi.parquet",
        "fallback": "insee_rp2021_individuals/rp2021-indcvi.parquet",
        "release": "Recensement de la population 2021",
    },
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

# Context series shown next to the headline indicators. Their break and definition
# flags always open a new chart segment (see load_eurostat_series).
EUROSTAT_CONTEXT_SERIES: dict[str, dict[str, Any]] = {
    "eurostat_life_expectancy_total": {
        "dataset": "demo_mlexpec",
        "filters": {"freq": "A", "unit": "YR", "sex": "T", "age": "Y_LT1", "geo": "FR"},
        "indicator_id": "life_expectancy_birth_total",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/demo_mlexpec/default/table?lang=fr",
    },
    "eurostat_life_expectancy_women": {
        "dataset": "demo_mlexpec",
        "filters": {"freq": "A", "unit": "YR", "sex": "F", "age": "Y_LT1", "geo": "FR"},
        "indicator_id": "life_expectancy_birth_women",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/demo_mlexpec/default/table?lang=fr",
    },
    "eurostat_life_expectancy_men": {
        "dataset": "demo_mlexpec",
        "filters": {"freq": "A", "unit": "YR", "sex": "M", "age": "Y_LT1", "geo": "FR"},
        "indicator_id": "life_expectancy_birth_men",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/demo_mlexpec/default/table?lang=fr",
    },
    # ECOICOP v2 dataset; prc_hicp_aind has been frozen by Eurostat since February 2026.
    "eurostat_hicp_inflation": {
        "dataset": "prc_hicp_ainr",
        "filters": {"freq": "A", "unit": "RCH_A_AVG", "coicop18": "TOTAL", "geo": "FR"},
        "indicator_id": "hicp_inflation_rate",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_ainr/default/table?lang=fr",
    },
    "eurostat_at_risk_of_poverty": {
        "dataset": "ilc_li02",
        "filters": {"freq": "A", "statinfo": "MED_EI", "unit": "PC", "rskpovth": "B_60", "sex": "T", "age": "TOTAL", "geo": "FR"},
        "indicator_id": "at_risk_of_poverty_rate",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/ilc_li02/default/table?lang=fr",
    },
    "eurostat_tertiary_attainment": {
        "dataset": "edat_lfse_03",
        "filters": {"freq": "A", "sex": "T", "age": "Y25-34", "unit": "PC", "isced11": "ED5-8", "geo": "FR"},
        "indicator_id": "tertiary_attainment_25_34",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/edat_lfse_03/default/table?lang=fr",
    },
    "eurostat_early_leavers": {
        "dataset": "edat_lfse_14",
        "filters": {"freq": "A", "sex": "T", "wstatus": "POP", "age": "Y18-24", "unit": "PC", "geo": "FR"},
        "indicator_id": "early_leavers_18_24",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/edat_lfse_14/default/table?lang=fr",
    },
    "eurostat_housing_cost_overburden": {
        "dataset": "ilc_lvho07a",
        "filters": {"freq": "A", "unit": "PC", "rskpovth": "TOTAL", "age": "TOTAL", "sex": "T", "geo": "FR"},
        "indicator_id": "housing_cost_overburden_rate",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/ilc_lvho07a/default/table?lang=fr",
    },
}
EUROSTAT_SERIES.update(EUROSTAT_CONTEXT_SERIES)

EUROSTAT_LICENSE_URL = "https://ec.europa.eu/eurostat/help/copyright-notice"
EUROSTAT_API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"

DEMOGRAPHY_WDI_COUNTRIES = {
    "FR": "FRA", "DE": "DEU", "NL": "NLD", "SE": "SWE",
    "DK": "DNK", "GB": "GBR", "JP": "JPN", "KR": "KOR",
}
DEMOGRAPHY_WDI_CODES = {"birth_rate": "SP.DYN.CBRT.IN", "death_rate": "SP.DYN.CDRT.IN"}
DEMOGRAPHY_EUROSTAT_SERIES = {
    f"eurostat_demography_{country.lower()}_{name}": {
        "dataset": "demo_gind",
        "filters": {"freq": "A", "geo": "UK" if country == "GB" else country, "indic_de": code},
        "indicator_id": f"international_{name}",
        "country": country,
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/demo_gind/default/table?lang=fr",
    }
    for country in ("FR", "DE", "NL", "SE", "DK", "GB")
    for name, code in {"births": "LBIRTH", "deaths": "DEATH", "natural_change": "NATGROW"}.items()
}
for _country, _iso in DEMOGRAPHY_WDI_COUNTRIES.items():
    for _name, _code in DEMOGRAPHY_WDI_CODES.items():
        INTERNATIONAL_DOWNLOADS[f"wdi_{_country.lower()}_{_name}"] = {
            "url": f"https://api.worldbank.org/v2/country/{_iso}/indicator/{_code}?format=json&date=2000:2100&per_page=1000&source=2",
            "dataset_url": "https://data.worldbank.org/indicator/" + _code,
            "publisher": "World Bank", "license": "World Bank dataset terms of use",
            "filename": f"{_iso}_{_code}.json", "release": "live WDI; vintage in response",
            "wdi_country": _iso, "wdi_indicator": _code,
        }
for _name, _code in DEMOGRAPHY_WDI_CODES.items():
    INTERNATIONAL_DOWNLOADS[f"wdi_metadata_{_name}"] = {
        "url": f"https://api.worldbank.org/v2/indicator/{_code}?format=json",
        "dataset_url": "https://data.worldbank.org/indicator/" + _code,
        "publisher": "World Bank", "license": "World Bank dataset terms of use",
        "filename": f"{_code}_metadata.json", "release": "live indicator metadata",
    }
for _kind, _url, _filename in (
    ("archive", "https://ws.moi.gov.tw/001/Upload/400/relfile/0/4413/65a0a7cc-cb81-4555-99fb-8f6c876dd0d3/m1-02.ods", "m1-02.ods"),
    ("current", "https://statis.moi.gov.tw/micst/report/321020.xlsx", "321020.xlsx"),
):
    INTERNATIONAL_DOWNLOADS[f"taiwan_moi_vital_{_kind}"] = {
        "url": _url, "dataset_url": "https://www.moi.gov.tw/cp.aspx?n=5590",
        "publisher": "Taiwan (ROC) Ministry of the Interior",
        "license": "MOI reuse conditions; verify before production redistribution",
        "filename": _filename, "release": "national registrations; complete annual rows only",
    }

# Housing page (docs/prd/housing.md). These sources are large (about 400 MB of
# DVF per release, plus REI) and are fetched only on request: `make housing-data`.
# Their files live on data.gouv.fr: the download URLs change at every release,
# so the fetch resolves them from the dataset API by resource title.
DATA_GOUV_DATASET_API = "https://www.data.gouv.fr/api/1/datasets/"
HOUSING_DATA_GOUV_DOWNLOADS = {
    "dgfip_dvf": {
        "dataset_slug": "demandes-de-valeurs-foncieres",
        "dataset_url": "https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres/",
        "publisher": "DGFiP",
        "license": "Licence Ouverte v2.0 (Etalab) et conditions générales d'utilisation DGFiP",
        "license_url": "https://static.data.gouv.fr/resources/demandes-de-valeurs-foncieres/20201026-172435/conditions-generales-dutilisation-20201016.pdf",
        "allowed_hosts": ("static.data.gouv.fr",),
        "kind": "dvf",
    },
    "dgfip_rei": {
        "dataset_slug": "impots-locaux-fichier-de-recensement-des-elements-dimposition-a-la-fiscalite-directe-locale-rei-4",
        "dataset_url": "https://www.data.gouv.fr/fr/datasets/impots-locaux-fichier-de-recensement-des-elements-dimposition-a-la-fiscalite-directe-locale-rei-4/",
        "publisher": "DGFiP",
        "license": "Licence Ouverte v2.0 (Etalab)",
        "allowed_hosts": ("data.economie.gouv.fr",),
        "kind": "rei",
        "years": tuple(range(2020, 2026)),
    },
}
HOUSING_FILE_DOWNLOADS = {
    "contours_departements": {
        "url": "https://contours-administratifs.s3.rbx.io.cloud.ovh.net/2026/geojson/departements-1000m.geojson",
        "dataset_url": "https://www.data.gouv.fr/fr/datasets/contours-administratifs/",
        "publisher": "Etalab, d'après IGN ADMIN EXPRESS",
        "license": "Open Database License (ODbL) 1.0",
        "license_url": "https://opendatacommons.org/licenses/odbl/1-0/",
        "attribution": "Contours administratifs 2026 (Etalab, d'après IGN ADMIN EXPRESS), ODbL",
        "filename": "departements-1000m-2026.geojson",
        "release": "géographie 2026, généralisation 1000 m",
        "kind": "boundaries",
    },
    # prc_hicp_midx stopped in December 2025; ECOICOP 2 data is in prc_hicp_minr.
    "eurostat_hicp_monthly_fr": {
        "url": ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_minr"
                "?format=JSON&lang=EN&freq=M&unit=I15&coicop18=TOTAL&geo=FR&sinceTimePeriod=2015-01"),
        "dataset_url": "https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_minr/default/table",
        "publisher": "Eurostat",
        "license": "Eurostat reuse policy",
        "license_url": EUROSTAT_LICENSE_URL,
        "filename": "prc_hicp_minr_fr_i15.json",
        "release": "from the response's updated field",
        "kind": "hicp",
    },
}
HOUSING_SOURCE_IDS = frozenset(HOUSING_DATA_GOUV_DOWNLOADS) | frozenset(HOUSING_FILE_DOWNLOADS)

# Economy by sector and car industry (PRD economy-sectors, ADRs 0014 and 0015).
# Values in current prices or persons; every share is computed in Silver from
# the industry and TOTAL of the same country and year.
SECTOR_COUNTRIES = ("FR", "DE", "ES", "IT")
SECTOR_EUROSTAT_SERIES: dict[str, dict[str, Any]] = {
    "eurostat_sector_value_added": {
        "dataset": "nama_10_a10",
        "filters": {"freq": "A", "na_item": "B1G", "unit": "CP_MEUR", "geo": ["FR", "EU27_2020"]},
        "since": "1995",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/nama_10_a10/default/table?lang=fr",
    },
    "eurostat_car_value_added": {
        "dataset": "nama_10_a64",
        "filters": {
            "freq": "A", "na_item": "B1G", "unit": "CP_MEUR",
            "nace_r2": ["C29", "TOTAL"], "geo": list(SECTOR_COUNTRIES),
        },
        "since": "1995",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/nama_10_a64/default/table?lang=fr",
    },
    "eurostat_car_employment": {
        "dataset": "nama_10_a64_e",
        "filters": {
            "freq": "A", "na_item": "EMP_DC", "unit": "THS_PER",
            "nace_r2": ["C29", "TOTAL"], "geo": list(SECTOR_COUNTRIES),
        },
        "since": "1995",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/nama_10_a64_e/default/table?lang=fr",
    },
    "eurostat_car_production_index": {
        "dataset": "sts_inpr_m",
        "filters": {
            "freq": "M", "indic_bt": "PRD", "nace_r2": "C29", "s_adj": "SCA", "unit": "I21", "geo": "FR",
        },
        "since": "2015-01",
        "source_url": "https://ec.europa.eu/eurostat/databrowser/view/sts_inpr_m/default/table?lang=fr",
    },
}
