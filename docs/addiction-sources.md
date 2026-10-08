# Addiction-related indicators: source audit and usage

## Use the first release

In the **International** tab, choose **Addictions — usages et conséquences**.
Select an indicator, countries and year range. France, Japan, South Korea and
Taiwan (ROC) are priority defaults, alongside European peers. All 15 registered
countries remain selectable, even without usable data.

The table defaults to the latest non-null year shared by **every** selected
country. If there is no common year, choose an explicit period to see available
values and missing-country rows. No country's last observation is substituted
for that period. In particular, selecting Taiwan (ROC) prevents a common WHO
year: its separate HPA indicator is national context, not harmonized coverage.

To archive just these sources, without downloading every other topic:

```sh
uv run --locked python scripts/fetch_data.py --source who_gho_smoking --source who_gho_recorded_alcohol --source taiwan_hpa_smoking
make prepare-data
make run
```

Repeat with `--refresh` to check for changed releases. Omitting `--source` keeps
the existing all-sources behavior. Unknown IDs fail before network access.
Downloads require internet access; dashboard rendering and offline preparation
do not contact the source APIs.

## Scope and decisions

**Network audit and ingestion smoke test: 8 October 2026.** The selected extracts
were retrieved over verified HTTPS, validated, archived unchanged in bronze,
and normalized through silver/gold. This audit records an actual snapshot, not
a guarantee of future availability or continuous annual coverage.

| Indicator ID | Definition | Decision |
| --- | --- | --- |
| `addiction_current_smoking_share` | WHO modelled current smoked-tobacco prevalence, daily and non-daily, ages 15+, both sexes, standardized to the WHO population | International contextual comparison; irregular published points with uncertainty, no interpolation; projection-labelled rows excluded |
| `addiction_recorded_alcohol_per_adult` | WHO annual **recorded** pure alcohol consumption per resident aged 15+, all beverage types | Annual comparison; may include source imputation; excludes unrecorded consumption |
| `addiction_taiwan_current_cigarette_smoking_share` | HPA current cigarette smoking, ages 18+, adjusted to the 2000 Taiwan population | Separate **Taiwan (ROC)** national context, explicitly `not_comparable` with WHO; six survey years, 2013–2018 |

These are measures of **use**, not diagnoses or dependence prevalence. There is
no addiction score or inference that national averages describe every person.
Drug-use prevalence, drug-induced deaths, alcohol-use disorders and problem
gambling remain deferred until their own source/definition audits pass.

### Why not the original daily-smoking proposal?

The checked WHO daily-smoking series returned no rows for the audited cohort,
whereas `M_Est_smk_curr_std` has usable current-smoking estimates. The implemented
ID and label deliberately say **current**, not daily. All-tobacco use
(`M_Est_tob_curr_std`, including smokeless products) is also a different measure
and is not substituted for smoking.

Recorded alcohol was selected rather than the separate total-consumption series.
`ALCOHOLTYPE_SA_TOTAL` means **all beverage types within recorded consumption**,
not recorded plus unrecorded alcohol. Total estimated consumption and its
three-year averaging would require a separately identified indicator.

## Verified country × indicator coverage

`B` = **2000, 2005, 2007, 2010, 2015, 2020**. WHO smoking remains modelled even
when it is not labelled a projection. Intervening years are absent, not zero.
The final smoking response contains **154** rows, of which **51** explicitly
say “projection” in `Comments`; **103** historical estimates reach gold. All
covered alcohol series have **25 non-null annual values**, **2000–2024**, with
no internal gaps in this snapshot. Taiwan's six HPA rows are non-null.

