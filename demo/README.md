# Demo sample

`make demo` serves the dashboard from `demo/gold/`, a small extract of a real
Gold table. It does not download, prepare, read or write anything in `data/`.
A banner at the top of the page labels the data as a demo sample. Its version is in the
page footer and in the tooltip of the preparation date.

Every row is copied unchanged from the parent table, including source ID,
release, retrieval time, status, breaks and notes. Nothing is simulated.
`manifest.json` records the sample's SHA-256, the parent dataset version, the
selection rules, the licence of each included source and the reason for each
exclusion.

## What is missing

- **Excluded for licence reasons:** IMF WEO, OECD PISA, UNESCO UIS, both WHO
  GHO series, and the Taiwanese DGBAS, MOE and MOI series. Their recorded terms
  are restrictive or do not clearly allow redistribution. Exclusion is a
  cautious choice, not a legal conclusion.
- **Reduced:** regional recorded crime covers France, Île-de-France and
  Provence-Alpes-Côte d'Azur; Camme starts in January 2020; international
  series start in 2018 for a subset of countries; the sector and car series
  keep 1995 and the years from 2015, and the monthly car index starts in
  January 2023.

**Logement** has France figures for every year, 2022–2025, so the headline,
the tax chart and the comparison work for any year. Region and department
figures are kept for 2025 only: for other years the map is grey and the ranking
empty. Every price row aggregates at least 30 sales and tax rows aggregate
communes; no single sale is in the sample.

In **International et comparaisons**, indicators missing from the sample stay
listed but cannot be selected. The economy section opens on a World Bank series
for six countries and the demography section on births. The addiction section
only has the national Taiwan (ROC) series, which no other country can be
compared with. A shared link to a missing indicator shows that it has no data.

All the context series are included: life expectancy, inflation, at-risk-of-poverty
rate, tertiary attainment, early leavers, housing cost overburden and homicide rate.
The **Sources et méthodes** tab repeats these limits in French.

The **Religion** and **Disponibilité des données** sections use curated content in
the code, so they are identical in the demo and in a full run.

## Licences

The French administrative and Insee sources are under Licence Ouverte 2.0,
Eurostat data under its reuse policy, DGFiP DVF under the Licence Ouverte 2.0
and the [DGFiP terms of use](https://static.data.gouv.fr/resources/demandes-de-valeurs-foncieres/20201026-172435/conditions-generales-dutilisation-20201016.pdf), World Bank WDI and ILOSTAT under CC BY 4.0,
and the Taiwan (ROC) HPA series under the Open Government Data License 1.0.
Links are in `manifest.json`. The publishers do not endorse this extract.

The source registry records Insee data as subject to "Insee reuse conditions".
Those [conditions](https://www.insee.fr/fr/information/2008466) place data
published on insee.fr under Licence Ouverte 2.0 unless stated otherwise. The
census file was downloaded from data.gouv.fr, whose page does not specify a
licence; Insee also distributes the
[2021 file on its own site](https://www.insee.fr/fr/statistiques/8268848).

## Rebuild

Maintainers with a complete `data/gold/` can run `make demo-fixture`. The
selection uses source, geography and period only, never values. A source that
has not been reviewed in `scripts/build_demo_fixture.py` is excluded by default.
