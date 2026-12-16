# Filosofi territorial living-standards source audit

**Status: 2021 CSV and both 2023 candidate measures across five geographic levels inspected (26 October 2026); both measures were then implemented as a 2023-only snapshot for France métropolitaine, regions and departments.** This note records the checks behind that decision; see the [research roadmap](research-roadmap.md). It distinguishes the old Filosofi series (through 2021) from the redesigned Filosofi 2 (from 2023).

## Official releases and scope

- [Insee's 2021 national and local results](https://www.insee.fr/fr/statistiques/7756729?sommaire=7756859) provide a CSV download for all published geographic levels. The page states that these results cover metropolitan France, Martinique and Réunion; the geography of the current download is **1 January 2025**, although the *income reference year* is **2021**. Its historical downloads re-express the same 2021 results in 2024 and 2023 geographies; they are **not** observations from those years. The page's statement that 2021 is the latest vintage must be read alongside the newer source documentation below.
- The [Insee series description](https://www.insee.fr/fr/metadonnees/source/serie/s1172) now identifies **Filosofi 2 from income year 2023**. The [2023 operation](https://www.insee.fr/fr/metadonnees/source/operation/s2286/presentation) describes a new household/living-place treatment, a population of individuals in fiscal households with non-negative disposable income, and coverage of **metropolitan France and Réunion**. The [2023 accompanying note (PDF)](https://www.insee.fr/fr/metadonnees/source/fichier/Note_accompagnement_Filosofi_2023.pdf) explains that **2022 was not produced**, that 2023 excludes Martinique and other overseas territories except Réunion, and that there are **no IRIS, QPV or gridded 2023 outputs**. Below department level, only the poverty rate and median living standard are disseminated; all indicators are available at department level and above. The two candidate measures have been checked across five geographic levels via the official API below; the complete extract of all measures, stable release/dictionary, detailed secrecy policy and reuse terms remain to be checked.
- The 2023 note explicitly says that changes in incomes **must not be analysed by comparing Filosofi and Filosofi 2**. A 2021–2023 growth rate or projection crossing that break is therefore out of scope, even when labels or codes look alike. The 2021 page's “latest vintage” banner conflicts with the newer 2023 source metadata and should not be repeated as a current claim.

## Examined 2021 download

On 26 October 2026 the [official CSV ZIP, 2021 results in 2025 geography](https://www.insee.fr/fr/statistiques/fichier/7756729/base-cc-filosofi-2021-geo2025_csv.zip) was downloaded to `/tmp/filosofi-2021-geo2025_csv.zip`. SHA-256 of the retrieved ZIP: `24961b1217ce760c8159dc16cd57d4ef9bbc2939fae34005dad91e695e95aa95`. This identifies the examined bytes, not a publisher-signed checksum. The archive contains `DS_FILOSOFI_CC_data.csv` and `DS_FILOSOFI_CC_metadata.csv` (UTF-8, semicolon-separated); it was read without copying observations into the repository.

The data file has **833,400 rows**: 20 measures for each of 41,670 geography codes/level combinations, all with `TIME_PERIOD=2021`. Columns are `GEO`, `GEO_OBJECT`, `FILOSOFI_MEASURE`, `UNIT_MEASURE`, `UNIT_MULT`, `CONF_STATUS`, `OBS_STATUS`, `TIME_PERIOD`, `OBS_VALUE`. The metadata file defines the measure, unit, confidentiality and observation-status modalities and geographic labels. `GEO_OBJECT` distinguishes levels such as `FRANCE`, `REG`, `DEP`, `EPCI`, `COM` and others. The inspected file has **one** `FRANCE` geography (`FM`, *France métropolitaine*), **15** regions, **98** departments, **1,240** EPCI and **34,804** communes. Do not label the `FM` row as a metropolitan-plus-overseas national total.

Candidate columns, verified against the ZIP dictionary:

| Measure code | Meaning | Unit | Use |
| --- | --- | --- | --- |
| `MED_SL` | Median living standard | `EUR_YR`, euros per year | Directly published median, not an average of local medians |
| `PR_MD60` | Poverty rate at 60% of the metropolitan median living standard | `PT`, percent | Directly published rate, not a ratio reconstructed from other areas |
| `D1_SL`, `D9_SL` | First and ninth deciles of living standard | `EUR_YR`, euros per year | Context for dispersion |

The [2021 operation description](https://www.insee.fr/fr/metadonnees/source/operation/s2146/presentation) defines the fiscal-household population: tax units tied to the same housing unit, including fiscally attached people even if they live elsewhere; people in collective accommodation or without housing are excluded. Disposable-income indicators use households with non-negative disposable income. The 60% poverty threshold refers to the *metropolitan* median. This is household disposable income per consumption unit (UC), assigned to individuals for the living-standard distribution; it is not an individual wage or a post-housing-cost measure. The detailed UC scale and all income components have **not yet been verified for both vintages**. In 2023, the definition and localization of households change, including students living apart from parents; see the [2023 operation](https://www.insee.fr/fr/metadonnees/source/operation/s2286/presentation).

`CONF_STATUS=F` means freely publishable; `C` means confidential. `OBS_STATUS=A` means normal and `O` missing. Missing `OBS_VALUE` must never be read as zero or filled from another geographic level. The 2021 regional and departmental `MED_SL` and `PR_MD60` rows are present and freely publishable: 15/15 regions and 98/98 departments for each measure. At commune level, the inspected file contains **4,354** freely publishable poverty rates, **30,434** confidential blank poverty rates and **16** freely marked but missing rates (`OBS_STATUS=O`). For commune medians, **31,212** are published, **3,576** confidential, and **16** missing. Thus a commune poverty choropleth would be mostly blank, not a complete distribution. These are file counts, not assertions about confidentiality thresholds or disclosure policy; check the publisher's detailed rules before any finer-level product.

**Code collision:** the metadata `GEO` modality is not uniquely keyed by code alone: for example `02` occurs for Aisne (department) and Martinique (region), and `76` for Seine-Maritime (department) and Occitanie (region). A single `GEO -> label` dictionary overwrites one with the other. Always keep `GEO_OBJECT` with `GEO`, and verify authoritative names within each geographic level before joining. Neither medians nor poverty percentages are summable or suitable for averaging from communes to a department; use Insee's directly published department/region figures.

Illustrative **directly published** 2021 file observations (not a computed time series):

| Level and code | Median (`MED_SL`, EUR/year) | Poverty (`PR_MD60`, %) |
| --- | ---: | ---: |
| France métropolitaine (`FRANCE`, `FM`) | 23,080 | 14.9 |
| Occitanie (`REG`, `76`) | 22,010 | 17.5 |
| Haute-Garonne (`DEP`, `31`) | 24,230 | 14.3 |

These are point-in-time values for the old method in 2021 expressed in 2025 geography. They should not be described as current income levels or compared to 2023 as growth.

### Reproduce the ZIP inspection

```sh
curl -fLsS --max-time 60 'https://www.insee.fr/fr/statistiques/fichier/7756729/base-cc-filosofi-2021-geo2025_csv.zip' -o /tmp/filosofi-2021-geo2025_csv.zip
sha256sum /tmp/filosofi-2021-geo2025_csv.zip
unzip -l /tmp/filosofi-2021-geo2025_csv.zip
```

The checksum above is the value observed on the inspection date. If it changes, audit the new archive before replacing any previously validated values. To check the sample against the published CSV, filter rows by the **level and code together**, year and measure, with `CONF_STATUS=F`, `OBS_STATUS=A` and a non-empty value. The source-page link and archive SHA-256 supply the provenance for this small sample; no individual tax records are in the ZIP.

## Selected 2023 Filosofi 2 API observations

The [official Insee Melodi `DS_FILOSOFI_CC` endpoint](https://api.insee.fr/melodi/data/DS_FILOSOFI_CC?TIME_PERIOD=2023&GEO=REG-76) returns a JSON response with `observations`; each observation nests `GEO`, `FILOSOFI_MEASURE`, `UNIT_MEASURE` and `TIME_PERIOD` under `dimensions`, `CONF_STATUS` and `OBS_STATUS` under `attributes`, and `OBS_VALUE_NIVEAU.value` under `measures`. `GEO` is prefixed by `2026-` (for example `2026-REG-76`). Queries filtered to `MED_SL` and `PR_MD60` returned **14 regions**, **97 departments** and **1,235 EPCI** per measure, all `CONF_STATUS=F`, `OBS_STATUS=A`, with values; `FRANCE-FM` has one value for each measure. The [commune poverty query](https://api.insee.fr/melodi/data/DS_FILOSOFI_CC?TIME_PERIOD=2023&GEO=COM&FILOSOFI_MEASURE=PR_MD60&page=1) and its median counterpart each have four pages of 10,000 observations or fewer; **all four pages were followed**, with 34,768 communes per measure. Commune poverty: **5,242 published**, **29,512 confidential without value**, **14 missing** (`CONF_STATUS=F`, `OBS_STATUS=O`). Commune median: **30,794 published**, **3,960 confidential**, **14 missing**. The query results match the territorial restrictions described by Insee; no suppressed value is inferred. These are live API responses, not a pinned bulk release or an audit of all other measures.

| Geography | Median (`MED_SL`, EUR/year) | Poverty (`PR_MD60`, %) |
| --- | ---: | ---: |
| France métropolitaine (`2026-FRANCE-FM`) | 25,920 | 15.9 |
| Occitanie (`2026-REG-76`) | 24,650 | 18.6 |
| Haute-Garonne (`2026-DEP-31`) | 27,040 | 15.9 |

Reproduce a **single** observation with the [Occitanie 2023 median query](https://api.insee.fr/melodi/data/DS_FILOSOFI_CC?TIME_PERIOD=2023&GEO=REG-76&FILOSOFI_MEASURE=MED_SL). To reproduce coverage and suppression counts, query each level via `GEO=REG`, `DEP`, `EPCI` or `COM` with `FILOSOFI_MEASURE=MED_SL` or `PR_MD60` and `TIME_PERIOD=2023`; follow `paging.next` until absent, count status/value combinations, and retain the vintage-prefixed `GEO` code. These are 2023 values under a different method; **none** of the differences from the 2021 sample above represents a validated income or poverty change. The API observations are live; record response metadata and an immutable snapshot/checksum before using them in a production dataset.

## Implementation decision and remaining evidence

On 26 October 2026, the production collector was exercised against the live API: all six query combinations (one national, 14 regional and 97 departmental observations per measure) were fetched and prepared into a temporary Gold output. This verified the live nested JSON shape and the parser/normalizer end to end; the temporary test archive was not retained as a project data release. Automated unit, UI and full-project tests are recorded in the code change.

**Decision: implement a single-year 2023 snapshot** for France métropolitaine, 14 regions and 97 departments. The API response is archived locally with retrieval timestamp and SHA-256 in the Bronze manifest; the parser checks status/value fields and exact expected geographic coverage for both measures. The dashboard shows the national reference and regional/departmental charts, with no commune visualization. The source and method caveats are displayed beside the chart.

| Follow-up | Status | Evidence/action |
| --- | --- | --- |
| Exact reuse terms/attribution | Implemented | The [Insee legal notice](https://www.insee.fr/fr/information/2008466), updated 13 April 2026, places public data and databases on the site under Licence Ouverte 2.0 unless stated otherwise. It requires `Source : Insee`, the last update date when known, and preservation of meaning. No contrary notice was found on the Filosofi operation or Melodi response. The registry, manifest and UI record the licence, attribution and 2023 release. |
| Department names | Implemented | The Melodi response returns codes only. The application maps the 97 observed Filosofi 2026 department codes, including `2A`, `2B`, and `974`, to labels from the French geographic API and tests the mapping against the live code set. The raw level/code remains in each row. |
| Independent benchmark | Partially checked | France, Occitanie and Haute-Garonne values from the live API were recorded above; the production parser was exercised against the API. Independently matching all three to static published tables remains open. |
| Commune output | Excluded | 29,512/34,768 2023 poverty observations are confidential. No zeros, imputation or commune map. |
| Historical growth | Deferred | Audit old-method vintages and boundaries separately. Never splice 2021 Filosofi and 2023 Filosofi 2. |

Housing costs, individual wages and more current household conditions require different sources. See the [roadmap](research-roadmap.md) for implementation and future work.
