# Research roadmap

This roadmap records candidate research and product extensions beyond the locked Phase 0 baseline. It is a sequence of investigations, not approval to publish an indicator: each candidate must pass the source, definition, comparability, and presentation checks below before implementation.

## Principles

- Keep the existing baseline stable. Do not silently promote a candidate into the MVP or change its scope without a separate decision.
- State the question and the evidence that could support or weaken each hypothesis before selecting measures.
- Keep observations, interpretations, and causal claims separate. Correlation is not causation; proxy indicators are not direct measurements of population composition or welfare.
- Prefer transparent, reproducible, well-documented sources. Use multiple sources where they genuinely provide independent checks, not merely to increase source count.
- Publish definitions, population/geographic scope, vintage, unit, denominator, breaks, uncertainty, and known limitations beside every result.
- Preserve missing values and incompatibilities rather than filling gaps or forcing unlike measures into a common series.

## Work sequence

### 1. Territorial living standards

**Status (2026-10-26): implemented as a 2023-only Filosofi 2 snapshot for France métropolitaine, regions and departments.** The Insee Melodi API is archived with manifest provenance; the pipeline validates both measures and geographic coverage; the dashboard exposes regional and departmental charts and CSV export. The implementation deliberately excludes communes and does not bridge the 2021/2023 methodological break. Remaining maintenance requirement: monitor live API schema/vintage changes. The API provides both measures for 14 regions and 97 departments. Commune poverty rates are mostly suppressed (29,512 confidential, 5,242 published, 14 missing). See the [source audit](filosofi-source-audit.md) for evidence and remaining checks.

**Question:** How do household living standards and poverty vary between French regions and within regions, and how have they changed over time where comparison is valid?

**Implementation and maintenance notes:**

1. The pipeline queries the official Melodi API for year 2023, `MED_SL` and `PR_MD60`, at `FRANCE-FM`, `REG` and `DEP`, follows only HTTPS pagination links on `api.insee.fr`, validates publication statuses and requires the audited coverage (1, 14 and 97 geographies per measure). It archives the page responses and manifest checksum/retrieval timestamp.
2. The dashboard presents the France métropolitaine reference and a selectable regional or departmental chart. Department labels use the validated 2026 code mapping, while the raw level/code remains in exports. CSV exports contain the selected geography level. Suppressed/missing values are not converted to zero.
3. The source is a live API, not an immutable publisher release. The archive makes each local retrieval reproducible but does not guarantee future API availability or identical responses. The Insee legal notice applies Licence Ouverte 2.0 with source/date attribution unless stated otherwise; retain archived vintages and the attribution metadata.
4. The optional historical track remains separate. Audit selected pre-2022 files and comparable boundaries within the *old* method before calculating any 5-/10-year changes. Never bridge the 2021–2023 methodological break.

Filosofi living standards do not measure housing costs, individual wages or current household conditions directly. The [source-audit note](filosofi-source-audit.md) records the source evidence, observed suppression, licence and department-label checks. The dashboard currently uses a regional/departmental bar chart with France métropolitaine as a separate headline, not a map; department labels use the validated 2026 code mapping. A later map needs a clear comparator, visible vintage, exact values on selection, and a table alongside it. Administrative-area size is not population weight. Do not display suppressed communes as zero or interpolate them.

**Vintage and break:** 2021 is the last income year in the *old* Filosofi series; 2022 was not produced; Filosofi 2 resumes in 2023 with different household/location concepts and reduced geographic coverage. Do not describe 2021 values as current, stitch 2021 and 2023 into a trend, or compute a growth rate across this break. Historical growth, if validated at all, must use comparable vintages within the older series.

**Product decision:** include the transparent 2023 snapshot with the caveats above; do not publish commune rates or a 2021–2023 trend. Never average commune medians to manufacture a department or regional median.

### 2. Projection feasibility (dependent on step 1)

**Status: deferred; no projection implementation authorized.** Assess whether the historical series are long and comparable enough to support projections. If so, test simple baselines against held-out historical periods before considering a more complex model. Present projections only as conditional scenarios, with assumptions, uncertainty ranges, last observed year and horizon; visibly separate projected values from observations. Do not rank territories by differences smaller than the uncertainty. If evidence is inadequate, explicitly defer projections rather than display false precision.

### 3. Demographic composition and population change

**Status: proposed; not started under this roadmap.** Audit existing population, immigrant/foreign-national, migration-flow and age-structure measures for definitions, coverage, breaks and viable territorial/time comparisons. Formulate hypotheses in testable terms and include evidence that could disconfirm them. No single proxy or aggregate demographic trend establishes an intention or outcome described as population replacement; distinguish nationality, birthplace, immigrant status, residence and migration flows as the source permits.

### 4. Food consumption and religiously certified products

**Status: proposed; not started under this roadmap.** Investigate whether comparable time series exist for halal products, pork and chicken. Distinguish sales, household purchases, apparent food availability and reported consumption; record per-capita denominators, survey questions, certification definitions, price changes, imports, retail coverage and methodology changes. Representative surveys may complement market/purchase data if sampling and question wording are documented and repeated comparably. These measures describe markets or reported practices; they do not identify consumers' nationality, origin or religion and cannot independently establish demographic change.

### 5. Places of worship

**Status: proposed; not started under this roadmap.** Audit possible inventories and administrative, parliamentary, heritage, and religious-organization sources for mosques/prayer rooms, synagogues, Buddhist temples, Christian places and other traditions. Define whether the unit is an active place of worship, association, historic building or multipurpose room; record closures, openings, reuse, source date and coverage. The preliminary OPR source describes a participatory inventory of religious buildings across religions and periods, with over 70,000 entries/items reported, but this is not by itself a historical count by religion or a count of currently active worship sites. Do not infer believer counts or population composition directly from building counts.

## Decision gates and deliverables

For each candidate, complete these gates in order:

1. **Question and construct:** define the claim, target population, unit of analysis, geography, and what evidence could challenge the initial hypothesis.
2. **Source audit:** establish primary source, method, licence, update cadence, coverage, uncertainty, revisions and known breaks.
3. **Comparability:** verify definitions, denominators, geography and vintages before computing changes or comparisons.
4. **Design review:** document a proposed view and its checks for missingness, suppression, outliers and alternate reasonable definitions. A coded prototype requires a separate explicit implementation request.
5. **Product decision:** accept, revise or defer the candidate in the research note; add a catalogue contract only if implementation is explicitly requested.
6. **Implementation and release (requires separate authorization):** only after the user's go-ahead, add code, source refresh, validation, provenance and regression tests, and a maintenance policy for stale data or source changes.

## Immediate next tasks

1. Monitor the Melodi API schema, coverage and source vintage during each refresh; preserve Licence Ouverte 2.0 attribution and the known update/retrieval dates.
2. Confirm the department mapping remains aligned with the 2026 Filosofi code set during each refresh; preserve geographic level with each code.
3. Independently reconcile France métropolitaine, Occitanie and Haute-Garonne against a published Insee table. Keep this 2023 snapshot separate from the 2021 Filosofi series.
4. Recheck the live API coverage and response schema before scheduled refreshes; retain each archived payload and manifest checksum.

Historical change is a separate optional audit. Never calculate a 2021–2023 growth rate or publish suppressed commune values.
