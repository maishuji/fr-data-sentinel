# Audit des sources — naissances, décès et solde naturel

Audit réseau effectué le **3 octobre 2026**, après lecture de `.private/plan-naissances-deces.md`, de `src/france_dashboard/sources.py` et de `src/france_dashboard/international_pipeline.py`. Périmètre : FR, DE, NL, SE, DK, GB, JP, KR, TW ; années civiles depuis 2000. Ce document ne modifie ni le pipeline ni les données.

**Convention obligatoire : le nom affiché de TW est exclusivement `Taiwan (ROC)`**, y compris dans les exports et les références visibles à une entité source. Les identifiants techniques et libellés originaux restent en bronze pour la traçabilité.

## 1. Décision recommandée

1. **Comparaison principale des taux : Banque mondiale WDI pour les huit pays couverts, ministère de l’Intérieur de Taiwan (ROC) pour TW**, de 2000 à **2024**, dernière année complète commune vérifiée pour ces sources. Il s’agit d’une comparaison multisource explicitement signalée, pas d’une série parfaitement harmonisée : WDI agrège des sources et des estimations différentes.
2. **Volumes et contrôle des taux européens : Eurostat `demo_gind`**, six pays, y compris le Royaume-Uni (`UK` dans l’API), 2000–2025 sans lacune pour les six indicateurs audités. Ne pas supposer une interruption au Brexit : les métadonnées officielles expliquent la reprise des transmissions britanniques en 2026.
3. **Volumes et taux TW : deux rapports nationaux complémentaires**, archive 2000–2016 et rapport actuel 2017–2025. Exclure le cumul partiel 2026 du contrat annuel.
4. **JP/KR : taux WDI exploitables ; volumes non validés par cet audit.** Conserver ces pays dans le sélecteur, avec état « volume indisponible ». Ne pas produire des comptes d’état civil à partir de `taux × population / 1 000`. Pour livrer les neuf pays en volume, une seconde vérification de fichiers nationaux JP/KR, ou d’une publication internationale de volumes, est nécessaire.
5. Ne pas remplacer discrètement WDI par Eurostat pour prolonger certaines courbes de taux : proposer un mode distinct « statistiques européennes et nationales » avec provenance visible, ou une sélection explicite de source. La dernière année commune doit être calculée par indicateur et par pays sélectionné, jamais fixée universellement à 2024/2025.

**Conclusion de disponibilité :** une vue des six indicateurs pour les neuf pays n’est pas entièrement sourcée en volumes. Une vue des deux taux bruts et de leur différence est réalisable pour les neuf pays, avec les réserves de champ TW et d’estimation WDI décrites ci-dessous.

## 2. Matrice pays × indicateur : observations non nulles vérifiées

`B` = naissances, `D` = décès, `N` = solde naturel ; `b`, `d`, `n` = taux correspondants pour 1 000 habitants. Une plage ci-dessous signifie couverture continue contrôlée dans les réponses/fichiers, non simple présence d’années dans les dimensions.

| Pays / code interne | Eurostat : B, D, N, b, d, n | WDI : b et d | WDI : n | Source nationale TW : B, D, N, b, d, n |
| --- | --- | --- | --- | --- |
| France / FR | 2000–2025, 26 valeurs par indicateur | FRA : 2000–2024, 25 valeurs chacun | différence calculable 2000–2024 | sans objet |
| Allemagne / DE | 2000–2025, 26 valeurs par indicateur | DEU : 2000–2024 | idem | sans objet |
| Pays-Bas / NL | 2000–2025, 26 valeurs par indicateur | NLD : 2000–2024 | idem | sans objet |
| Suède / SE | 2000–2025, 26 valeurs par indicateur | SWE : 2000–2024 | idem | sans objet |
| Danemark / DK | 2000–2025, 26 valeurs par indicateur | DNK : 2000–2024 | idem | sans objet |
| Royaume-Uni / GB | `geo=UK` : 2000–2025, 26 valeurs par indicateur | GBR : 2000–2024 | idem | sans objet |
| Japon / JP | aucune valeur renvoyée avec `geo=JP` | JPN : 2000–2024 | idem | non audité en fichier exploitable |
| Corée du Sud / KR | aucune valeur renvoyée avec `geo=KR` | KOR : 2000–2024 | idem | portail KOSIS accessible, volumes non vérifiés |
| Taiwan (ROC) / TW | aucune valeur renvoyée avec `geo=TW` | TWN : zéro résultat, données `null` | indisponible dans WDI testé | 2000–2016 + 2017–2025 : 26 valeurs par indicateur |