| Country | WHO smoking: years retained | WHO recorded alcohol | HPA national context |
| --- | --- | --- | --- |
| France / FR | B + 2022 | 2000–2024 | Outside Taiwan-only scope |
| Germany / DE | B + 2022, 2023 | 2000–2024 | Outside scope |
| Italy / IT | B + 2022, 2023 | 2000–2024 | Outside scope |
| Spain / ES | B + 2022 | 2000–2024 | Outside scope |
| United Kingdom / GB | B + 2022 | 2000–2024 | Outside scope |
| Belgium / BE | B + 2022 | 2000–2024 | Outside scope |
| Netherlands / NL | B + 2022, 2023 | 2000–2024 | Outside scope |
| Sweden / SE | B + 2022, 2023 | 2000–2024 | Outside scope |
| Denmark / DK | B + 2022, 2023 | 2000–2024 | Outside scope |
| Switzerland / CH | B + 2022, 2023 | 2000–2024 | Outside scope |
| Poland / PL | B only | 2000–2024 | Outside scope |
| **Japan / JP** | B + 2022 | 2000–2024 | Outside scope |
| **South Korea / KR** | B + 2022 | 2000–2024 | Outside scope |
| **Taiwan (ROC) / TW** | No WHO rows | No WHO rows | **2013–2018**, current cigarettes, 18+, incompatible with WHO definition |
| China (PRC) / CN | B + 2022 | 2000–2024 | Outside scope |

France/Japan/South Korea's latest shared smoking year is **2022** in this
snapshot. All 14 WHO-covered countries share **2020**, because Poland's 2022
estimate is already a projection. The app calculates these intersections from
actual selected observations; these dates are not hardcoded defaults.

### Sample values checked against the downloaded responses

Values below are illustrative, rounded for reading; ingestion preserves the
source `NumericValue` rather than its rounded display string.

| Country | WHO smoking 2022 (%) [source bounds] | Recorded alcohol 2024 (litres/15+) |
| --- | --- | --- |
| France | 33.7 [27.4–39.9] | 9.904 |
| Japan | 18.5 [15.0–21.9] | 5.982 |
| South Korea | 19.6 [16.2–22.9] | 7.588 |
| Denmark | 17.0 [14.2–19.9] | 8.771 |
| China (PRC) | 23.1 [18.5–27.8] | 2.584 |

Taiwan HPA publishes **18.0% in 2013** and **13.0% in 2018** for its separate
18+ measure. These values must not replace a missing WHO cell. Sample checks
verify extraction against publisher data, not independent epidemiological
validation or comparability of national inputs.

## WHO Global Health Observatory (GHO)

### Executed download contract

The exact executed, URL-encoded requests are generated by
[`sources.py`](../src/france_dashboard/sources.py) and retained as `source_url`,
`final_url` and decoded `filters` in the bronze manifest:

- API root: `https://ghoapi.azureedge.net/api/`.
- Smoking dataset: `M_Est_smk_curr_std`; `Dim1Type=SEX`, `Dim1=SEX_BTSX`.
- Alcohol dataset: `SA_0000001400`; `Dim1Type=ALCOHOLTYPE`,
  `Dim1=ALCOHOLTYPE_SA_TOTAL`.
- Both: `TimeDim ge 2000`; country disjunction covering
  `FRA DEU ITA ESP GBR BEL NLD SWE DNK CHE POL TWN JPN KOR CHN`;
  `$top=1000`, `$count=true`, `$format=json`.
- Count-checked responses: **154 smoking rows**, **350 alcohol rows**.

Metadata endpoints actually retrieved:

