# Audit de disponibilité — Taiwan (ROC), Japon, Corée du Sud et Chine (RPC)

**Date de revue : 11 octobre 2026.** Cet audit documentaire compare des publications officielles aux [18 dimensions du catalogue](../src/france_dashboard/availability.py), sans ingérer de séries ; le quotient chinois présenté ci-dessous est une estimation documentaire non publiée comme indicateur officiel. Les quatre territoires sont traités séparément : les statistiques de Chine continentale ne sont pas des statistiques de Taiwan. Les millésimes ci-dessous sont ceux des publications ou des données, non la date de revue.

## Lecture de la matrice

- **D** : numérateur et dénominateur de la dimension vérifiés dans une source officielle, même si le ratio reste à calculer ; la période et l’unité sont précisées ci-dessous.
- **L** : publication officielle repérée pour une **partie** de la dimension ; champ, définition, période ou calcul à confirmer avant toute comparaison de valeurs. Ce code de recherche ne se confond pas automatiquement avec le statut `public_limited` de l’application.
- **P** : **proxy documenté** (autre population ou variable), qui ne mesure pas directement la dimension ; `proxy_only` dans l’application uniquement quand le proxy et ses limites sont identifiés.
- **?** : **non vérifié dans les sources examinées**, et non « inexistant », « inaccessible » ou `not_identified`. Un examen ciblé reste nécessaire.

Les liens de la matrice mènent aux sources et aux réserves détaillées par pays. Une case **L** ne garantit ni un indicateur directement téléchargeable ni une comparaison internationale valide. Dans le tableau de bord, **28 cases** issues de cet audit sont renseignées (`public`, `public_limited` ou `proxy_only`) avec leurs réserves, dont **9 sur 18 pour Taiwan** et **12 sur 18 pour le Japon** ; **44** restent `not_reviewed`. La matrice conserve son rôle de trace de recherche : la catégorie coréenne « second generation » figure en **L** ici, mais seulement en `proxy_only` dans l’application car le critère de naissance des parents n’est pas validé. Le ratio japonais rémunération/dépenses est maintenant `public_limited` : les lignes et leur période ont été vérifiées dans les classeurs GFS, mais le ratio n’est pas fourni directement.