Aucun code WDI de naissances/décès **en volume** n’a été validé. `SP.POP.TOTL` est une population, non un événement ; `SP.DYN.TFRT.IN` est la fécondité (enfants par femme), non le taux brut de natalité. Leurs métadonnées ont été interrogées pour éviter cette confusion.

## 3. Eurostat : source européenne complète et directement exploitable

### URLs et codes vérifiés

- Table : <https://ec.europa.eu/eurostat/databrowser/view/demo_gind/default/table?lang=fr>
- Métadonnées officielles, lues : <https://ec.europa.eu/eurostat/cache/metadata/en/demo_gind_esms.htm>
- Requête réellement exécutée pour FR : <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_gind?lang=EN&geo=FR&sinceTimePeriod=2000>
- Même requête exécutée séparément avec `geo=DE`, `NL`, `SE`, `DK`, `UK`, `JP`, `KR`, `TW`.
- Requête ciblée recommandée : <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_gind?lang=EN&freq=A&geo=UK&indic_de=LBIRTH&sinceTimePeriod=2000>

La réponse FR indique `updated=2026-09-30T23:00:00+0200`. Les métadonnées indiquent une mise à jour au 27 juillet 2026. Conserver les deux dates distinctes ; cette date de réponse ne doit pas être extrapolée aux autres téléchargements.

Dimensions constatées : **`freq`, `indic_de`, `geo`, `time`**. **Pas de dimension `unit`, `sex` ou `age`** dans cette table. Ne pas copier les filtres des séries économiques existantes.

| `indic_de` vérifié | Libellé API | Unité et usage |
| --- | --- | --- |
| `LBIRTH` | Live births - total | personnes, naissances vivantes |
| `DEATH` | Deaths - total | personnes, décès toutes causes |
| `NATGROW` | Natural change of population | personnes, B − D |
| `GBIRTHRT` | Crude birth rate | pour 1 000 habitants |
| `GDEATHRT` | Crude death rate | pour 1 000 habitants |
| `NATGROWRT` | Crude rate of natural change of population | pour 1 000 habitants |
| `AVG` | Average population - total | population moyenne, dénominateur auxiliaire |
| `JAN` | Population on 1 January - total | stock au 1er janvier, pas un dénominateur de substitution |

### Valeurs témoins : 2025

| Pays | B | D | N | b | d | n |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| FR | 644 343 | 647 963 | −3 620 | 9,3 (p) | 9,4 (p) | −0,1 (p) |
| DE | 654 241 | 1 006 588 | −352 347 | 7,8 | 12,1 | −4,2 |
| NL | 164 870 (p) | 173 494 (p) | −8 624 (p) | 9,1 (p) | 9,6 (p) | −0,5 (p) |
| SE | 97 491 | 92 212 | 5 279 | 9,2 | 8,7 | 0,5 |
| DK | 59 443 | 58 185 | 1 258 | 9,9 | 9,7 | 0,2 |
| UK | 649 525 | 650 469 | −944 | 9,3 | 9,4 | 0,0 |

Absence de flag ≠ certification indépendante de résultat définitif. Le taux publié n’est pas nécessairement égal à la différence des **taux déjà arrondis** : DE 2025, 7,8 − 12,1 = −4,3, contre −4,2 publié ; UK présente un petit déficit en volume mais un taux arrondi à 0,0. Préférer `NATGROWRT` pour Eurostat.

### Définitions et limites confirmées dans les métadonnées