- [Smoking indicator catalog entry](https://ghoapi.azureedge.net/api/Indicator('M_Est_smk_curr_std')).
- [Recorded-alcohol indicator catalog entry](https://ghoapi.azureedge.net/api/Indicator('SA_0000001400')).
- [WHO country dictionary](https://ghoapi.azureedge.net/api/DIMENSION/COUNTRY/DimensionValues).
- [Recorded-alcohol definition](https://www.who.int/data/gho/data/indicators/indicator-details/GHO/alcohol-recorded-per-capita-(15-)-consumption-(in-litres-of-pure-alcohol)).
- [WHO/UN tobacco methodology](https://unstats.un.org/sdgs/metadata/files/Metadata-03-0a-01.pdf).

The country dictionary has no separate TW/TWN entry; the filtered extracts
contain no TW observations. Never replace TW with CN. The direct smoking HTML
definition URL tested during the audit returned 404; the API catalog and WHO/UN
methodology support the selected definition, but the all-tobacco indicator page
must not be presented as a smoking-specific definition.

### Dimensions, uncertainty and provenance

- Require the intended indicator, country/year dimensions, total sex or total
  beverage category, and null unused dimensions. Reject duplicate country-year
  keys and malformed numbers. `NumericValue=0` is valid; null is unavailable.
- Preserve `Low`/`High` as `value_lower`/`value_upper`. Smoking methodology
  describes 95% credible intervals; the UI conservatively labels them source
  intervals. The selected recorded-alcohol extract supplies no bounds.
- Reject incomplete responses: `@odata.count` must equal the returned row count,
  and a continuation link is not accepted as a complete snapshot. WHO's checked
  `$top` limit is 1000; a future larger response requires deliberate pagination
  rather than publishing its first page.
- Validate every raw observation, then exclude comments containing “projection”
  case-insensitively. Keep the original projected rows in bronze. Reject a
  refresh with no usable non-projection measure; preserve the prior manifest.
- Preserve original values, comments, API update timestamps and source identity
  in observation notes. Changes in `DataSourceDimType`/`DataSourceDim` mark
  conservative series breaks; changing API timestamps alone does not.
- Smoking's API `Date` is **2026-01-15**; recorded-alcohol update timestamps vary,
  with the latest **2026-07-06**. These are **payload updates, not independently
  verified publication dates**. `source_release` says so explicitly and retains
  the extraction timestamp; raw snapshots also have SHA-256 hashes.

Recorded alcohol is not uniformly a direct observation. The audited source
notes describe French monitoring-centre/imputed inputs, Japan's National Tax
Agency/imputed inputs, and Korean source changes from FAO to WHO surveys and
National Tax Service. A stable API source code does not expose every underlying
methodological transition: chart breaks based on code changes cannot detect all
such revisions. Consult the publisher's national notes before stronger claims.

### Licence and API lifecycle

[WHO legacy dataset terms](https://www.who.int/about/policies/publishing/data-policy/terms-and-conditions)
require attribution to WHO and contributing countries, specify public-health
use, and contain restrictions and third-party exceptions. Do not assume a
blanket CC BY licence from a different WHO portal applies to these downloads.
Check applicable terms before redistribution, commercial reuse or publishing
modified data products. Normalized values are not independent WHO endorsement.

Athena returned a retirement notice during research, and WHO warns of OData
migration. The audited Azure endpoint worked on this date; adapters are isolated
and archived bytes remain usable if the live service changes.

## Taiwan (ROC): HPA national-context source

### Verified secure download

- Dataset: [HPA 14462, current smoking among ages 18+ by sex](https://data.gov.tw/dataset/14462).
- [Official machine-readable metadata](https://data.gov.tw/api/front/dataset/detail?nid=14462).
- [Executed official portal CSV proxy](https://data.gov.tw/qc_download/dq_download_csv.php?nid=14462&md5_url=df0c81128fe792a3aae39bad57e6a36e).
- [Portal JSON representation used for a secondary cross-check](https://data.gov.tw/qc_download/dq_download_json.php?nid=14462&md5_url=df0c81128fe792a3aae39bad57e6a36e).
- [Original HPA resource](https://www.hpa.gov.tw/Pages/ashx/GetFile.ashx?lang=c&type=1&sid=199da8f3eb7640828c59c0dd4196da2f), retained in source provenance.

Direct HPA and `quality.data.gov.tw` downloads failed certificate validation in
this environment. The same-origin **data.gov.tw** proxy passed Requests and
curl verification without any CA changes; production retains certificate and
hostname checks. No insecure fallback is implemented.

The portal-converted CSV is a **non-real-time reference copy**, not a direct HPA
release or a guaranteed stable API. It is UTF-8 with five columns:

```text
年份別,有效樣本數,合計 (%),男性 (%),女性 (%)
民國102年,25003,18.0,32.5,3.3
```

Six annual rows are present, ROC years 102–107 → **2013–2018**. The pinned parser
requires that full year set, exact headers and valid percentages. A truncated
or changed-vintage response fails rather than silently shrinking/redefining the
series. The audited CSV SHA-256 is
`8ffa6a6abd7cd87757f3f0efaf65095acb9c2b7f5c2e9f7adf386a56430983c4`.
All six CSV dictionaries matched the portal's JSON representation; this is a
format cross-check, not an independent statistical source.

### Definition and limitations

[HPA indicator definitions](https://www.hpa.gov.tw/Pages/List.aspx?nodeid=1717)
and [survey/methodology notes](https://www.hpa.gov.tw/Pages/List.aspx?nodeid=1710)
define current cigarette smoking as more than 100 lifetime cigarettes and
smoking in the preceding 30 days, with historical questionnaire formulations.
The published denominator is completed respondents aged 18+, including
nonsmokers. Effective sample size is not the national population or smoker count.

The dataset describes adjustment to the **2000 Taiwan population**. This is not
the WHO standard-population estimate for ages 15+, and cigarettes are not all
smoked-tobacco products. The chart is isolated as national context; other
countries are explicitly outside its scope. Published adjustment, telephone
sampling, nonresponse and geographic sampling coverage limit interpretation.

Metadata resource updates in 2025/2026 do not establish those reference years.
The official results HTML includes newer figures, but they are not spliced into
this CSV. A newer audited machine-readable release is a follow-up, not a hidden
extension of this snapshot.

[Open Government Data License 1.0](https://data.gov.tw/license) applies with
agency/source attribution. The portal proxy and original-resource URLs are both
retained; no personal records or API credentials are required.

### Alcohol alternatives rejected for this release

HPA datasets 14487/14488 provide older alcohol-use/binge-drinking **percentages**
for ages 18+, not litres per person aged 15+. A newer NHIS report also has
different age/denominator strata. These cannot fill the WHO recorded-consumption
cell or be converted to litres from the available aggregates. A separately
identified Taiwanese alcohol-survey indicator needs its own complete contract.
The checked OECD tobacco/alcohol latest-observation downloads did not contain a
separate Taiwan observation either; this is not a claim about every OECD table.

## Pipeline, presentation and validation

The source registry feeds normal archival fetching, offline
[`addiction_pipeline.py`](../src/france_dashboard/addiction_pipeline.py),
quality gates and the existing medallion outputs. Schema
`common-observation-v2` adds `value_lower`, `value_upper` and `measure_type`;
existing columns remain compatible. The generated catalogue includes all three
addiction contracts. Older gold snapshots without bounds still load.

WHO smoking is plotted as unconnected points with uncertainty bars. Annual
alcohol and HPA lines stop at gaps or source breaks. The availability matrix
reports usable coverage for all 15 countries within the selected year range.
A collapsed provenance table shows the latest usable observation per selected
country, **not** a synchronous comparison; CSV retains complete row provenance.
Charts and CSV share countries/year filters, while the comparison table uses
its explicitly selected period within that range.

Offline regressions cover parser dimensions, count completeness, nulls/zeros,
projection rejection, HPA calendar/header/full-year checks, definition and
uncertainty quality gates, bronze-to-gold integration, source breaks, safe
refresh failure, first-entry selection state, missing-country rows, common-year
logic, bounded provenance and CSV metadata. Live smoke checks also exercised
Dash's HTTP layout/dependency/health endpoints and generated real-data figures
and exports. A browser visual review was not performed.

See [the indicator catalogue](indicator-catalog.md) for the broader dashboard
and [the README](../README.md) for general development commands.
