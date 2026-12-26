# Logement : audit des sources (prix DVF, taxe foncière REI, contours)

## Objectif et statut

Ce document prépare la future page **Logement** : prix médian des ventes de
maisons et d'appartements par département, région et France, et évolution de
la taxe foncière sur les propriétés bâties (TFPB). Il s'agit de l'audit de
faisabilité (« vague 0 ») écrit avant le code. **La page est en ligne depuis le
26 décembre 2026** ; ce qui a été construit est décrit dans le
[catalogue des indicateurs](indicator-catalog.md#housing-indicators) et la
[couverture des données](data-coverage.md#housing--dvf-and-rei). Les chiffres
ci-dessous restent ceux de l'audit.

Dernier contrôle : **18 décembre 2026**. Les fichiers ont été téléchargés dans
un répertoire temporaire, hors du dépôt. Aucune donnée DVF brute n'est
versionnée, ni dans la démo ni en Gold.

## Synthèse des décisions

| Sujet | Décision |
|---|---|
| Prix | DVF brut DGFiP comme source primaire, archivé à chaque publication. Clé de mutation : celle de geo-DVF (Etalab) n'est pas reprise telle quelle ; voir plus bas. |
| Années de prix | 2022 à 2025, années complètes. 2021 (2ᵉ semestre seul) et 2026 (1ᵉʳ semestre) sont partielles. |
| Taxe foncière | REI DGFiP, un fichier par année, lu par nom de colonne. |
| Revalorisation | Coefficient recalculé depuis l'IPCH Eurostat selon la formule du BOFiP, contrôlé contre les valeurs publiées. |
| Carte | Contours administratifs 2026, niveau **1000 m** (338 Ko), sous licence **ODbL**. |

## 1. DVF (Demandes de valeurs foncières), DGFiP

- Jeu de données : <https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres/>,
  Licence Ouverte 2.0 et conditions générales d'utilisation DGFiP : pas de
  réidentification des personnes, pas d'indexation par des moteurs de recherche
  externes.
- Publication du 12 octobre 2026 : 2021 S2, 2022, 2023, 2024, 2025 et 2026 S1.
  Chaque publication **remplace** les fichiers précédents : la profondeur reste
  de cinq ans environ. L'historique n'existera que si chaque publication est
  archivée en Bronze (avec son SHA-256).
- Fichier audité : `valeursfoncieres-2024.txt.zip`, 65,4 Mo compressé, 468 Mo
  décompressé, 3 505 340 lignes, 43 colonnes séparées par `|`, UTF-8, décimales
  à virgule, dates `JJ/MM/AAAA`. SHA-256 :
  `eb01387607144851e53723740499a22425748543754a1b6f4a82f4de7726e26b`.
- Colonnes toujours vides en 2024 : `Identifiant de document`,
  `Reference document`, `1` à `5 Articles CGI`, `Identifiant local`. **Il n'y a
  donc aucun identifiant de mutation dans le fichier brut.**
- Natures de mutation (lignes) : Vente 3 264 011 ; VEFA 172 335 ; Echange
  48 768 ; Adjudication 10 066 ; Vente terrain à bâtir 7 740 ; Expropriation
  2 420.
- Types de local (lignes) : vide (terrain seul) 1 461 780 ; Dépendance 911 912 ;
  Maison 548 981 ; Appartement 470 995 ; Local industriel/commercial 111 672.
- Départements présents : 97. **Absents : 57, 67, 68 (Livre foncier
  d'Alsace-Moselle) et 976 (Mayotte).** Corse en `2A`/`2B`, DOM en 3 caractères.
- 38 577 lignes sans valeur foncière.

### Clé de mutation et règle « un seul bien »

Une mutation (une vente) est répétée sur plusieurs lignes : une par local et par
parcelle, **et une par nature de culture** de la parcelle (sol, jardin…). La
valeur foncière est celle de toute la mutation, répétée sur chaque ligne.

Deux clés ont été comparées sur 2024 :

- clé reconstruite sur le fichier brut : date, nature, valeur, commune, numéro
  de disposition ;
- `id_mutation` de **geo-DVF** (Etalab, <https://files.data.gouv.fr/geo-dvf/>).

Résultats : 20 984 identifiants geo-DVF regroupent plusieurs clés brutes (geo-DVF
réunit plusieurs dispositions d'un même acte), et 7 150 clés brutes recouvrent
plusieurs identifiants geo-DVF (ventes distinctes au même prix, même jour, même
commune). L'écart touche environ 2 % des mutations.

Le fichier geo-DVF consulté date du 18 mai 2026 : il suit la publication DGFiP
d'avril avec un retard, et n'archive pas les années retirées. **Décision :** la
source primaire reste le fichier DGFiP, archivé. La clé de geo-DVF sert de
contrôle croisé. La clé finale sera fixée en vague 1, avec un test sur les deux
cas de désaccord ci-dessus.

Règle de comptage des biens, validée sur 2024 : un bien est une combinaison
distincte (surface réelle bâtie, nombre de pièces, numéro du 1ᵉʳ lot) dans la
mutation, **pas une ligne**. Sur 85 155 ventes de maisons à plusieurs lignes,
70 400 n'ont qu'un seul bien répété (même surface, même nombre de pièces, souvent
sur la même parcelle). Compter les lignes écarterait ces ventes à tort.

Périmètre retenu : nature `Vente`, exactement un bien du type (`Maison` ou
`Appartement`), aucun autre local bâti (les `Dépendance` sont admises), valeur
supérieure à 1 000 €.

### Contrôle croisé avec Statistiques DVF (2024, par département)

Statistiques DVF (DINUM, <https://www.data.gouv.fr/fr/datasets/statistiques-dvf/>)
publie des comptes et des médianes mensuelles. Comparaison de nos comptes annuels
à la somme de leurs comptes mensuels, et de notre médiane €/m² à la médiane de
leurs médianes mensuelles :

| Type | Ventes retenues | Médiane prix | Médiane €/m² | Comptes / Stat. DVF (médiane, min–max) | €/m² / Stat. DVF (médiane, min–max) |
|---|---|---|---|---|---|
| Maisons | 408 232 | 197 728 € | 2 105 € | 0,995 (0,981–1,003) | 1,003 (0,936–1,049) |
| Appartements | 310 197 | 160 000 € | 3 226 € | 0,981 (0,817–0,994) | 0,993 (0,891–1,035) |

Les maisons concordent à 1 % près. Les appartements sont un peu moins nombreux
chez nous dans quelques départements (92 et 974 : 0,89) : Statistiques DVF
admet d'autres combinaisons de locaux. L'écart sera documenté en vague 2.

Seuils (n ≥ 30 publié, n < 100 signalé), 2024 : **aucun** département sous 30.
Paris compte 105 ventes de maisons (médiane 1 334 400 €, écart interquartile
755 000 – 2 447 810 €) : publiable, mais proche du seuil. Pour les appartements,
seule la Creuse (23) passe sous 100 (90 ventes).

## 2. REI (fichier de recensement des éléments d'imposition), DGFiP

- Jeu de données : <https://www.data.gouv.fr/fr/datasets/impots-locaux-fichier-de-recensement-des-elements-dimposition-a-la-fiscalite-directe-locale-rei-4/>,
  Licence Ouverte 2.0. Fichiers annuels de 1982 à 2025, en pièces jointes sur
  data.economie.gouv.fr. Le nom de la pièce jointe n'est pas régulier
  (`rei_2024_fichier_notice_trace_zip` mais `rei_2025_fichier_notice_tracezip`) :
  les URL seront listées une à une dans le registre.
- Chaque archive contient le fichier, une notice PDF et un dictionnaire des
  variables (`TRACE_REI_<année>.xlsx`).

| Année | Fichier | Format | Taille (Mo, décompressé) | Colonnes |
|---|---|---|---|---|
| 2020 | `REI_COMPLET_2020.xlsx` | xlsx | 152 | – |
| 2021 | `REI_2021.xlsx` | xlsx | 136 | – |
| 2022 | `REI_2022.xlsx` | xlsx | 141 | – |
| 2023 | `REI_2023_V2.csv` | CSV `;`, ISO-8859-1, CRLF | 112 | 1 104 |
| 2024 | `REI_2024.csv` | CSV `;`, ISO-8859-1, CRLF | 118 | 1 101 |
| 2025 | `REI_2025.csv` | CSV `;`, ISO-8859-1, CRLF | 112 | 1 043 |

Le nombre de colonnes varie : la lecture se fera **par nom**, jamais par
position. Les années xlsx (2020 à 2022) n'ont pas de codes en en-tête mais des
**libellés** (« FB - COMMUNE / BASE NETTE ») : la colonne de chaque variable est
donnée par son numéro dans le dictionnaire `TRACE`, contrôlé par le libellé. Le
fichier 2020 encode en plus les caractères à la manière d'Excel (`_x0020_` pour
une espace, y compris dans les cellules : `_x0030_1` pour « 01 »), et sa feuille
fait 1,3 Go de XML : l'en-tête est lu en flux, sans ouvrir le classeur. Les dictionnaires 2020 à 2025 contiennent tous les codes TFPB utilisés
ci-dessous.

### Variables TFPB retenues (« FB » dans le dictionnaire)

| Bénéficiaire | Base nette | Taux net | Montant |
|---|---|---|---|
| Commune | `E11` | `E12` | `E13` |
| Syndicats | `E21` | `E22` | `E23` |
| EPCI à fiscalité propre (GFP) | `E31` | `E32` | `E33` |
| Département (**jusqu'en 2020**) | `E41` | `E42` | `E43` |
| TSE | `E51` | `E52` | `E53` |
| TSE autres (EPFL) | `E51A` | `E52A` | `E53A` |
| GEMAPI | `E51gGEMAPI` | `E52gGEMAPI` | `E53gGEMAPI` |

Autres : `E14` nombre d'articles (commune), `E12VOTE` taux voté, `F13` montant
total de TEOM (série séparée, jamais ajoutée à la TFPB). Le fichier 2021 fournit
`E12VOTE_2020`, le taux communal 2020 reconstitué (taux communal + taux
départemental) : c'est la variable du **test de continuité 2021**.

### Contrôle 2024

34 940 communes, 103 codes département, dont 57, 67, 68 et **976 (Mayotte,
17 communes)**, ainsi que 977 et 978 (Saint-Barthélemy, Saint-Martin) qui seront
exclus. Total France : base communale 105,2 Md€, produit TFPB 42,3 Md€, 28,6
millions d'articles, taux moyen Σproduit / Σbase de 40,3 %. Taux moyen
départemental : médiane 45,3 %, de 19,5 % (Mayotte) à 67,8 %. Paris : 20,8 %.

Le REI couvre l'Alsace-Moselle, mais pas DVF : la comparaison prix / taxe se
fera sur le même ensemble de départements.

## 3. Coefficient de revalorisation des valeurs locatives

Depuis 2018, l'article 1518 bis du CGI fixe le coefficient à
1 + (IPCH novembre N-1 − IPCH novembre N-2) / IPCH novembre N-2, s'il est
positif, arrondi au millième (BOFiP `BOI-IF-TFB-20-20-20-20`, § 20, version du
10 juin 2026). L'exemple du BOFiP (124,33 et 123,36, soit 1,008) reprend
exactement les IPCH France de novembre 2025 et novembre 2024 publiés par
Eurostat (`prc_hicp_midx`, `CP00`, base 2015). Ce jeu s'arrête en décembre 2025 ;
la suite est `prc_hicp_minr` (ECOICOP 2, `coicop18=TOTAL`), qui donne les mêmes
valeurs et un coefficient **1,031 pour 2027** (IPCH de novembre 2026 : 128,23 ;
valeur publiée non encore vérifiée).

| Année | IPCH nov. N-1 | IPCH nov. N-2 | Coefficient calculé | Valeur publiée |
|---|---|---|---|---|
| 2018 | 101,80 | 100,55 | 1,012 | – |
| 2019 | 104,00 | 101,80 | 1,022 | – |
| 2020 | 105,27 | 104,00 | 1,012 | – (voir note) |
| 2021 | 105,50 | 105,27 | 1,002 | – |
| 2022 | 109,09 | 105,50 | 1,034 | 1,034 |
| 2023 | 116,81 | 109,09 | 1,071 | 1,071 |
| 2024 | 121,32 | 116,81 | 1,039 | 1,039 |
| 2025 | 123,36 | 121,32 | 1,017 | 1,017 |
| 2026 | 124,33 | 123,36 | 1,008 | 1,008 |

La formule reproduit les cinq valeurs publiées. **Décision :** le pipeline
recalcule le coefficient depuis l'IPCH et vérifie les années publiées. Note
2020 : la loi de finances pour 2020 a limité la revalorisation des locaux
d'habitation à 0,9 % pour la **taxe d'habitation** sur les résidences
principales. Le coefficient TFPB de 1,012 reste à confirmer dans un texte
officiel avant de servir à une base 2020 ; la page part de 2022.

## 4. Contours (carte)

- Jeu de données : « Contours administratifs »
  (<https://www.data.gouv.fr/fr/datasets/contours-administratifs/>), dérivé
  d'IGN ADMIN EXPRESS. **Licence ODbL** (et non Licence Ouverte, comme
  indiqué dans le plan initial) : attribution obligatoire ; une base dérivée
  diffusée doit rester sous ODbL.
- Niveaux de généralisation : 5 m, 50 m, 100 m, 1000 m. Départements 2026 :
  1000 m = 338 Ko, 100 m = 2,75 Mo. **Choix : 1000 m**, suffisant pour une carte
  départementale et léger pour un Raspberry Pi.
- 109 entités (`code`, `nom`, `region`), dont 57, 67, 68 et 976 (hachurés « non
  couvert par DVF ») et les collectivités d'outre-mer 977–989 (exclues). Les DOM
  sont à leurs coordonnées réelles : il faudra des encarts ou le tableau à côté.

## 5. Points ouverts pour la vague 1

1. Fixer la clé de mutation et tester les deux cas de désaccord avec geo-DVF.
2. Expliquer l'écart des comptes d'appartements avec Statistiques DVF dans 92 et
   974.
3. Lire les années xlsx (2020 à 2022) sans charger tout le classeur : la lecture
   complète est lente. Envisager une conversion unique en Bronze.
4. Mesurer le test de continuité 2021 (`E12VOTE_2020` contre `E12` + `E42` de
   2020).
5. Confirmer le coefficient TFPB 2020 dans un texte officiel.

État au 25 décembre 2026 (jalon M3) : les points 1, 3 et 4 sont traités (voir
les notes de mise en œuvre des ADR 0003 et 0004). Le point 2 reste ouvert ;
le point 5 aussi, mais il ne bloque rien puisque la page part de 2022.