- Année civile des événements ; taux = événements / population moyenne × 1 000. Population moyenne Eurostat : moyenne arithmétique des stocks au 1er janvier de deux années consécutives.
- Population recommandée : résidence habituelle ; en pratique, registres et définitions nationales diffèrent. DK/NL/SE utilisent la résidence enregistrée ; DE a un champ de population classé « autre », avec événements sur résidence enregistrée ; FR/UK ont une population de résidence habituelle mais des événements classés « autre » dans la synthèse de champs.
- FR signifie France entière, non France métropolitaine (`FX`). Mayotte entre dans les événements à partir de 2014 ; les métadonnées détaillent également les changements de Saint-Barthélemy/Saint-Martin et les révisions de population. Documenter une rupture de champ en 2014, même si une observation n’est pas marquée `b`.
- DE : territoire après réunification ; révisions intercensitaires et de dénominateurs à prendre en compte.
- UK : population au 1er janvier interpolée à partir des estimations de milieu d’année ; retards d’enregistrement des décès, hypothèses de compensation des événements de non-résidents et des résidents à l’étranger. Ne pas substituer Angleterre-Galles au Royaume-Uni entier.
- Flags documentés : `p` provisoire, `e` estimé, `b` rupture, `f` prévision. Préserver la chaîne originale, y compris les combinaisons. Exclure `f` de la vue historique observée ; ne pas convertir une cellule manquante en zéro.
- Un même fichier peut contenir 2026 dans la dimension `time` pour les stocks : cela ne signifie pas disponibilité des événements annuels 2026. Les six séries contrôlées se terminent en 2025.

### Parsing JSON-stat

Lire `id`, `size` et `dimension[dimension_id].category.index` (objet code → position ou liste). L’index linéaire de `value`/`status` est celui des coordonnées dans l’ordre de `id`, dernière dimension variant le plus vite. Les dictionnaires sont clairsemés, à clés textuelles ; une clé absente est une absence, et la valeur numérique `0` est valide. Ne pas s’appuyer sur l’ordre des clés du JSON.

Le parseur existant `pipeline.parse_jsonstat_series` impose **une seule catégorie par dimension hors temps**. Pour le réutiliser sans le généraliser, télécharger une série par `(geo, indic_de)`, avec `freq=A` : 6 × 6 requêtes, plus `AVG` si utile. Une requête de pays renvoyant tous les indicateurs, comme celles de cet audit, nécessite au contraire un décodeur multidimensionnel.

## 4. Banque mondiale WDI : taux pour huit pays, pas TW

### Endpoints exécutés

- Métadonnées natalité : <https://api.worldbank.org/v2/indicator/SP.DYN.CBRT.IN?format=json>
- Métadonnées mortalité : <https://api.worldbank.org/v2/indicator/SP.DYN.CDRT.IN?format=json>
- Série : <https://api.worldbank.org/v2/country/JPN/indicator/SP.DYN.CBRT.IN?format=json&date=2000:2025&per_page=100>
- Autre exemple : <https://api.worldbank.org/v2/country/KOR/indicator/SP.DYN.CDRT.IN?format=json&date=2000:2025&per_page=100>
- Contrôle TW : <https://api.worldbank.org/v2/country/TWN/indicator/SP.DYN.CBRT.IN?format=json>
- Population, métadonnées : <https://api.worldbank.org/v2/indicator/SP.POP.TOTL?format=json>

Les deux taux ont été interrogés séparément pour FRA, DEU, NLD, SWE, DNK, GBR, JPN, KOR et TWN. Les huit pays couverts possèdent chacun 25 observations non nulles, 2000–2024 ; 2025 est `null`. TWN renvoie `[metadata, null]`, avec `total=0` : **pas de couverture séparée dans les endpoints testés**, pas une valeur zéro.

La réponse FR auditée indique `sourceid=2` (World Development Indicators), `lastupdated=2026-07-13`. Une requête groupée pays/indicateurs a échoué lors de la lecture réseau : privilégier les requêtes unitaires réellement validées, avec pagination et reprise, plutôt que dépendre du batch non validé.

