# Demo sample

`make demo` serves the dashboard from `demo/gold/`, a small extract of a real
Gold table. It does not download, prepare, read or write anything in `data/`.
The page header labels the data as a demo sample and shows its version.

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
- **Absent from the parent Gold table:** Insee Filosofi 2. The **Niveau de vie**
  tab therefore has no data in the demo.
- **Reduced:** regional recorded crime covers France, Île-de-France and
  Provence-Alpes-Côte d'Azur; Camme starts in January 2020; international
  series start in 2018 for a subset of countries.

In the **International** tab, the first indicator and the default country
selection depend on IMF data, so the tab opens empty in the demo. Choose one or
more countries, then unemployment, employment or a sector share of GDP; in the demography section, choose births, deaths or natural
change. The addiction section only has the national Taiwan (ROC) series.

The **Religion** and **Disponibilité des données** tabs use curated content in
the code, so they are identical in the demo and in a full run.

## Licences

The French administrative and Insee sources are under Licence Ouverte 2.0,
Eurostat data under its reuse policy, World Bank WDI and ILOSTAT under CC BY 4.0,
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