| Dimension du catalogue | Taiwan (ROC) | Japon | Corée du Sud | Chine (RPC) |
| --- | --- | --- | --- | --- |
| 1re génération / né à l’étranger | [P](#tw-2) | [P](#jp-1) | [P](#kr-2) | [P](#cn-2) |
| 2e génération / parents nés à l’étranger | [P](#tw-3) | ? | [L](#kr-1) | ? |
| Taux de chômage — né à l’étranger | [P](#tw-3) | ? | [P](#kr-2) | ? |
| Taux de chômage — 2e génération | ? | ? | ? | ? |
| Emploi public — 2e génération | ? | ? | ? | ? |
| Délinquance par nationalité | [L](#tw-4) | [L](#jp-2) | [L](#kr-4) | ? |
| Délinquance par origine / génération | [P](#tw-4) | [P](#jp-2) | ? | ? |
| Accès aux données individuelles appariées (accès sécurisé) | ? | ? | ? | ? |
| Emploi des administrations publiques / emploi total | ? | [D](#jp-5) | ? | ? |
| Emploi public / privé | [L](#tw-5) | [P](#jp-5) | ? | ? |
| Part des fonctionnaires statutaires | ? | [P](#jp-6) | ? | ? |
| Rémunération des agents publics | ? | [L](#jp-3) | ? | ? |
| Écart salarial public / privé ajusté | ? | [P](#jp-7) | ? | ? |
| Dépenses publiques / PIB | [P](#tw-6) | [L](#jp-4) | ? | [L](#cn-1) |
| Rémunération des agents publics / dépenses | ? | [L](#jp-4) | ? | ? |
| Achats publics / dépenses (consommation intermédiaire) | ? | [P](#jp-4) | ? | ? |
| Empreinte des entreprises contrôlées par l’État | [L](#tw-1) | [L](#jp-4) | [L](#kr-3) | ? |
| Part des entreprises publiques / privées | [L](#tw-5) | ? | ? | ? |

## Sources examinées et limites

### Taiwan (ROC)

#### TW-1

**Entreprises publiques : budget et recensement.**
La [DGBAS — budget des entreprises publiques](https://www.dgbas.gov.tw/News_Content.aspx?n=3626&s=103839) présente recettes, dépenses, résultats et investissement **budgétés** pour l’exercice 110 (2021) du gouvernement central. La [définition DGBAS d’une entreprise publique](https://www.dgbas.gov.tw/News_Content.aspx?n=3595&s=102935) englobe entreprises centrales propres et entreprises mixtes ; le seuil de **plus de 50 % du capital central** concerne les sociétés mixtes de droit commun. Le [recensement DGBAS de l’industrie et des services, tableau 3](https://www.stat.gov.tw/News_Content.aspx?Create=1&n=2740&state=1327FD6AD8DCDA52&s=233298&ccms_cs=1&sms=11059) relève séparément **68 sociétés classées publiques et 114 261 personnes occupées fin 2021** dans son champ. Les critères du recensement et du budget central ne sont pas interchangeables : ne pas additionner ni rapprocher directement ces effectifs de recettes **budgétées**, ni les appeler un inventaire national exhaustif des entreprises contrôlées.

#### TW-2

**Nationalité, pas naissance.**
La [DGBAS — recensement de la population 2020, tableau 58](https://www.stat.gov.tw/News_Content.aspx?Create=1&n=2755&state=1327FD6AD8DCDA52&s=230300&ccms_cs=1&sms=11065) recense **919 419 résidents habituels non ressortissants ROC** parmi **23 829 897 résidents habituels** en novembre 2020, y compris des travailleurs migrants autorisés, sur le périmètre Taïwan–Kinmen–Matsu. Nationalité ≠ lieu de naissance : naturalisés nés ailleurs et ressortissants étrangers nés sur place ne sont pas isolés. Le tableau 60 (« avec/sans travail ») ne suffit pas non plus à calculer le **chômage**, car « sans travail » inclut potentiellement des inactifs.

#### TW-3

**Enquête auprès des nouveaux résidents et de leurs enfants.**
La [National Immigration Agency — enquête 2023 sur les besoins des nouveaux résidents (PDF)](https://www.immigration.gov.tw/media/107730/112%E5%B9%B4%E6%96%B0%E4%BD%8F%E6%B0%91%E7%94%9F%E6%B4%BB%E9%9C%80%E6%B1%82%E8%AA%BF%E6%9F%A5%E5%A0%B1%E5%91%8A.pdf) interroge **10 430 conjoints « nouveaux résidents »** (étrangers, apatrides ou originaires de Chine continentale, Hong Kong ou Macao, naturalisés compris) et renseigne **17 222 enfants** de répondants (tableaux 7-13 à 7-16). Elle publie un **taux de chômage de 1,4 % parmi les répondants actifs** en juin 2023 (tableau 6-2), distinct de la part de 1,0 % de répondants classés chômeurs sur **tous** les répondants. Ni les conjoints de l’enquête ni leurs enfants ne constituent l’ensemble des personnes nées à l’étranger ou de la deuxième génération née à Taiwan. Le tableau 7-17 classe les enfants de 15 ans et plus « avec/sans travail », sans distinguer recherche d’emploi et inactivité : **58,5 % « sans travail » n’est pas un taux de chômage de deuxième génération**, et le tableau ne fournit pas l’emploi public des 15–34 ans.

#### TW-4

**Suspects étrangers par nationalité.**
La [National Police Agency — tableaux statistiques, table 10](https://www.npa.gov.tw/ch/app/data/view?module=wg056&id=2217&serno=fbf5a752-9c50-4eb1-a3ac-8d4f7112c70a) publie **11 186 personnes étrangères suspectées en 2025**, ventilées par nationalité. Ce sont des **suspects**, non des condamnés ni des infractions ; la table ne fournit pas de population exposée compatible pour calculer un taux par nationalité. Pour la dimension « origine / génération », la nationalité est un simple proxy : ni lieu de naissance ni origine parentale des suspects (ROC inclus) ne sont ventilés dans cette publication. Elle ne démontre pas non plus la possibilité d’un appariement individuel immigration × justice.

#### TW-5

**Public/privé dans le champ de l’industrie et des services.**
La [DGBAS — recensement 2021, tableau 3](https://www.stat.gov.tw/News_Content.aspx?Create=1&n=2740&state=1327FD6AD8DCDA52&s=233298&ccms_cs=1&sms=11059) classe les unités d’entreprise selon le **type d’organisation** (sociétés publiques/privées, autres organisations publiques/privées) et publie leurs effectifs, recettes, dépenses et rémunérations. Il recense **68 sociétés classées publiques et 596 613 privées**, avec respectivement **114 261 et 6 985 746 personnes occupées fin 2021** ; une part peut être calculée **entre les seules sociétés de ce recensement**, pas pour toute l’économie. La [DGBAS — champ du recensement](https://www.stat.gov.tw/News.aspx?n=2738&sms=11057) limite les activités et certains secteurs (notamment des établissements scolaires) ; cette ventilation des entreprises ne donne pas l’emploi de **toutes les administrations**. Le classement public/privé par forme d’organisation n’a pas été vérifié comme strictement équivalent au critère de contrôle majoritaire du capital de toutes les sociétés.

#### TW-6

**Dépenses nettes des gouvernements, hors fonds sociaux.**
Le [ministère des Finances — *Yearbook of Public Finance Statistics, 2025*, tableau 1-6](https://www.mof.gov.tw/Eng/singlehtml/260?cntId=ccc118dfc0c14b93ab479c94471c1dfb) publie pour **2025** le ratio **14,5 % du PIB** (4 149 553 millions NT$ de dépenses nettes ; PIB de 28 715 120 millions NT$) des gouvernements central et locaux, comptes définitifs. Le [glossaire de l’annuaire (PDF)](https://service.mof.gov.tw/public/Data/statistic/Year_Fin_e/114電子書/enhtm/名詞解釋.pdf) précise que les extraits incluent les gouvernements central et locaux, **pas les fonds de sécurité sociale** pourtant inclus dans le concept d’administrations publiques. C’est donc un **proxy du ratio demandé**, pas des dépenses de toutes les administrations. Les totaux par fonction du tableau 1-3 et les dépenses courantes ne fournissent ni rémunération des agents (salaires et cotisations employeur) ni consommation intermédiaire isolées pour les deux autres ratios de finances publiques.

Les effectifs de fonctionnaires publiés par le [Ministry of Civil Service (PDF)](https://eng.mocs.gov.tw/FileUpload/822-4299/Documents//1-1.pdf) ne donnent pas, à eux seuls, la **part statutaire parmi tous les agents publics**, ni l’emploi de l’ensemble des administrations rapporté à l’emploi total. Aucun écart salarial public/privé ajusté n’est établi ici. Les neuf dimensions taiwanaises restant `not_reviewed` nécessitent une vérification ciblée ; ce statut **ne signifie pas** qu’aucune sortie n’existe.

### Japon

#### JP-1

**Résidents étrangers (proxy de naissance).**
L’[Agence des services d’immigration — résidents étrangers fin 2024](https://www.moj.go.jp/isa/publications/press/13_00052.html) compte **3 768 977 résidents de nationalité étrangère** (dont 3 494 954 résidents de moyen/long séjour et 274 023 résidents permanents spéciaux), ventilés par nationalité/région et statut de résidence. Ce stock administratif n’est pas la population **née à l’étranger** : il omet notamment les personnes naturalisées et peut comprendre des personnes nées au Japon. Le [questionnaire du recensement 2020](https://www.stat.go.jp/english/data/kokusei/2020/pdf/outline.pdf) renseigne la nationalité et la résidence cinq ans auparavant, mais pas la naissance des personnes ou de leurs parents. Aucun chômage par lieu de naissance n’est établi par ces publications.

#### JP-2

**Arrestations de ressortissants étrangers, champ restreint.**
Le [rapport 2025 de la National Police Agency sur la criminalité organisée (PDF), figure 3-4, p. 50](https://www.npa.go.jp/publications/statistics/kikakubunseki/r7jyousei_shuusei.pdf) ventile par nationalité les affaires élucidées et les personnes interpellées parmi les **« visiting foreigners »** (`来日外国人`) ; le champ exclut notamment les résidents permanents, les résidents permanents spéciaux et certaines autres catégories, **sans se limiter aux touristes**. Il ne représente ni tous les étrangers ni toutes les infractions commises au Japon. Les comptes policiers ne sont **pas** des condamnations, ni un taux de criminalité par nationalité pour l’ensemble des résidents. Les comptes par type d’infraction ne doivent pas être additionnés comme autant d’individus distincts. Le même tableau constitue uniquement un **proxy par nationalité** de la dimension « origine / génération » : aucune naissance des parents n’y figure. Ne pas apparier mécaniquement ses événements annuels au stock des résidents étrangers de fin 2024.

#### JP-3

**Rémunérations centrales.**
La [National Personnel Authority — publication sur les rémunérations (PDF)](https://www.jinji.go.jp/content/000004774.pdf) donne des **exemples de rémunération en JPY pour des profils d’agents nationaux**, et non la rémunération moyenne de tous les agents des administrations (notamment locales) ; certaines indemnités s’y ajoutent. Cette publication ne démontre pas à elle seule un écart salarial public/privé ajusté selon tous les critères du catalogue.

#### JP-4

**Comptes nationaux 2024 : finances et sociétés publiques.**
Le [Cabinet Office, *National Accounts for 2024*](https://www.esri.cao.go.jp/en/sna/data/kakuhou/files/2024/2024annual_report_e.html) publie des classeurs séparés. Dans le [tableau GFS 6-2 (XLSX)](https://www.esri.cao.go.jp/en/sna/data/kakuhou/files/2024/tables/2024s6_2_en.xlsx), feuille `Current & Capital`, **année fiscale 2024**, montants en **milliards de JPY**, les administrations générales ont **241 468,5** de charges (`Expense`, ligne 86), **3 175,1** d’acquisitions nettes d’actifs non financiers (ligne 147) et **30 877,8** de rémunération des salariés (ligne 87). Le [PIB nominal fiscal 2024 (XLSX)](https://www.esri.cao.go.jp/en/sna/data/kakuhou/files/2024/tables/2024ffm1n_en.xlsx), feuille `Amount`, est de **642 414,7** milliards de JPY. En retenant charges **plus** acquisitions nettes, on pourrait calculer **244 643,6 / 642 414,7 ≈ 38,08 %** pour les dépenses/PIB et **30 877,8 / 244 643,6 ≈ 12,62 %** pour la rémunération/dépenses. Ce sont des **calculs possibles**, pas des ratios déjà publiés ; avec `Expense` seul au dénominateur, les parts seraient différentes. Ne pas mêler PIB **civil** et dépenses **fiscales**, ni additionner les sous-secteurs sans tenir compte de la consolidation. Les sous-lignes salaires/cotisations ne sont pas renseignées dans la ventilation contrôlée.

La même table GFS présente **25 140** milliards de JPY de `Use of goods and services` (ligne 94). Cette mesure exclut notamment les **FISIM** ; son identité exacte avec la **consommation intermédiaire SNA** du catalogue n’est pas démontrée. La consommation de capital fixe (ligne 95) n’est pas un substitut. Les [tableaux 20–21 des sociétés publiques et privées](https://www.esri.cao.go.jp/en/sna/data/kakuhou/files/2024/2024annual_report_e.html) décrivent leur activité/leurs comptes, mais pas un dénombrement vérifié des entreprises contrôlées ni une part de l’emploi marchand par contrôle public/privé.

#### JP-5

**Emploi des administrations ≠ emploi privé.**
Le [Cabinet Office — tableau 3 des comptes nationaux 2024 (XLSX)](https://www.esri.cao.go.jp/en/sna/data/kakuhou/files/2024/tables/2024s3_en.xlsx), feuille `C.Y(1)Employed`, publie en **dizaines de milliers de personnes** l’emploi des **administrations générales : 423** (4,23 millions) et l’emploi **total : 6 928,4** (69,284 millions), tous deux en **année civile 2024**. Leur rapport est **≈ 6,11 %** : c’est l’emploi par **secteur institutionnel**, pas les **206,8** de la branche d’activité « Public administration ». Le tableau distingue aussi les **producteurs marchands : 6 268,6** et les organismes sans but lucratif au service des ménages : **236,7** ; les producteurs marchands **incluent les sociétés publiques**. Ce découpage est donc un proxy, **pas** un décompte de l’emploi privé face au public.

#### JP-6

**Agents nationaux par catégorie, pas part de tous les fonctionnaires statutaires.**
La [National Personnel Authority — effectifs et catégories (PDF)](https://www.jinji.go.jp/content/000004768.pdf) distingue, dans son graphique FY2026, environ **295 000 « Regular Service » parmi 593 000 agents nationaux**. `Regular Service` et `Special Service` ne sont pas une ventilation vérifiée fonctionnaires titulaires/contractuels parmi **tous** les agents publics, notamment locaux ; la part nationale indiquée n’est donc qu’un proxy de la dimension du catalogue.

#### JP-7

**Comparaison salariale partielle.**
La [National Personnel Authority — recommandation salariale 2024 (PDF)](https://www.jinji.go.jp/content/000006281.pdf) publie un écart mensuel public/privé de **11 183 JPY (2,76 %)** dans son propre champ de comparaison. Ce n’est pas une estimation nationale dont les contrôles simultanés de l’**âge, du diplôme, du métier, du temps de travail et du lieu** aient été vérifiés ; ne pas interpréter ces **2,76 %** comme l’écart salarial **ajusté** demandé.

Les [questionnaires de l’enquête emploi](https://www.stat.go.jp/english/data/roudou/outline.html) et du recensement de la population ne démontrent pas une variable de naissance personnelle ou parentale croisée avec le chômage ou l’emploi public des 15–34 ans. La possibilité d’un appariement individuel immigration × crime et une part des **entreprises** publiques/privées selon leur contrôle n’ont pas été établies. Ces six dimensions restent `not_reviewed` sans conclure à l’absence des données.

### Corée du Sud

#### KR-1

**Population issue de l’immigration.**
Le [Ministry of Data and Statistics — *Population with a Migration Background in 2024*](https://mods.go.kr/board.es?mid=a20101000000&bid=11739&act=view&list_no=443044) (publié le 8 décembre 2025, [PDF joint](https://mods.go.kr/boardDownload.es?bid=11739&list_no=443044&seq=1), rubrique « Size of the population with a migration background ») dénombre **2,715 millions** de personnes issues de l’immigration au **1er novembre 2024** (5,2 % de la population totale) ; la catégorie nationale **« second generation »** représente **14,0 % de ce groupe**, et non de la population totale. Le PDF de quatre pages ne définit ni le lieu de naissance des parents ni celui des enfants pour cette catégorie : **proxy seulement** dans l’application, sans assimiler automatiquement « second generation » aux personnes nées dans le pays avec parent(s) né(s) à l’étranger. Cela ne prouve ni le chômage ni l’accès à l’emploi public de la deuxième génération.

#### KR-2

**Situation professionnelle des immigrés (proxy).**
Le [Ministry of Data and Statistics — *2025 Survey on Immigrants’ Living Conditions and Labour Force*](https://mods.go.kr/board.es?mid=a20105030000&bid=11733&act=view&list_no=443413) ([PDF joint](https://mods.go.kr/boardDownload.es?bid=11733&list_no=443413&seq=2)) publie des taux de chômage de **6,4 % pour les résidents étrangers** et **4,7 % pour les personnes récemment naturalisées**. Nationalité et naturalisation récente ne définissent pas le groupe né à l’étranger ; le champ de l’enquête ne correspond pas à la population totale née hors du pays. Ces résultats décrivent un proxy de population migrante et de chômage, **pas** le taux de chômage de la première génération défini dans le catalogue.

#### KR-3

**Effectifs des organismes publics.**
Le portail officiel [ALIO — statistiques des effectifs](https://alio.go.kr/statistics/employeeStatues.do) indique **143 850 personnes effectivement en poste** dans la catégorie `공기업` (entreprises publiques) **fin juin 2026** ; il présente aussi d’autres catégories d’organismes publics. La [définition ALIO des organismes publics désignés](https://alio.go.kr/guide/publicAgencyStatus.do) dépend d’une désignation annuelle par l’État. C’est un périmètre institutionnel utile pour l’empreinte des entreprises publiques, pas l’emploi de **toutes les administrations publiques**, ni un ratio de salariés publics/privés, ni un recensement garanti de toutes les sociétés contrôlées par l’État. Ne pas additionner les catégories d’ALIO en les appelant toutes « entreprises publiques ».

#### KR-4

**Suspects selon la nationalité, pas taux de criminalité des résidents.**
Le parquet sud-coréen publie [*2025 Statistical Analysis on Crime*, tableau 3-1-6-A « nationalité des suspects », p. 521 (PDF dans l’archive ZIP)](https://www.spo.go.kr/common/files/Download.do?cfIdx=CF00000448&cfGroup=COMMON&cfRename=2bde417e-a8d4-4652-92cc-8fdb5bf17643.zip). Pour **2024**, la ligne totale distingue **36 609 fiches de suspects étrangers** de **1 368 576 fiches de suspects nationaux**, soit **1 405 185 fiches** au total. Les dix nationalités étrangères les plus fréquentes sont détaillées, les autres regroupées ; les 2,6 % affichés concernent **les fiches de suspects** et non l’ensemble des résidents étrangers ou un taux de délinquance par habitant. Les [notes méthodologiques, p. 1–2 (PDF dans l’archive ZIP)](https://www.spo.go.kr/common/files/Download.do?cfIdx=CF00000443&cfGroup=COMMON&cfRename=62cdae0a-7a0d-42e1-9a8c-9ea79bbd236b.zip) précisent que les fiches de personnes physiques proviennent des services d’enquête et que le millésime tient à leur saisie et validation, pas nécessairement à la date des faits. **Ni condamnations, ni personnes distinctes dédupliquées, ni ventilation par pays de naissance ou origine parentale.** Aucun dénominateur de population comparable n’a été vérifié ; l’origine/génération et l’appariement individuel restent non examinés.

### Chine (RPC)

**Précaution sur les sources.** Les chiffres cités ci-dessous sont publiés par le ministère des Finances et le Bureau national des statistiques (NBS), deux institutions de l’État chinois. « Officiel » désigne leur provenance, **pas une validation indépendante de leur exactitude** : cet audit vérifie les tableaux, les définitions annoncées et les périmètres accessibles, sans auditer les données primaires ni les méthodes de collecte. Les interpréter avec prudence et les confronter, si possible, à des sources externes documentant leurs propres méthodes et limites ; ne pas présenter un éventuel écart comme une preuve de manipulation sans éléments vérifiables.

#### CN-1

**Finances des administrations.**
Le [ministère des Finances — *General Government Operations*](https://www.mof.gov.cn/en/data/202309/t20230915_3907533.htm) publie la ligne **« Expenditure » de 37 835,8 milliards de yuans en 2022** (et les années 2018–2021), issue de la consolidation de quatre budgets avec élimination des transferts internes. La page explique l’exclusion des ventes de droits d’usage des terrains de la recette et le traitement correspondant des dépenses. Le [NBS — communiqué économique 2022, section I et notes 1–2](https://www.stats.gov.cn/english/PressRelease/202302/t20230227_1918979.html) donnait un **PIB nominal préliminaire de 121 020,7 milliards de yuans**. Sa [vérification finale du 29 décembre 2023, annexe 1, ligne GDP](https://www.stats.gov.cn/sj/zxfb/202312/t20231229_1946058.html) le ramène à **1 204 724 centaines de millions de yuans**, soit **120 472,4 milliards de yuans** ; l’annexe 2 (§ 1.2.2) exclut Hong Kong, Macao et Taiwan de ce PIB. Leur quotient **indicatif** est de **31,4 %** (37 835,8 / 120 472,4), **non publié** comme ratio officiel par ces sources. Le tableau du ministère des Finances n’explicite pas le même périmètre territorial ; vérifier son alignement, les méthodes comptables, d’éventuelles révisions ultérieures du PIB et les sources externes avant de diffuser un ratio comparable, en particulier la différence avec les **26 060,9 milliards** de dépenses du seul budget public général cités par le NBS. Le tableau consolidé ne ventile ni salaires/cotisations des agents ni consommation intermédiaire.

#### CN-2

**Nationalité, lieu de naissance et territoire.**
Le [National Bureau of Statistics (NBS) — 7e recensement, communiqué n° 8](https://www.stats.gov.cn/sj/tjgb/rkpcgb/qgrkpcgb/202302/t20230206_1902008.html) compte des résidents de **Hong Kong, Macao et Taiwan** ainsi que des ressortissants étrangers sur le continent ; la nationalité ou l’origine territoriale n’est pas le **lieu de naissance**. Le [communiqué statistique NBS 2025](https://www.stats.gov.cn/english/PressRelease/202602/t20260228_1962661.html) précise que ses statistiques nationales excluent **Hong Kong, Macao et Taiwan** ; son décompte de population exclut aussi les résidents étrangers. Son chômage urbain enquêté n’est pas un chômage des personnes nées à l’étranger, et ses statistiques d’entreprises industrielles à participation étatique, au-dessus d’un seuil, ne recensent pas toutes les entreprises publiques. Les périmètres population/territoire ne doivent pas être fusionnés avec ceux de Taiwan.

## Décision pour le tableau de bord et suites

**Seules les 28 cases assorties d’une publication ou d’un proxy précisément identifié ont été renseignées dans l’application (9 pour Taiwan, 12 pour le Japon, 5 pour la Corée du Sud et 2 pour la Chine).** Un résultat limité n’équivaut pas à un profil exhaustivement revu ; **?** ne justifie jamais `not_identified`. Les profils fournissent la source officielle et la limite de chaque statut retenu ; avant d’ingérer des valeurs ou de valider d’autres cases, relever la table et la variable exactes, vérifier la population, le territoire, l’année, l’unité et le dénominateur, puis ajouter des tests. Les priorités restantes sont, pour le Japon, les séries de génération migratoire et la définition SNA de consommation intermédiaire face au GFS, puis une part des entreprises par contrôle ; pour la Corée du Sud, une définition officielle vérifiable de « second generation », ainsi que des tableaux spécifiques sur l’emploi des administrations, les finances et la délinquance par origine/génération ; pour la Chine, la compatibilité du périmètre territorial des dépenses avec le PIB et les éventuelles révisions ultérieures avant de fixer le ratio dépenses/PIB. Vérifier séparément les autres dimensions dans les portails statistiques nationaux avant de conclure à l’absence de publication.

Les pages officielles ci-dessus ont été consultées ; plusieurs détails coréens et japonais proviennent des PDF joints. Pour la Corée, le PDF MODS de quatre pages a été examiné sans trouver de définition parentale ; aucune nouvelle dimension n’a été validée à partir de cette seule catégorie. Pour la Chine, le quotient 2022 à partir du PIB vérifié en 2023 est une estimation documentaire, pas une série ingérée par l’application. Les classeurs du recensement DGBAS ont été lus via les liens de la page officielle, mais leur téléchargement en terminal a nécessité de désactiver **pour cette inspection seulement** la vérification du certificat TLS : leur authenticité cryptographique n’a donc pas été vérifiée lors de cette lecture. Les portails génériques OCDE et ILOSTAT ne prouvent **aucune couverture pays/dimension** : certains accès ont été bloqués (403 ou rendu JavaScript), sans que cela démontre l’absence de données. Des restrictions d’accès ponctuelles à certains sites taïwanais ne prouvent pas non plus l’indisponibilité. Voir les [règles générales du catalogue](data-availability.md) pour l’interprétation des statuts et les limites de comparabilité.