| Pays | b 2024 | d 2024 | n dérivé 2024 |
| --- | ---: | ---: | ---: |
| FR | 9,7 | 9,4 | 0,3 |
| DE | 8,1 | 12,1 | −4,0 |
| NL | 9,2 | 9,6 | −0,4 |
| SE | 9,3 | 8,6 | 0,7 |
| DK | 9,5 | 9,5 | 0,0 |
| GB | 9,892 | 9,701 | 0,191 |
| JP | 5,7 | 13,3 | −7,6 |
| KR | 4,7 | 7,0 | −2,3 |

### Sémantique et statut

Les métadonnées définissent les taux par rapport à la **population estimée au milieu de l’année**. `SP.POP.TOTL` vise une population de facto, tous résidents sans restriction de statut juridique/nationalité, avec estimations de milieu d’année. Ce dénominateur n’est pas automatiquement identique à `AVG` Eurostat ni au registre TW.

Les organismes sources listés pour les taux sont : UN Population Division / World Population Prospects, instituts nationaux, Eurostat et UN Statistics Division / Population and Vital Statistics Report. WDI est donc un **agrégateur officiel**, pas une garantie de même producteur, méthode et statut pour chaque pays-année. Les endpoints interrogés ne permettent pas d’attribuer sûrement une source primaire ou un statut observation/estimation à chaque point. Ne pas appliquer `_status_for_year` de WEO ; utiliser un statut explicite du type « publié WDI ; origine observation/estimation non distinguée dans cette réponse ».

Calcul acceptable : `n = SP.DYN.CBRT.IN − SP.DYN.CDRT.IN` pour le même pays, la même année et le même millésime WDI ; indiquer « dérivé des taux publiés » et leur précision. Ce n’est pas un taux directement téléchargé. Calcul non retenu : `B = b × SP.POP.TOTL / 1000`, `D = d × SP.POP.TOTL / 1000` puis arrondi : cela inventerait des volumes approximatifs à partir de taux arrondis et de champs potentiellement différents.

### Parsing

Réponse JSON : `[pagination_metadata, observations_or_null]`. Tester les réponses d’erreur contenant `message`, la présence et le type du second élément, puis suivre `pages`/`page` ; `per_page=100` suffit pour cette fenêtre unitaire mais ne dispense pas d’un contrôle. Les observations sont généralement en ordre chronologique inverse : trier `int(date)`. Utiliser `countryiso3code`, `indicator.id`, `date`, `value`, et conserver `obs_status`/`decimal` lorsqu’ils existent. Filtrer uniquement `value is None`, pas la fausseté de `value`.

Normalisation : FRA→FR, DEU→DE, NLD→NL, SWE→SE, DNK→DK, GBR→GB, JPN→JP, KOR→KR. TWN reste un identifiant technique de test ; aucune donnée WDI TW n’est à synthétiser.

## 5. Taiwan (ROC) : téléchargement national vérifié

Producteur : **Ministry of the Interior (MOI), Department of Household Registration Affairs**. Le classeur identifie ce département comme source. La table est intitulée `1.2-現住人口出生、死亡、結婚、離婚登記`, « Number and Rates of Birth, Death, Marriage and Divorce » ; elle comporte aussi le solde naturel et son taux.

### Pages et fichiers officiels

- Page statistique MOI : <https://www.moi.gov.tw/cp.aspx?n=5590>
- Index mensuel : <https://www.moi.gov.tw/cl.aspx?n=4412>
- Index actuel : <https://statis.moi.gov.tw/micst/webMain.aspx?k=menum>
- **Rapport actuel XLSX, téléchargé et signature ZIP vérifiée** : <https://statis.moi.gov.tw/micst/report/321020.xlsx>
- **Rapport actuel ODS, téléchargé et contenu XML parsé** : <https://statis.moi.gov.tw/micst/report/321020.ods>
- Index historique, téléchargé : <https://ws.moi.gov.tw/001/Upload/400/relfile/0/4413/65a0a7cc-cb81-4555-99fb-8f6c876dd0d3/month.html>
- **Archive ODS, téléchargée et parsée** : <https://ws.moi.gov.tw/001/Upload/400/relfile/0/4413/65a0a7cc-cb81-4555-99fb-8f6c876dd0d3/m1-02.ods>
- Archive XLS, lien présent dans l’index mais binaire non testé : <https://ws.moi.gov.tw/001/Upload/400/relfile/0/4413/65a0a7cc-cb81-4555-99fb-8f6c876dd0d3/m1-02.xls>
- Portail RIS accessible : <https://www.ris.gov.tw/app/portal/346>, contenant l’iframe <https://www.ris.gov.tw/info-popudata/app/awFastDownload/toMain_panel>. Ce n’est pas en soi une API de données annuelles.

