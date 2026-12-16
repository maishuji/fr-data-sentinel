# Religion indicators — initial source and comparability audit

**Status: curated Insee TeO2 France, ONS England/Wales and small Pew East Asia panels integrated; automated ingestion and detailed Pew metadata remain open.** This note records the first feasibility review for France, the existing selected European countries, Taiwan, Japan, and South Korea. It is not an implementation contract. Religion is sensitive personal information, and unlike source concepts must remain separate.

## Non-negotiable construct boundaries

The dashboard must distinguish:

- **self-declared affiliation**: whether and how a respondent identifies with a religion;
- **belief or religiosity**: subjective belief, importance, or self-rated religiosity;
- **practice**: attendance, prayer, rites, or participation;
- **administrative membership**: membership recognized by a church or legal system;
- **religious infrastructure**: registered organizations, juridical persons, temples, shrines, churches, or worship sites.

These measures answer different questions. Institution counts must never be presented as the number or share of believers. Religion must not be inferred from nationality, origin, names, food consumption, or local places of worship.

## Initial source matrix

The detailed decision matrix is maintained in [`religion-source-matrix.md`](religion-source-matrix.md). It records the source ID, construct, exact variable/table, universe, denominator, period, weighting, uncertainty, missingness, access/reuse terms, attribution, and the accepted/conditional/deferred decision for each candidate.