Le code du portail actuel contient `[0,1,32,1020,1,...]` pour la table et construit `report/` + `32` + `1020` + extension. Le paramètre temporel `?r=...` sert au cache ; les fichiers ont été récupérés sans ce paramètre.

**Couverture effectivement parsée :** onglet `年月monthly` de l’archive : années annuelles 2000–2016 ; onglet de même nom dans le rapport actuel : 2017–2025, plus une ligne 2026 partielle. Union : **2000–2025** sans lacune. Le rapport actuel ne contient pas à lui seul tout l’historique demandé.

| Année / fichier | B | D | N | b | d | n |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2000 / archive | 305 312 | 125 958 | 179 354 | 13,76 | 5,68 | 8,08 |
| 2016 / archive | 208 440 | 172 405 | 36 035 | 8,86 | 7,33 | 1,53 |
| 2017 / actuel | 193 844 | 171 242 | 22 602 | 8,23 | 7,27 | 0,96 |
| 2024 / actuel | 134 856 | 202 107 | −67 251 | 5,76 | 8,63 | −2,87 |
| 2025 / actuel | 107 812 | 200 268 | −92 456 | 4,62 | 8,58 | −3,96 |

### Parsing et pièges constatés

- Choisir l’onglet **`年月monthly`**, et seulement les lignes annuelles nationales ; les autres onglets sont des tableaux territoriaux. Ne pas sommer le total national et les sous-territoires.
- Colonne A : libellé bilingue contenant l’année grégorienne, par exemple `八十九年 2000`, `一一四年 2025`. Extraire l’année en fin de libellé, vérifier le type annuel ; ne pas lire simplement tous les nombres à quatre chiffres du classeur. Si un autre téléchargement utilise le calendrier ROC numérique, année grégorienne = année ROC + 1911 ; contrôler ce calendrier avant conversion.
- Colonnes **0-based vérifiées** : 1 B, 2 b, 5 D, 6 d, 9 N, 10 n ; équivalents Excel B, C, F, G, J, K. Valider également les en-têtes bilingues avant de s’appuyer sur ces positions.
- Les comptes s’affichent avec séparateurs de milliers ; lire les cellules numériques natives. En ODS, utiliser l’attribut **`office:value`**, pas le texte de présentation : archive 2000, natalité affichée `14` mais valeur stockée `13.76` ; mortalité affichée `6` mais stockée `5.68`.
- Un parseur XML ODS doit gérer les répétitions `table:number-columns-repeated`, les cellules couvertes et les répétitions de lignes avant l’indexation ; sinon le décalage des colonnes peut rester invisible. Les valeurs stockées comportent parfois des artefacts binaires (`8.9600000000000009`) : formater seulement à l’affichage, sans modifier les volumes entiers.
- **2026 est janvier–août**, confirmé par l’onglet `115年 1 - 8月` et la ligne du cumul national. La ligne contient B=61 742, D=132 098, N=−70 356 : ne jamais l’étiqueter année complète, ni comparer ses taux cumulatifs à des taux annuels. Exclure cette ligne de la sortie annuelle tant que le rapport ne confirme pas douze mois complets.
- Préférer les taux et solde publiés ; vérifier `N == B − D`. Les taux arrondis peuvent différer d’un centième : 2021, 6,55 − 7,83 = −1,28 contre −1,27 publié.

### Champ et réserves

Ce sont des **statistiques d’enregistrement de population/événements** (`登記`), et non une preuve de couverture de facto de tous résidents étrangers ou d’allocation exclusive à l’année de survenue. Conserver ce champ distinct de WDI/Eurostat et signaler les délais d’enregistrement possibles. Les tableaux territoriaux de l’archive contiennent notamment Kinmen et Lienchiang ; garder le total national publié, pas seulement un sous-total territorial.

Les fichiers consultés fournissent les taux bruts mais ne permettent pas de certifier ici la formule détaillée du dénominateur et le traitement de tous les statuts de résidence. **Population moyenne et concordance exacte résidence/nationalité : restent à confirmer dans une note méthodologique nationale.** Ne pas recalculer ces taux avec une population WDI ou un stock de décembre ; pour le MVP, conserver les taux publiés avec cette limite explicite.

### Accès réseau et fausses pistes rejetées

- `https://www.ris.gov.tw/app/en/3910` a renvoyé une page de blocage Incapsula, pas un fichier démographique.
- Tests exploratoires `https://www.ris.gov.tw/rs-opendata/api/v1/datastore/ODRP003/114`, `/089`, `/11412`, `/11312` : HTTP 200 mais `responseCode=OD-0102-S`, `responseMessage=查無資料` (aucune donnée). `/ODRP003` sans période : HTTP 400. **Ces routes ne sont pas des endpoints annuels validés et ne doivent pas être enregistrées comme source du MVP.**
- Python 3.13 a refusé les certificats de `ws.moi.gov.tw` et `statis.moi.gov.tw` avec `Missing Subject Key Identifier`. Pour l’audit, désactiver uniquement `ssl.VERIFY_X509_STRICT` dans un contexte TLS par défaut a permis les téléchargements, tout en conservant validation de chaîne et nom d’hôte. Ne pas utiliser `verify=False`. Tester d’abord le comportement de `requests` dans l’environnement du projet ; documenter toute adaptation locale et ne pas abaisser globalement la vérification TLS.

## 6. Japon et Corée du Sud : état de vérification nationale

- **Japon** : les URLs candidates `https://www.mhlw.go.jp/english/database/db-hw/vs01.html`, `https://www.mhlw.go.jp/english/database/db-hw/vs02.html` et le répertoire `https://www.mhlw.go.jp/english/database/db-hw/` ont répondu HTTP 404. Ce sont des résultats d’échec, non des liens à intégrer. Aucun tableau national, code de série ou historique de comptes n’a été validé. Une future vérification MHLW/e-Stat devra distinguer événements concernant les ressortissants et tous résidents, événements survenus et enregistrés, provisoire et définitif, et dénominateur de taux. Les taux WDI JPN sont, eux, contrôlés sur 2000–2024.
- **Corée du Sud** : <https://kosis.kr/eng/> a répondu HTTP 200 et fournit un portail officiel. Aucun identifiant de tableau KOSIS, export, couverture nationale de volumes ni accès API authentifié n’a été vérifié : ne pas inventer `tblId`, `orgId` ou une clé API. Les taux WDI KOR sont contrôlés sur 2000–2024. Un futur téléchargement devra vérifier le total national, l’année civile, la base résidence/nationalité et le statut final/provisoire.

Ces limites empêchent de promettre une comparaison complète en volume des neuf pays. Elles ne justifient ni leur retrait silencieux ni une substitution par les taux de fécondité.

## 7. Intégration recommandée dans le projet (sans modification effectuée)

### Registre et bronze

`src/france_dashboard/sources.py` distingue `EUROSTAT_SERIES` et `INTERNATIONAL_DOWNLOADS`. `fetch.py` archive les versions et écrit manifest/provenance/empreinte ; réutiliser ce mécanisme.