| Geography | Candidate source | Measure and universe | Initial decision |
| --- | --- | --- | --- |
| Selected European cohort | [European Social Survey Round 9](https://doi.org/10.21338/ess9e03_3) | Harmonized affiliation (`rlgblg`), self-rated religiosity (`rlgdgr`), attendance (`rlgatnd`), and prayer (`pray`) for residents aged 15+ in private households; probability samples and analysis weights | Optional later harmonized comparison candidate. Audit country fieldwork dates, valid-response denominators, `anweight`, sample sizes, uncertainty, access and derived-output reuse before ingestion. |
| France | [Insee, La diversité religieuse en France](https://www.insee.fr/fr/statistiques/6793308) and TeO2 2019–2020 | Official Ined–Insee survey context for ages 18–59 in metropolitan ordinary housing; affiliation and practice | Separate France context only. France has no current census religion variable; TeO2 is not a whole-population denominator and must not replace an ESS France observation. |
| Taiwan | [MOI registered-temple dataset](https://data.gov.tw/dataset/8203) and [Taiwan Social Change Survey/SRDA](https://srda.sinica.edu.tw/) | MOI administrative temple/organization counts; TSCS/ISSP weighted adult affiliation, belief and practice | Keep institutional and survey views separate. Taiwan OGL 1.0 applies to the MOI open dataset; TSCS/ISSP access and derived-output terms are dataset-specific. Syncretic practice limits exclusive denomination categories. |
| Japan | [Agency for Cultural Affairs Survey on Religious Statistics](https://www.bunka.go.jp/tokei_hakusho_shuppan/tokeichosa/shumu/index.html) and [e-Stat](https://www.e-stat.go.jp/stat-search?page=1&toukei=00401101) | Annual religious juridical persons, organizations, sites, teachers and organization-reported adherent records | Institutional context is feasible. Do not calculate an adherent population share: affiliations overlap, organization definitions differ, and reported records exceed Japan’s population. Audit a separate survey source for individual affiliation/practice. |
| South Korea | [KOSTAT/KOSIS `DT_1PM1502`](https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1PM1502) | 2015 Population and Housing Census 20% sample estimates by religion; Korean nationals in scope, excluding special enumeration districts | Strong official national affiliation snapshot. Use the table total as denominator, preserve “no religion”, and label it as 2015 rather than current. Historical years require separate table and definition audits. |

## Reassessment: freely readable aggregate observations (2026-10-27)

**ONS follow-up, 2026-10-29:** The official [Census 2021 Religion bulletin](https://www.ons.gov.uk/peoplepopulationandcommunity/culturalidentity/religion/bulletins/religionenglandandwales/census2021) and [TS030 v3 API metadata](https://api.beta.ons.gov.uk/v1/datasets/TS030/editions/2021/versions/3) were rechecked. The bulletin's main points give four national figures on the all-usual-resident denominator: Christian 46.2%, no religion 37.2%, Muslim 6.5%, and Hindu 1.7%; the question response rate is 94.0%. The TS030 CSV metadata describes local-authority geography, so none of these national figures was calculated by adding its local rows. The four values have been added as a selected, explicitly partial distribution, not a complete set of affiliation categories.

The original audit overemphasised access to survey microdata. The [Insee Figure 2 workbook](https://www.insee.fr/fr/statistiques/fichier/6793308/IMMFRA23-D2.xlsx) was downloaded and inspected on 2026-10-27: sheet 2 row 46 (`Ensemble`) has values 51, 29, 9, 10, 0, 1, 1 for `Sans religion`, `Catholiques`, `Autres chrétiens`, `Musulmans`, `Juifs`, `Bouddhistes`, `Autres`. Rounded entries total 101%, not a transcription error; 0% is a rounded value, not proof of no Jewish respondents. The figure row supplies no cell-level sample size or uncertainty. The official ONS Census API metadata for dataset `TS030`, edition `2021`, version `3` was also checked; it links to a downloadable CSV whose national estimates match the ONS report headline values. The full CSV contains lower-tier local authority rows and was not incorporated wholesale. Pew’s cited report and summary text were reviewed for the three published no-religion shares; **country-specific bases and uncertainty remain unavailable in those summaries**. Published aggregate tables can support **country-specific snapshots** without ESS/ISSP registration or respondent-level processing:

- [Insee/Ined TeO2, *La diversité religieuse en France*](https://www.insee.fr/fr/statistiques/6793308) publishes the national **Ensemble** row of Figure 2 and a downloadable XLSX (49 KB). For metropolitan residents aged 18–59 in ordinary housing in 2019–2020, 51% report no religion, 29% Catholic, 9% other Christian and 10% Muslim (published rounded categories need not sum to exactly 100%). The paper says 1% declined the religion question. Figure 5a (attendance) and 5b (prayer) have **different denominators**: people declaring a religion. The [Insee legal notice](https://www.insee.fr/fr/information/2008466) (updated 13 April 2026) includes publications and downloadable public files under Licence Ouverte 2.0 unless stated otherwise; no contrary notice was found on this TeO2 publication or workbook. Attribute Ined–Insee, `Source : Insee` and the publication date. This supports the curated four-category snapshot and its CSV export, not an unreviewed automated refresh. These are already usable as cited published observations, not a census of all ages.
- [ONS Census 2021 religion, England and Wales](https://www.ons.gov.uk/peoplepopulationandcommunity/culturalidentity/religion/bulletins/religionenglandandwales/census2021) and official dataset [TS030 version 3 metadata](https://api.beta.ons.gov.uk/v1/datasets/TS030/editions/2021/versions/3) were checked. The metadata offers XLSX/CSV downloads; the ONS page states Open Government Licence v3.0 except where stated. Religion is voluntary, answered by 94.0% of usual residents; percentages use **all usual residents**, including non-respondents. The bulletin publishes 46.2% Christian and 37.2% no religion; its main points also give 3.9 million Muslim (6.5%) and 1.0 million Hindu (1.7%). These four selected categories form a partial distribution, not 100%; England and Wales is not the whole UK. The downloaded CSV's geographic rows are lower-tier local authorities, so the dashboard uses explicitly published national bulletin text rather than summing local records. Other groups are not inferred from the local CSV.
- [Pew Research Center, *Religion and Spirituality in East Asian Societies*](https://www.pewresearch.org/religion/2024/06/17/religion-and-spirituality-in-east-asian-societies/) publishes aggregate results and report materials for **Taiwan, Japan and South Korea** (also Hong Kong and Vietnam), from a probability survey of adults conducted June–September 2023 and weighted to population benchmarks. It distinguishes identity, beliefs and ritual practice. For Taiwan, **27% report no religion**, while **87% believe in karma**: these are different constructs, not contradictory estimates. The [Pew terms](https://www.pewresearch.org/about/terms-and-conditions/) permit attributed excerpts and derivatives but not republication of substantially complete content, require a disclaimer, and prohibit implying Pew endorses a cause or religion. Section 13 of Pew's terms additionally requires the exact disclaimer “Pew Research Center bears no responsibility for the analyses or interpretations of the data presented here. The opinions expressed herein, including any implications for policy, are those of the author and not of Pew Research Center.” when using survey datasets; translated content requires a separate translation disclaimer. The report and six-facts summary directly publish no-religion affiliation estimates: Taiwan 27%, Japan 42%, South Korea 52%. Survey methods describe 10,390 adults overall, probability selection, demographic weighting and telephone interviews in these places. The per-country n, item bases and margins are not given in these summaries. The dashboard includes only these three public-text figures, their citation, and Pew's translation disclaimer; it does not import or republish the dataset/topline. Do not automate scraping or wholesale republishing.
- [Taiwan MOI registered temples](https://data.gov.tw/dataset/8203) are openly licensed administrative institutions, **not** individual religious affiliation. The [Executive Yuan religion overview](https://www.ey.gov.tw/state/E70DAA47FB50A9B4) calls its 2022 figure temple-category *followers* (寺廟類別信徒人數). Those records do not establish unique persons or a population denominator and that page carries separate copyright language. No freely downloadable official Taiwanese **individual-response** affiliation table with a verified licence was confirmed in this investigation.

**Revised recommendation:** retain the Religion milestone and continue with explicitly labelled national snapshots from published aggregates. Curated TeO2 France, partial ONS England/Wales and three Pew East Asia “no religion” estimates are integrated as source-specific panels and listed as published snapshots in the availability matrix; do not combine them into a ranked cross-source series. Pew detailed topline bases and per-country uncertainty remain unavailable in the cited summaries, not a prerequisite for these clearly caveated published-text values. ESS/ISSP microdata and Taiwan institution data are optional later work, not prerequisites. Keep no-data states for countries without approved aggregates.

## Europe feasibility

Eurostat does not provide a harmonized religion variable in its mandatory census programme. National censuses and administrative systems therefore cannot be merged into one European series without changing constructs. Examples include voluntary census affiliation in parts of the United Kingdom, annual Swiss sample-survey affiliation, and administrative public-law church membership in Germany or Church of Denmark membership. These are useful country context only when labelled separately.

ESS Round 9, integrated edition 3.3, is a possible later common European candidate because it uses shared core questions across the project’s selected European cohort. The official ESS portal and methodology pages confirm that Round 9 fieldwork took place in 2018/19, that religion is part of the core questionnaire, and that `anweight` is the recommended analysis weight. The final production country list must still be taken from the downloaded edition 3.3 metadata rather than inferred from a general participating-country page. Access is free after simple registration for not-for-profit use; derived dashboard-output and CSV redistribution terms remain an explicit gate.

Publication must retain:

- actual country fieldwork period;
- target universe and private-household exclusion;
- analysis weight;
- valid-response denominator;
- unweighted sample size;
- refusal/missing share;
- confidence interval or another documented uncertainty presentation.

Detailed denomination categories differ by country and are deferred until a category-mapping review establishes that they can be displayed without manufacturing equivalence.

## Asian country constraints

### Taiwan

Registered temples are administrative entities, not residents. Exact addresses, telephone numbers, business identifiers and responsible-person fields are unnecessary for this dashboard and must not be published. For individual measures, the published Pew adult survey is an immediately readable candidate; ISSP/TSCS can be considered for a later harmonized series. “No religion” does not necessarily mean no ritual practice, ancestor rites, temple visits, or folk-religious belief.

### Japan

The Agency for Cultural Affairs publishes robust administrative counts of religious juridical persons and organizations. Its adherent records are not unique people: one person can appear under multiple traditions and organizations use different definitions. The 2024-reference total reported in the 2025 yearbook exceeds Japan’s population, directly demonstrating that it cannot be a prevalence denominator. Institution-density rates may be considered only as explicitly institutional measures with a separately sourced same-year population.

### South Korea

KOSIS `DT_1PM1502` provides self-reported 2015 affiliation categories and “no religion”. It is a 20% census sample estimate for Korean nationals in its published universe, not the full resident population including foreigners. Later social-participation tables are not updates to affiliation and must not be substituted.

## Privacy and safety rules

- Publish aggregate observations only; never expose survey respondents or attempt re-identification.
- Preserve publisher suppression and reliability flags.
- Require a minimum-cell/reliability policy before detailed denomination, geography, age, origin, ethnicity, or political cross-tabs.
- Do not combine religion with immigration/origin or crime indicators without a separate research, ethics, disclosure, and interpretation review.
- Remove personal/contact fields from administrative directories.
- Prefer national aggregates for the initial release; finer geography requires precision and community-safety review.
- Use neutral labels and avoid ranking language that implies social value, threat, authenticity, or causal effects.

## Proposed implementation sequence

1. Maintain the source/construct matrix for all selected countries; distinguish verified published figures, file extraction and redistribution rights.
2. Verify workbook licence/attribution for Insee, open ONS Figure 1 XLSX and check exceptions to its OGL notice, and manually audit Pew topline, country bases, question wording and intended excerpt/CSV reuse terms.
3. First implement separately labelled national snapshots only where those gates pass; do not rank unlike survey and census universes together. Show unavailable countries explicitly.
4. ESS9/ISSP harmonization is optional later work. KOSIS 2015 and MOI/ACA institutional contexts require their own source gates.
5. Define denominator, missingness, uncertainty, sample-size, licence and sensitive-data fields before writing connectors.
6. Implement fixture-first Bronze/Silver/Gold ingestion and strict construct/country validation.
7. Add a Religion tab with source/construct selectors, uncertainty and missing-country states, exact CSV export, and visible limitations.
8. Complete a privacy, terminology, comparability, and reader review before publication.

## Remaining unknowns before implementation

- Insee Figure 2 workbook row and general downloadable-file Licence Ouverte 2.0 notice are verified; figure-specific unweighted base/uncertainty are not published in that row and are labelled unavailable in the pilot.
- ONS API version 3 metadata and downloadable CSV endpoint are verified; the pilot uses bulletin-published national values, and does not parse the full geography-level CSV. No contrary file-specific licence notice was observed; preserve OGL attribution.
- The public Pew report and six-facts summary support the three integrated estimates, but detailed topline wording, per-country n, item bases and margins remain unavailable in the summaries; the UI flags these limits and links the exact sources.
- ESS9/ISSP metadata is needed only if a later harmonized series is selected; KOSIS, Taiwan MOI and Japan e-Stat extracts need their own version/reuse checks.
- A common uncertainty method and minimum-cell/reliability policy must be approved before any denomination or subnational output is displayed.

## Recommended first implementation scope

1. Keep the Insee Figure 2 France snapshot limited to its 18–59 metropolitan universe and rounded published values.
2. Keep the ONS England/Wales snapshot limited to the four published national categories (Christian, no religion, Muslim, Hindu); add others only from a verified national table with denominator preserved.
3. Keep the three Pew “no religion” aggregates as a cited excerpt; follow up on detailed per-country bases and margins before adding other questions or categories.
4. Keep MOI/ACA institutional data separate; KOSIS 2015 is optional dated Korean-national context, not a substitute for 2023 Pew.
5. Keep countries without approved data explicitly unavailable; defer harmonized ESS9/ISSP comparison.

## Current decision

**Curated TeO2 France, partial ONS England/Wales and three Pew East Asia aggregates are integrated; automated ingestion and final review remain open.** Pew values are not ranked, and missing country bases/margins are visible. ESS/ISSP registration is not a prerequisite. A single mixed-source country ranking or merged trend remains rejected.