- TW : deux entrées proposées, `taiwan_moi_vital_archive` (ODS historique) et `taiwan_moi_vital_current` (XLSX actuel). XLSX utilise le lecteur Excel déjà employé par le projet ; l’ODS historique peut être lu par XML/ZIP de la bibliothèque standard, sans dépendance supplémentaire. Choisir un fallback réellement archivé lors de l’implémentation, pas un fichier présumé présent. `release` doit distinguer téléchargement courant, couverture et statut : ne pas appeler le cumul 2026 « observations annuelles 2026 ».
- WDI : une entrée par pays et taux, URL JSON unitaire validée ; archiver les métadonnées d’indicateur également. Contrôler le contenu applicatif : HTTP 200 et JSON non vide ne suffisent pas (`[metadata,null]`, message d’erreur). Conserver `lastupdated`, `sourceid`, URL finale, date de collecte et SHA-256 ; les versions vivantes doivent être figées pour un calcul dérivé reproductible.
- Eurostat : `freq=A`, `geo` et `indic_de` scalaires, aucune `unit`. Le fetch existant accepte ces filtres et rejette les réponses vides. En revanche, **ne pas ajouter directement ces entrées au registre existant sans adapter le chargement**, qui les interprète comme des indicateurs domestiques.

### Silver / gold et points d’attention du code inspecté

`international_pipeline.load_international_series` est aujourd’hui **uniquement WEO**. Il retourne immédiatement `[]` si la source `imf_weo` manque : ajouter les chargeurs démographiques après ce retour les rendrait dépendants à tort de WEO. Recommander des chargeurs indépendants réunis par l’orchestrateur, ou une refactorisation conservant WEO mais supprimant cette dépendance accidentelle pour les autres sources.

`pipeline.load_eurostat_series` consulte le catalogue domestique `INDICATORS` et produit actuellement une géographie FR ; un nouveau jeu international doit consulter `INTERNATIONAL_INDICATORS` et utiliser la correspondance pays explicite. Réutiliser le parseur JSON-stat, pas les hypothèses domestiques du chargeur.

Contrat international observé dans `international_pipeline.py` : `indicator_id`, `period`, `geography_id`, `geography_name`, `value`, `unit`, `denominator`, `denominator_year`, `population_group`, `source_id`, `source_release`, `retrieved_at`, `status`, `break_id`, `notes`, `comparison_group`, `source_entity`, `comparability`, `reference_type`. Pour la démographie :

- Définir six indicateurs internationaux dédiés, avec unités personnes / pour 1 000 habitants, définitions et avertissements sur âge, migration et fécondité.
- `period=str(year)`, `reference_type=annual`, `comparison_group=international` ; codes internes FR/DE/NL/SE/DK/GB/JP/KR/TW. Eurostat UK→GB explicite ; WDI ISO3→ISO2 via le registre pays.
- `countries.py` fournit déjà `display_country_name('TW') == 'Taiwan (ROC)'`. **DK manque dans `COUNTRIES`** et doit être ajouté lors de l’implémentation, avec aliases DK/DNK/Denmark. Ne pas omettre le Danemark parce que la normalisation retourne `None`.
- `display_source_entity('TW')` renvoie actuellement une autre formulation que le nom exact demandé. Lors de l’implémentation, vérifier aussi cette surface et tout export/infobulle : tous les noms de pays visibles doivent être exactement `Taiwan (ROC)`. Conserver le libellé d’origine uniquement dans la provenance brute, sans le reprendre comme nom affiché.
- Taux publiés : dénominateur descriptif selon source ; ne pas remplir arbitrairement une valeur numérique de population. Volumes : dénominateur non applicable. Documenter la méthode/dénominateur dans le catalogue et `notes` plutôt que falsifier une précision manquante.
- Propager flags et réserves de champ ; un `b` doit générer un `break_id` réel. Ne pas réutiliser le statut WEO fondé sur `LATEST_ACTUAL_ANNUAL_DATA` pour WDI/TW.
- `n` WDI : provenance des deux composantes et statut dérivé ; Eurostat/TW : privilégier le taux publié. Soldes en volume calculés seulement si B/D même source, champ, année et millésime ; vérifier le solde publié lorsque disponible.
- Si deux sources fournissent le même pays/indicateur/année, choisir un profil explicite ou séparer les séries : ne pas créer de doublons ni de priorité implicite. Pas de fusion WDI/Eurostat par « valeur la plus récente ».

### Vérification exécutable minimale avant livraison

1. Télécharger et archiver les 16 séries unitaires WDI, les deux fichiers TW et les séries Eurostat sélectionnées ; timeout, reprises bornées, contrôle HTTP **et** schéma/contenu. Pas de clé nécessaire pour ces endpoints vérifiés.
2. Normaliser les pays, valider les en-têtes TW, extraire les cellules natives, exclure mois/cumuls partiels et années avant 2000. Vérifier les 26 années TW, les 25 années WDI et les 26 années européennes observées ; refaire ces mesures à chaque actualisation au lieu de figer la couverture.
3. Vérifier les valeurs témoins ci-dessus et `B − D == N` ; tolérer l’arrondi des taux sans corriger silencieusement les taux publiés. Ne pas considérer un taux nul comme une lacune.
4. Calculer l’intersection des années disponibles pour l’indicateur et les pays sélectionnés. Mode taux recommandé : 2024 au snapshot audité ; mode Eurostat/TW : 2025 pour les pays effectivement couverts ; aucun volume JP/KR tant que non sourcé.
5. Tests locaux sur fixtures : JSON-stat clairsemé/listes/dictionnaires, flags combinés, WDI `null`/pagination/erreur applicative, ODS répétitions et valeur native différente du texte, année ROC, cumul 2026, noms TW exacts, DK présent, absence WEO indépendante, doublons multisources et propagation de provenance.

### Exemples de parsing à transposer

WDI, sur un téléchargement JSON déjà archivé :

```python
metadata, observations = document
if observations is None:
    observations = []  # indisponibilité explicite, jamais observation zéro
records = sorted(
    (int(row['date']), row['value'])
    for row in observations
    if row['value'] is not None and int(row['date']) >= 2000
)
# Vérifier metadata['pages'] et charger toutes les pages avant normalisation.
```

TW XLSX actuel, avec pandas déjà utilisé par le projet :

```python
sheet = pd.read_excel(path, sheet_name='年月monthly', header=None)
labels = sheet.iloc[:, 0].astype(str)
years = labels.str.extract(r'年\s+(20\d{2})\s*$', expand=False)
annual = sheet.loc[years.notna()].copy()
annual['year'] = years.loc[years.notna()].astype(int)
# Snapshot audité : 2026 est un cumul janvier–août, explicitement exclu.
annual = annual.loc[annual['year'].between(2000, 2025)]
columns = {'births': 1, 'birth_rate': 2, 'deaths': 5,
           'death_rate': 6, 'natural_change': 9, 'natural_change_rate': 10}
# Valider en-têtes et cellules numériques ; cette borne 2025 doit évoluer
# uniquement après contrôle de la période complète dans le rapport actualisé.
```

Le parser historique ODS doit lire les attributs `office:value` après expansion des cellules répétées, puis appliquer le même mapping. Les exemples n’effectuent pas les validations de production à eux seuls.

## 8. Traçabilité de l’audit et validation

Les réponses API et les classeurs ont été lus **en mémoire**, sans écriture en bronze et sans modification de code. Les succès réseau et valeurs ci-dessus proviennent des sorties réelles des requêtes ; les routes non valides et points non confirmés sont signalés comme tels. Le shell de cet environnement a parfois retourné un code global 2 avec `Cannot set tty process group` après exécution complète du script Python : les téléchargements annoncés ici ont néanmoins produit leurs signatures, dimensions et valeurs parsées ; les vraies erreurs HTTP/TLS/lecture ont été traitées séparément et ne sont pas présentées comme des succès.

Aucun test applicatif ni build n’a été exécuté pour cette modification documentaire. L’audit ne certifie pas les licences détaillées des fichiers nationaux ni les champs nationaux JP/KR : enregistrer les conditions de réutilisation et compléter ces vérifications avant une ingestion de production. Les domaines vérifiés sont des sources publiques officielles ; aucun secret, compte payant ou transfert de données privées du projet n’a été nécessaire.
