# Sondages et enquêtes d'opinion

## Objectif

Étudier l'ajout au dashboard de séries récurrentes portant sur l'opinion en France : confiance politique, perception de la situation économique, protection sociale, préoccupations et autres sujets suivis dans le temps.

Ce document est un **journal de recherche et de décision** : le pilote Camme est disponible, mais les autres sources restent candidates. Il doit être mis à jour à mesure que les sources, licences, questionnaires et formats sont vérifiés.

Dernier contrôle : **16 octobre 2026**.

## Est-ce une bonne idée ?

Oui, à condition de ne pas transformer le dashboard en agrégateur de résultats isolés.

L'intérêt principal est de confronter des indicateurs objectifs à la perception du public. Par exemple, une série sur l'inflation peut être affichée à côté de l'opinion des ménages sur l'évolution des prix. Les séries récurrentes permettent aussi d'éviter de sélectionner uniquement les sondages qui confirment un récit particulier.

Les principaux risques sont :

- la rupture de comparabilité lorsqu'une question, une population ou un mode de collecte change ;
- la confusion entre un résultat d'enquête et une mesure objective du phénomène étudié ;
- la dépendance à des PDF, graphiques intégrés ou pages web difficiles à automatiser ;
- l'absence de licence explicite pour les données produites par des organismes privés ;
- la mise en avant de variations inférieures à la précision réelle d'un sondage.

**Recommandation :** commencer avec une série institutionnelle structurée et une série annuelle de confiance bien documentée. Ne pas intégrer une source tant que sa réutilisation, ses libellés et ses ruptures méthodologiques ne sont pas établis.

## Critères d'admission

Une série candidate doit satisfaire les contrôles suivants :

1. **Récurrence :** au moins trois vagues comparables et un calendrier identifiable.
2. **Stabilité :** libellé de question, modalités de réponse et population suffisamment stables.
3. **Traçabilité :** institut, commanditaire, dates de terrain, taille d'échantillon et méthode accessibles.
4. **Accès :** résultats disponibles dans un format reproductible ; CSV, JSON ou API sont préférés.
5. **Réutilisation :** licence ou autorisation explicite compatible avec le dashboard.
6. **Valeur éditoriale :** série utile pour comprendre une évolution et non simple classement de personnalités.
7. **Honnêteté statistique :** métadonnées, ruptures et incertitude présentées avec la courbe.

## Résumé des candidats

| Priorité | Source et série | Sujet | Fréquence | Couverture vérifiée | Accès observé | Décision provisoire |
|---|---|---|---|---|---|---|
| 1 | INSEE — enquête Camme | Confiance et anticipations des ménages | Mensuelle | Dispositif depuis 1958 ; mensuel depuis janvier 1987 | Résultats mensuels et séries INSEE ; microdonnées chercheurs en N+1 | **Pilote intégré** |
| 2 | CEVIPOF — Baromètre de la confiance politique | Confiance sociale, politique et institutionnelle | Annuelle, avec vagues supplémentaires | Vagues publiées de 2010 à 2026 ; rétrospective 2009–2024 | Résultats par vague principalement en PDF | **No-go : questions et droits non vérifiés** |
| 3 | DREES — Baromètre d'opinion | Protection sociale, santé, retraites, inégalités | Annuelle ; certaines questions alternées | Quatre réponses contrôlées en 2024 et 2025 ; rétrospective plus longue non validée pour publication | Catalogue officiel, tableaux agrégés Excel et questionnaires ; CSV de microdonnées exclus | **Pilote 2024–2025 intégré ; historique exclu** |
| 4 | Eurobaromètre | Opinions comparables en France et dans l'Union européenne | Plusieurs vagues selon le programme | Longue série annoncée, détail à vérifier indicateur par indicateur | Portail, archives GESIS et quelques jeux dérivés structurés | **Ne pas intégrer globalement** |
| 5 | Elabe — Observatoire politique | Confiance dans l'exécutif et personnalités | Mensuelle | Historique annoncé depuis octobre 2015 | Visualisation Infogram et publications web | **Veille, pas de pipeline pour l'instant** |
| 6 | Ipsos bva–CESI — Baromètre politique | Popularité, préoccupations, questions d'actualité | Mensuelle | Éditions reliées visibles au moins depuis janvier 2024 sur la page contrôlée | Pages, graphiques Flourish et rapports PDF | **Veille, licence et export à vérifier** |
| Exclu | Kantar | Divers | Variable | Non vérifiée | Aucun fonds ouvert stable identifié | **Hors du premier périmètre** |

La « couverture vérifiée » décrit uniquement ce que les pages officielles contrôlées permettent d'établir. Elle ne prouve pas que toutes les questions sont comparables sur toute la période.

## Sources examinées

### INSEE — enquête mensuelle de conjoncture auprès des ménages (Camme)

La [fiche source de l'INSEE](https://www.insee.fr/fr/metadonnees/source/serie/s1208) indique que :

- l'enquête recueille chaque mois l'opinion des ménages sur leur environnement économique et leur situation personnelle ;
- elle mesure notamment les anticipations de consommation et d'épargne ainsi que la perception de phénomènes comme l'évolution des prix ;
- le dispositif existe depuis 1958 et l'enquête est mensuelle depuis janvier 1987 ;
- environ 2 600 ménages sont interrogés chaque mois en France métropolitaine, avec environ 1 800 à 2 100 répondants ;
- les résultats sont publiés chaque mois par l'INSEE ; une partie est transmise à la Commission européenne ; les données complètes sont accessibles aux chercheurs via Progedo en N+1.

**Pourquoi la retenir :** fréquence élevée, méthodologie publique et série directement adaptée à une visualisation temporelle.

**Indicateurs candidats :** indicateur synthétique de confiance des ménages, opinion sur le niveau de vie, situation financière passée et future, opportunité d'épargner, chômage anticipé et prix anticipés.

**Résultat de l'audit Camme (pilote intégré) :**

- récupération automatisée via l'API SDMX BDM publique de l'Insee ; les données archivées sont ensuite la seule entrée du pipeline de préparation ;
- séries vérifiées : `001587668` (confiance synthétique), `000857192` (anticipations de prix) et `000857190` (anticipations de chômage) ;
- l'instantané contrôlé contient 477 observations par série, de 1987-01 à 2026-09 ; la couverture est celle de l'extraction auditée et pourra évoluer lors des mises à jour ;
- les trois séries sont des soldes d'opinion CVS, unité source `SO` ; elles ne sont ni des pourcentages ni des indices base 100 ;
- les contrôles automatisés valident les codes attendus, unités, périodes mensuelles et métadonnées. Les trous restent manquants et interrompent les courbes ;
- les données téléchargées sont diffusées dans les conditions de réutilisation de la statistique publique de l'Insee ; la source officielle et ses limites sont liées dans l'interface.

Les libellés de question ne sont pas nécessairement une transcription du questionnaire brut : l'interface les présente comme libellés Insee. L'extrait BDM ne fournit pas par observation les dates de terrain ni les effectifs exacts ; la note d'interface précise la fourchette générale publiée par l'Insee. Les éventuelles ruptures de méthode doivent continuer à être surveillées au fil des mises à jour.

### CEVIPOF — Baromètre de la confiance politique

La [page officielle du CEVIPOF](https://www.sciencespo.fr/cevipof/fr/content/le-barometre-de-la-confiance-politique.html) décrit une base longitudinale portant sur la confiance en soi, dans les autres, les institutions, le personnel politique et le fonctionnement démocratique.

La page répertorie les vagues 1 à 17, de janvier 2010 à février 2026, avec plusieurs vagues intermédiaires. Elle propose également une analyse rétrospective 2009–2024. En 2026, l'enquête est annoncée comme réalisée par **OpinionWay**.

**Correction d'une note antérieure :** aucune preuve n'a été trouvée d'un passage du CEVIPOF à « Ipsos–CESI » en 2025. Cette mention confondait vraisemblablement le baromètre du CEVIPOF avec celui d'Ipsos bva–CESI pour *La Tribune Dimanche*. Elle ne doit pas être reprise.

**Pourquoi la retenir :** profondeur historique et fort intérêt éditorial pour la confiance institutionnelle.

**Limites :**

- les résultats contrôlés sont surtout présentés sous forme de rapports PDF ;
- les partenaires, pays comparés et vagues supplémentaires varient selon les éditions ;
- l'identité du libellé et de la population doit être vérifiée question par question ;
- la licence de réutilisation des chiffres et la possibilité de republier une série dérivée restent à confirmer.

**Contrôles restants :** choisir trois à cinq questions stables, relever leur formulation exacte dans chaque vague, construire un tableau de concordance et demander une autorisation si aucune licence explicite n'est fournie.

### DREES — Baromètre d'opinion

**Point de contrôle du 16 octobre 2026 :** la [fiche officielle de l'enquête](https://drees.solidarites-sante.gouv.fr/sources-outils-et-enquetes/le-barometre-dopinion-de-la-drees) est accessible et indique un suivi **annuel depuis 2000** sur la santé, la protection sociale et les inégalités. Certains modules reviennent seulement une année sur deux ; ne pas supposer que toute question est annuelle. La page renvoie à des questionnaires et à des résultats agrégés téléchargeables.

Le [catalogue officiel DREES](https://data.drees.solidarites-sante.gouv.fr/explore/dataset/431_le-barometre-d-opinion/) et son [API de métadonnées](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/431_le-barometre-d-opinion) listent des pièces jointes annuelles. La licence déclarée **Licence Ouverte v2.0 (Etalab)** porte sur ce jeu de données ; la fiche de l'enquête demande en outre de citer « Source : Baromètre d'opinion Drees, annéeX - annéeY » pour la période utilisée. Cela concerne les résultats diffusés ; les microdonnées ne sont pas nécessaires au dashboard.

**Extraction auditée (classeur agrégé, sans données individuelles) :** [tris à plat complets 2025, XLSX](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/431_le-barometre-d-opinion/attachments/2025_barometre_drees_tap_complets_v2_xlsx). Téléchargement HTTP 200 le 16 octobre 2026 ; le classeur contient 203 feuilles, dont un sommaire et des colonnes annuelles de résultats pondérés. Quatre couples question/modalité candidats relevés dans ce classeur :

| Code (feuille) | Libellé abrégé de la question / réponse | Couverture non vide constatée | 2025 (% pondéré) |
|---|---|---|---:|
| IN02 (45) | Inégalités en France depuis cinq ans / « Ont plutôt augmenté » | 2000–2025, sauf 2003 | 85,70 |
| IN03 (46) | Inégalités en France à l'avenir / « Vont plutôt augmenter » | 2000–2025, sauf 2003 | 86,46 |
| PE01 (52) | Pauvreté et exclusion en France depuis cinq ans / « Ont augmenté » | 2000–2025, sauf 2003 | 92,08 |
| PE02 (53) | Pauvreté et exclusion en France à l'avenir / « Vont plutôt augmenter » | 2000–2025, sauf 2003 | 91,54 |

Ces valeurs sont des **parts de réponses**, pas une mesure des inégalités ni du taux de pauvreté. La formulation reproduite ici est abrégée : les intitulés du classeur utilisent des points de suspension. La comparaison des [questionnaires 2024](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/431_le-barometre-d-opinion/attachments/barometre2024_questionnaire_vf_pdf) et [2025](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/431_le-barometre-d-opinion/attachments/barometre2025_questionnaire_vf_pdf) confirme ces quatre questions et modalités identiques sur **deux** vagues ; ils portent tous deux la mention « SOCLE 2000 - ». Cela ne démontre pas à lui seul une formulation identique sur les 25 vagues. Les colonnes adjacentes contiennent les effectifs pondérés ; ne pas les prendre pour des effectifs bruts ni utiliser la colonne d'une autre modalité. Le millésime 2003 absent ne doit pas être interpolé.

La [description générale du catalogue DREES](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/431_le-barometre-d-opinion) décrit des enquêtes par quotas, en face à face, auprès d'au moins 3 000 personnes représentatives de la population vivant en France métropolitaine ; elle ne précise pas la population d'âge, les dates ou l'institut de chaque vague. La [note méthodologique 2025](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/431_le-barometre-d-opinion/attachments/2025_barometre_drees_note_methodologique_pdf) indique une enquête Ipsos bva auprès de **4 002 personnes de 18 ans ou plus**, menée **en face à face du 13 octobre au 18 décembre 2025** avec quotas. Ne pas appliquer cet effectif et ces dates aux autres années. Le [questionnaire 2025](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/431_le-barometre-d-opinion/attachments/barometre2025_questionnaire_vf_pdf) et les dictionnaires de variables sont également disponibles.

Le [classeur rétrospectif 2024](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/431_le-barometre-d-opinion/attachments/2024_barometre_drees_tap_complets_v2_xlsx) a également été téléchargé et comparé le 16 octobre 2026 : ses 24 années communes pour ces quatre modalités ont les mêmes valeurs pondérées (écart inférieur à 0,001 point). Les numéros de feuilles ont pourtant changé entre éditions (IN02 : 55 → 45 ; IN03 : 56 → 46 ; PE01 : 70 → 52 ; PE02 : 71 → 53) : un futur parseur doit repérer les **codes de question**, jamais les numéros de feuilles fixes.

**Limites de reproductibilité :** le jeu Opendatasoft est un *catalogue de pièces jointes sans lignes de données* (`has_records: false`). Son export CSV/JSON peut donc être vide et n'est pas une série agrégée. D'autres pièces jointes CSV sont décrites comme microdonnées ; ne pas les ingérer pour cette visualisation. La [fiche fédérée data.gouv.fr](https://www.data.gouv.fr/datasets/le-barometre-dopinion) signale plusieurs anciennes pièces jointes en 404 et affiche une couverture temporelle qui ne reflète pas nécessairement les fichiers récents : privilégier l'API DREES et valider chaque ressource avant archivage. Le 16 octobre 2026, l'[ancienne ressource « questionnaire 2023 »](https://www.data.gouv.fr/api/1/datasets/r/e8a6f5ee-5d18-40cc-813a-720c4f96647f) renvoyait effectivement une erreur `NotFoundResource` (404) sur l'API DREES : la présence d'un lien fédéré ne suffit pas à prouver que le PDF est encore disponible.

La fiche DREES répertorie aussi des questionnaires de 2012 à 2024. L'[API officielle du jeu](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/431_le-barometre-d-opinion) ne liste que les questionnaires 2024 et 2025 parmi ses pièces jointes actuelles ; la [fiche fédérée data.gouv.fr](https://www.data.gouv.fr/api/1/datasets/le-barometre-dopinion/) conserve le lien 2023 avec `check:available: false` (404). Cependant, une [capture du 3 décembre 2023 de la fiche DREES](https://web.archive.org/web/20231203052424/https://www.drees.solidarites-sante.gouv.fr/sources-outils-et-enquetes/le-barometre-dopinion-de-la-drees) conserve les URL d'origine. Le 17 octobre 2026, les [questionnaires DREES 2018](https://web.archive.org/web/20240618180045/https://www.drees.solidarites-sante.gouv.fr/sites/default/files/2021-01/barometre_drees_2018_questionnaire%281%29.pdf), [2020](https://web.archive.org/web/20240902163512/https://drees.solidarites-sante.gouv.fr/sites/default/files/2021-07/Questionnaire%202020.pdf) et [2021](https://web.archive.org/web/20240618192836/https://www.drees.solidarites-sante.gouv.fr/sites/default/files/2022-10/Barometre2021_questionnaire.pdf) ont été obtenus en PDF depuis ces captures (HTTP 200, signature `%PDF`, extraction `pdftotext` réussie), sans stocker de réponses individuelles. Le téléchargement des URL d'origine renvoie actuellement une page HTML de protection malgré HTTP 200 : **ne pas traiter ce code 200 comme une validation du PDF vivant**. Une [capture du 13 décembre 2025 de la fiche](https://web.archive.org/web/20251213192109/https://drees.solidarites-sante.gouv.fr/sources-outils-et-enquetes/le-barometre-dopinion-de-la-drees) fournit aussi les chemins officiels des questionnaires [2022](https://drees.solidarites-sante.gouv.fr/sites/default/files/2025-05/Barometre2022_questionnaire_vf.pdf) et [2023](https://drees.solidarites-sante.gouv.fr/sites/default/files/2025-05/Barometre2023_questionnaire_vf.pdf), mais la capture PDF testée pour chacun renvoie 404 et ces URL d'origine servent actuellement du HTML de protection (HTTP 200, non-PDF). **Leurs textes restent non vérifiés** ; ces liens ne débloquent donc pas les vagues 2022–2023.

**Comparabilité constatée, pas encore complète :** en 2018, les quatre questions `IN2`, `IN3`, `PE1`, `PE2` ont les mêmes textes, modalités cibles et filtres « non » que `IN02`, `IN03`, `PE01`, `PE02` en 2024–2025 (zéros ajoutés dans les codes récents). En 2020 et 2021, `IN2`, `IN3` et `PE2` gardent ces formulations et leur filtre « non », mais `PE1` est scindée : `PE1_AB` (sous-échantillon `sdsplit = 1 ou 2`) demande « depuis 5 ans », tandis que `PE1_CD` (`sdsplit = 3 ou 4`) demande « DEPUIS LA CRISE DU COVID ». Dans la [feuille `52` du classeur agrégé 2025](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/431_le-barometre-d-opinion/attachments/2025_barometre_drees_tap_complets_v2_xlsx), la ligne « Base brute » de `PE01` indique **2 001 en 2020 et 2 002 en 2021**, contre **4 002 en 2022** ; le [dictionnaire des variables 2025](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/431_le-barometre-d-opinion/attachments/dico_variable2025_vf_xlsx) et le sommaire du classeur libellent tous deux `PE01` « depuis 5 ans ». Cela concorde avec `PE1_AB` posé à une moitié de l'échantillon, mais ne documente pas explicitement la règle de calcul du tableau. En particulier, ne pas présenter ces résultats comme une question identique posée à tous ni comme un effectif de 4 000 répondants. Le questionnaire 2021 précise une enquête en face à face, 4 000 personnes interrogées en 2020 et 2021, un âge minimum de 18 ans et un calage des poids sur les variables de quotas (âge, sexe, profession de la personne de référence, avec stratification géographique). Il ne donne pas à lui seul les dates de terrain, l'institut ni la règle exacte de sélection des variantes de `PE1` dans le classeur.

**Contrôle complémentaire du 17 octobre 2026 :** les [questionnaires DREES 2012](https://web.archive.org/web/20240618194335/https://www.drees.solidarites-sante.gouv.fr/sites/default/files/2021-01/questionnaire_2012%281%29_0.pdf) et [2013](https://web.archive.org/web/20240618190222/https://www.drees.solidarites-sante.gouv.fr/sites/default/files/2021-01/baro_opinion_drees_quest2013%281%29.pdf) portent les mêmes quatre libellés et modalités cibles, sous les numéros `Q15`, `Q16`, `Q24`, `Q25` ; les PDF [2016](https://web.archive.org/web/20240618194656/https://www.drees.solidarites-sante.gouv.fr/sites/default/files/2021-01/questionnaire_drees_2016-2%281%29.pdf) et [2017](https://web.archive.org/web/20240618193802/https://www.drees.solidarites-sante.gouv.fr/sites/default/files/2021-01/barometre_2017_questionnaire%281%29.pdf) présentent `IN2`, `IN3`, `PE1`, `PE2` avec les mêmes textes, modalités et filtres « non » que 2018. Les captures des PDF 2014, 2015 et 2019 ont répondu HTTP 200 mais avec seulement 1 048 576 octets et `pdftotext` en échec ; la variante de replay `id_` pour 2019 a renvoyé la même troncature : **ces trois vagues ne sont pas auditées**, malgré ce statut HTTP. Les codes ont varié entre questionnaires ; l'identité des libellés observée sur quelques vagues n'établit toujours pas la méthode ni la comparabilité sur toute la série.

**Limite historique non levée :** les bases brutes suggèrent que `PE01` 2020–2021 provient de `PE1_AB`, mais aucun document consulté ne confirme explicitement cette règle de calcul. Ces points ne sont pas publiés dans le pilote. Une éventuelle extension historique devrait les exclure ou disposer d'une preuve documentaire et signaler le demi-échantillon avec son dénominateur ; les vérifications ponctuelles ci-dessus ne valident pas toute la période 2000–2025.

**Décision de périmètre (17 octobre 2026) :** aucun contact par e-mail n'est prévu. Publier un premier volet DREES **limité à 2024 et 2025** pour les quatre questions contrôlées dans les deux questionnaires officiels et dans les deux éditions du classeur agrégé. Ces deux points annuels illustrent un changement de parts de réponses, pas une tendance historique établie ni un résultat sur la pauvreté ou les inégalités mesurées. La population, le mode et les dates précis de 2024 ne sont pas déduits de la note 2025 ; n'afficher pour 2024 que les éléments documentés par la description générale de l'enquête. Les années 2000–2023 et les variantes `PE1` 2020–2021 restent **exclues du pilote**, malgré leur présence dans le classeur. L'extension future exige un audit par millésime et ne sera pas déclenchée automatiquement par une mise à jour du fichier. Comparer les nouvelles éditions avant de remplacer les valeurs publiées ; la concordance 2024/2025 ne garantit pas les révisions futures. La [page de contact DREES](https://drees.solidarites-sante.gouv.fr/article/vous-souhaitez-nous-contacter) demande une citation exacte et de signaler la reproduction de graphiques ou tableaux, sans en dénaturer le sens ; conserver la citation et la provenance avec les résultats. Aucun message n'a été envoyé.

**Pilote livré le 17 octobre 2026 :** le classeur officiel 2025 de tris à plat agrégés est archivé dans Bronze (`drees_barometer/barometre_2025_tap.xlsx`, SHA-256 `ed4d3dc32a897010a47823989b1ce3e6acf7c01b28eed5b2426058d130b41525`, licence Licence Ouverte v2.0). Le parseur retrouve les quatre codes dans `SOMMAIRE`, vérifie libellés, modalités, bases brutes et pourcentages pondérés, et n'autorise **que 2024 et 2025**. Une réponse inattendue, un millésime pilote manquant ou un téléchargement invalide empêchent l'archivage et la préparation Gold ; aucun CSV de microdonnées n'est téléchargé. La préparation locale stricte et le rafraîchissement refusent la publication sans Camme **et** sans DREES. Le Gold local préparé contient **12 682 observations, 44 indicateurs**, dont exactement huit points DREES et toujours 1 431 points Camme. La note de graphique et le CSV distinguent les unités et métadonnées de chaque source, signalent la portée 2024–2025 et n'attribuent pas les dates 2025 à 2024. Cette validation est locale (tests et préparation), pas une vérification des vagues 2000–2023.

**Séquence technique du pilote borné (réalisée, à maintenir lors des éditions suivantes) :**

1. Archiver **uniquement** le classeur officiel de tris à plat agrégés, avec millésime, URL, licence et empreinte ; ne pas utiliser les CSV de microdonnées ni l'export CSV vide du catalogue. Échouer en cas de feuille ou de question attendue absente au lieu de produire une courbe tronquée.
2. Retrouver les feuilles par `IN02`, `IN03`, `PE01`, `PE02` dans le sommaire, puis valider la modalité exacte et lire la colonne **pourcentage pondéré** à côté de l'effectif. Ne jamais figer les numéros de feuilles. Ne sélectionner que 2024 et 2025 ; ni interpolation ni rétrospective 2000–2023 dans ce pilote.
3. Étendre les contrats et contrôles dans `catalog.py` et `quality.py` selon la source : le contrôle `survey_id == insee_camme`, période `YYYY-MM`, unité solde et mode téléphonique ne s'applique **pas** à DREES (`YYYY`, `%`, face à face en 2025). Ne pas remplir artificiellement les dates de terrain ou les effectifs des autres années.
4. Ajouter un rendu annuel séparé dans l'onglet *Opinions et confiance* ; ne pas envoyer des années `YYYY` dans `build_survey_figure()` qui attend `YYYY-MM`. Présenter l'unité %, la réponse mesurée, le mode et la citation DREES dans le graphique, la note et le CSV.
5. Tester sur des fixtures de classeurs où les feuilles changent de numéro, où 2003 manque et où une modalité ou une question change ; contrôler la conservation du Gold précédent en cas de téléchargement ou de parsing invalide, ainsi que l'impact du nouveau jeu sur la publication stricte Camme.

### Eurobaromètre

Le portail de l'[Eurobaromètre](https://europa.eu/eurobarometer/) et le [service d'archives de GESIS](https://www.gesis.org/en/eurobarometer-data-service/home) sont les points d'entrée à examiner. L'accès automatisé à GESIS a été bloqué par une protection web pendant ce contrôle ; le contenu de l'archive n'a donc pas été validé ici.

L'affirmation précédente selon laquelle la réutilisation de l'Eurobaromètre exige nécessairement une permission était trop générale. La [politique de réutilisation d'Eurostat](https://ec.europa.eu/eurostat/web/main/help/copyright-notice) autorise en principe la réutilisation des données statistiques et publications diffusées sur son site, sous réserve d'attribution et d'exceptions. Il reste néanmoins à vérifier que les ressources Eurobaromètre visées sont effectivement diffusées par Eurostat ou sous les mêmes conditions et qu'elles ne contiennent pas de droits de tiers.

Un jeu structuré très ciblé a été trouvé sur data.gouv.fr : [évolution de la tolérance à la corruption en France](https://www.data.gouv.fr/datasets/afa-eurobarometre-evolution-tolerance-corruption-france), publié par les ministères économiques et financiers sous Licence Ouverte 2.0, avec exports CSV et JSON. Sa couverture déclarée ne commence qu'en 2022 : c'est un exemple exploitable, mais pas une série longue suffisante à lui seul.

**Décision :** ne pas traiter « Eurobaromètre » comme une source unique. Sélectionner un indicateur précis, puis contrôler sa question, ses vagues, son fichier et sa licence.

### Elabe — Observatoire politique

La [page historique d'Elabe](https://elabe.fr/observatoire-politique/) annonce une série mensuelle pour *Les Echos* et Radio Classique : confiance dans l'exécutif depuis le début du quinquennat et popularité d'autres personnalités depuis octobre 2015. Elle indique une méthodologie constante de 1 000 adultes interrogés en ligne.

**Point positif :** série récurrente et méthodologie synthétique publiquement décrite.

**Blocages :** les valeurs sont présentées dans une visualisation Infogram ; aucun export ouvert ni licence de réutilisation n'a été identifié pendant ce contrôle. « Visible publiquement » ne signifie donc pas « donnée ouverte ».

### Ipsos bva–CESI — Baromètre politique pour La Tribune Dimanche

La [page du baromètre Ipsos](https://www.ipsos.com/fr-fr/barometre-politique-ipsos-la-tribune-dimanche) présente une publication mensuelle, un rapport complet, des graphiques Flourish et des liens vers les éditions précédentes. La vague contrôlée porte sur 1 000 adultes et traite notamment de la popularité, des préoccupations et des anticipations économiques.

**Point positif :** les préoccupations des Français pourraient fournir des séries thématiques utiles.

**Blocages :** l'historique directement visible sur la page contrôlée commence en 2024, les résultats sont surtout en PDF ou dans des graphiques intégrés, et aucune licence autorisant la republication dans le dashboard n'a été identifiée.

**Attention :** ce baromètre est distinct du Baromètre de la confiance politique du CEVIPOF.

### Kantar

Aucun catalogue ouvert, API ou archive stable adaptée à un pipeline reproductible n'a été identifié. Kantar reste exclu du premier périmètre. Cette exclusion pourra être réexaminée uniquement si un jeu précis et une autorisation claire sont trouvés.

## Plan d'ajout au dashboard

### Périmètre de la première version

La première version doit rester volontairement étroite :

- un nouvel onglet **Opinions et confiance** dans le dashboard France ;
- une seule source automatisée, l'enquête Camme de l'INSEE ;
- trois séries au maximum : confiance synthétique, prix anticipés et chômage anticipé ;
- France métropolitaine uniquement, conformément au champ de la source ;
- aucune donnée privée ni extraction de PDF dans ce premier incrément ;
- aucune agrégation des séries en un score global d'« humeur » ou de « déclin ».

Le CEVIPOF constituera un deuxième incrément séparé après vérification des questions et des droits de réutilisation.

### Étape 0 — verrouiller les données candidates

**Livrable :** une fiche de décision par série Camme retenue.

1. Identifier les codes exacts des séries INSEE et leur point d'accès stable.
2. Télécharger un échantillon sans l'intégrer au pipeline de production.
3. Vérifier la couverture, l'unité, la fréquence, les valeurs manquantes, les révisions et les ruptures.
4. Choisir explicitement les séries CVS/CJO ou brutes ; ne jamais les mélanger dans une même courbe.
5. Enregistrer la licence, l'URL officielle et la date de dernière mise à jour.
6. Abandonner une série si son code, sa définition ou son historique ne peuvent pas être reproduits.

**Critère de sortie :** au moins une série dispose d'un identifiant stable, d'un téléchargement reproductible et d'une documentation suffisante.

### Étape 1 — étendre le contrat de données

Le pipeline actuel produit un unique tableau conforme à `common-observation-v2` dans `data/silver/observations.csv` et `data/gold/indicators.csv`. Les sondages doivent rejoindre ce flux plutôt que créer un fichier parallèle.

Ajouter au schéma commun les champs facultatifs suivants :

| Champ proposé | Rôle |
|---|---|
| `survey_id` | Identifiant stable de l'enquête, par exemple `insee_camme` |
| `question_id` | Identifiant stable de la question ou de la série |
| `question_wording` | Formulation exacte ou libellé officiel |
| `fieldwork_start` / `fieldwork_end` | Dates de collecte, distinctes de la publication |
| `sample_size` | Nombre de répondants lorsque la source le publie |
| `collection_mode` | Téléphone, web, face-à-face ou mode mixte |
| `commissioner` | Commanditaire de l'enquête |
| `survey_institute` | Organisme ayant réalisé l'enquête |
| `response_basis` | Pourcentage, solde d'opinion ou indice |

Pour Camme, certaines métadonnées décrivent le dispositif plutôt que chaque observation. Elles pourront être répétées dans les lignes gold afin que les exports CSV restent autonomes.

Fichiers concernés :

- `src/france_dashboard/pipeline.py` pour `COMMON_COLUMNS` et le numéro de schéma ;
- `app.py` pour `COMMON_DOWNLOAD_COLUMNS` ;
- `src/france_dashboard/quality.py` pour les règles propres aux sondages ;
- `src/france_dashboard/catalog.py` pour les contrats des nouveaux indicateurs.

**Critère de sortie :** les données existantes restent compatibles et une observation de sondage complète passe les validations.

### Étape 2 — enregistrer et archiver la source INSEE

Ajouter la ressource Camme dans `src/france_dashboard/sources.py` avec :

- URL de téléchargement et URL de documentation distinctes ;
- éditeur, licence, nom de fichier et millésime ;
- identifiants exacts des séries retenues ;
- paramètres de requête explicites, sans récupération implicite de toutes les séries INSEE.

Le mécanisme existant de téléchargement doit archiver le contenu sous `data/bronze/`, puis inscrire dans le manifeste l'horodatage, le hash SHA-256, la publication et le chemin local. Le parser ne doit jamais appeler l'API en direct pendant `prepare_data` : il doit lire uniquement l'archive bronze, conformément aux autres pipelines.

**Critère de sortie :** `scripts/fetch_data.py --source <source_id>` produit une archive et un manifeste reproductibles, et rejette une réponse HTML ou un fichier incomplet.

### Étape 3 — créer le pipeline de sondages

Créer `src/france_dashboard/survey_pipeline.py` avec des fonctions petites et testables :

1. lecture de l'archive Camme et de sa métadonnée de manifeste ;
2. sélection explicite des codes autorisés ;
3. conversion des périodes mensuelles dans un format canonique `YYYY-MM` ;
4. conversion des valeurs sans interpolation ;
5. ajout des métadonnées d'enquête et des notes méthodologiques ;
6. attribution d'un `break_id` lorsqu'une rupture officielle est connue ;
7. retour d'une liste de `DataFrame`, comme les chargeurs existants.

Brancher ensuite `load_survey_series(raw_root)` dans `prepare_data()` avant concaténation et validation.

**Règles à imposer :**

- aucune interpolation des mois manquants ;
- aucune conversion d'un solde d'opinion en pourcentage ;
- aucune fusion de séries brutes et CVS/CJO ;
- aucune réécriture silencieuse d'un millésime déjà archivé ;
- un changement de question, champ ou méthode crée une rupture, pas une courbe artificiellement continue.

### Étape 4 — renforcer les contrôles qualité

Ajouter une validation dédiée, appelée par `prepare_data()`, qui vérifie au minimum :

- `survey_id`, `question_id`, `response_basis`, `population_group` et `source_id` non vides ;
- période mensuelle au format `YYYY-MM` pour Camme ;
- unicité de `indicator_id × period × geography_id × question_id` ;
- unité conforme au contrat du catalogue ;
- valeurs finies et bornes adaptées au type de réponse ;
- cohérence des dates de terrain lorsqu'elles sont disponibles ;
- correspondance exacte entre source, institut, champ et indicateur ;
- rupture explicite si une méthode ou une population change.

Les contrôles génériques de `validate_observations()` doivent continuer à s'appliquer.

### Étape 5 — ajouter les contrats au catalogue

Déclarer les indicateurs Camme dans `src/france_dashboard/catalog.py` avec les mêmes garanties que les indicateurs actuels :

- libellé et aire `Opinions et confiance` ;
- unité et type de mesure ;
- calcul publié, sans recalcul non documenté ;
- population et géographie ;
- couverture temporelle effectivement chargée ;
- URL source ;
- limitations, caractère subjectif et éventuel ajustement saisonnier.

Le catalogue généré `data/gold/indicator_catalog.json` restera ainsi la source de vérité de l'interface.

### Étape 6 — construire l'onglet Opinions et confiance

Ajouter dans `app.py` un onglet France distinct des comparaisons internationales. Sa première version comprendra :

1. un texte expliquant la différence entre perception, solde d'opinion, indice et statistique objective ;
2. un sélecteur d'indicateur ;
3. une courbe mensuelle avec points visibles ;
4. une ligne de référence à 100 uniquement pour l'indice synthétique lorsque cette référence appartient à la définition officielle ;
5. des segments séparés aux ruptures ou lacunes, en réutilisant la logique de `_series_figure()` ;
6. un panneau méthodologique affichant question, population, terrain, institut, source, licence et dernière période préparée ;
7. un export CSV contenant les nouvelles colonnes de métadonnées.

Ne pas ajouter les sondages à la carte « dernière valeur » de la vue d'ensemble lors du premier incrément : une variation mensuelle isolée y serait trop facile à surinterpréter.

Pour éviter d'alourdir davantage `app.py`, extraire de préférence la mise en page et les fonctions de rendu dans `src/france_dashboard/survey_page.py`, sur le modèle des modules dédiés aux vues internationales.

### Étape 7 — tests à écrire

Créer au minimum :

- `tests/test_survey_fetch.py` : validation de la réponse source et de l'archivage ;
- `tests/test_survey_pipeline.py` : parsing, périodes mensuelles, métadonnées, valeurs manquantes et ruptures ;
- `tests/test_survey_quality.py` : doublons, mauvaises unités, dates incohérentes et métadonnées absentes ;
- `tests/test_survey_ui.py` : présence de l'onglet, libellés méthodologiques, segmentation des courbes et export.

Ajouter des fixtures minimales sous `tests/fixtures/` plutôt que dépendre du réseau dans les tests. Les tests existants du pipeline et du dashboard doivent continuer à passer.

### Étape 8 — documentation et mise en production

1. Ajouter les indicateurs réellement livrés à `docs/indicator-catalog.md`.
2. Documenter l'utilisation de l'onglet dans le `README.md` uniquement après son implémentation.
3. Mettre à jour ce fichier avec les codes de séries, périodes, ruptures et licences vérifiés.
4. Exécuter `make lint`, les tests ciblés, puis `make test`.
5. Exécuter `make data` sur une archive propre et contrôler le manifeste gold.
6. Vérifier manuellement le graphique, le panneau de source et le CSV téléchargé.

Le déploiement ne nécessite pas de nouveau service : le dashboard continue à lire le même fichier gold monté en lecture seule. Le job de rafraîchissement existant télécharge Camme via le registre commun ; la publication refuse désormais de remplacer le Gold si l'archive Camme manque ou n'est pas valide, y compris en mode de réutilisation hors réseau. La préparation manuelle (`make prepare-data`) exige aussi une archive Camme valide avant d'écrire les sorties. Pour une exploration locale volontairement incomplète, `uv run --locked python scripts/prepare_data.py --allow-partial` conserve le mode permissif ; ne pas publier ces sorties.

### Étape 9 — deuxième incrément CEVIPOF

Ne commencer cet incrément qu'après le pilote Camme.

1. Choisir trois à cinq questions stables et non des classements de personnalités.
2. Établir la matrice `vague × question × formulation × population × méthode × valeur`.
3. Confirmer par écrit la licence ou l'autorisation de réutilisation.
4. Préparer un fichier source versionné et vérifiable ; éviter un scraper PDF fragile exécuté à chaque rafraîchissement.
5. Utiliser des périodes de vague et non de simples années lorsque plusieurs vagues existent la même année.
6. Afficher séparément les vagues exceptionnelles ou panels réinterrogés.

### Ordre de livraison recommandé

| Lot | Contenu | Dépendance | Résultat vérifiable |
|---|---|---|---|
| A | Audit technique Camme | Aucune | Codes et fichier source validés |
| B | Schéma et validations | Lot A | Fixture de sondage acceptée, cas invalides rejetés |
| C | Fetch et pipeline Camme | Lot B | Observations présentes dans silver/gold |
| D | Catalogue et onglet Dash | Lot C | Courbe, méthode et CSV disponibles |
| E | Documentation et validation globale | Lot D | Lint, tests et génération complète réussis |
| F | Étude CEVIPOF | Pilote Camme validé | Décision d'intégration étayée |

### Définition de terminé pour le pilote

Le pilote Camme est terminé seulement si :

- la source est téléchargée et archivée automatiquement ;
- les observations sont reproductibles depuis le bronze ;
- les métadonnées permettent d'interpréter chaque valeur exportée ;
- les ruptures et absences ne sont pas reliées graphiquement ;
- l'interface distingue clairement perception et mesure objective ;
- la licence et la source officielle sont visibles ;
- les tests ciblés et la suite complète passent ;
- aucun sondage privé ou chiffre extrait manuellement n'est présenté comme automatiquement maintenu.

## Présentation recommandée dans le dashboard

Chaque graphique issu d'un sondage devrait afficher :

- la formulation exacte ou un lien direct vers celle-ci ;
- la population interrogée, la taille de l'échantillon et le mode de collecte ;
- la période de terrain, distincte de la date de publication ;
- l'institut et le commanditaire ;
- l'unité : pourcentage, solde d'opinion ou indice ;
- les changements de méthode et les vagues exceptionnelles ;
- la source et la licence ;
- une note indiquant que les écarts faibles ne doivent pas être surinterprétés.

Les courbes de popularité de personnalités doivent rester secondaires : les personnes testées et le contexte changent trop souvent pour constituer le socle du dashboard.

## Registre des points de contrôle

**État au 15 octobre 2026 :** pilote Insee Camme intégré (archivage, préparation,
catalogue, onglet et export CSV). Le dernier instantané réseau contrôlé va de
1987-01 à 2026-09. La validation complète du dépôt doit être relancée après la
finalisation de cette livraison. Le CEVIPOF reste le prochain incrément et n'est
pas présenté dans le dashboard. Son intégration est en statut **no-go** tant que
les formulations par vague et l'autorisation de republier une série dérivée ne
sont pas établies. Une page publique ou un rapport PDF accessible ne constitue
pas à lui seul une licence de réutilisation.

- [x] Confirmer l'existence et la fréquence mensuelle de Camme.
- [x] Confirmer la liste publique des vagues CEVIPOF 2010–2026.
- [x] Corriger la confusion CEVIPOF / Ipsos bva–CESI.
- [x] Vérifier qu'Elabe annonce une série mensuelle depuis octobre 2015.
- [x] Identifier au moins un export Eurobaromètre dérivé en CSV/JSON sous Licence Ouverte.
- [x] Identifier les trois codes de séries Camme retenus et tester leur téléchargement automatisé.
- [x] Vérifier la période, l'unité source et le caractère CVS des séries du pilote ; poursuivre la surveillance des ruptures lors des mises à jour.
- [x] Retrouver la fiche et le catalogue officiel du Baromètre d'opinion DREES, la périodicité annuelle, la licence du jeu et l'accès aux tableaux agrégés 2025.
- [x] Comparer les quatre questions DREES entre 2024 et 2025, leurs modalités et les 24 valeurs historiques communes des classeurs (aucune révision détectée à 0,001 point).
- [x] Vérifier les questions DREES 2024/2025 et borner leur intégration à ces vagues (quatre séries annuelles, huit valeurs pondérées ; pas de microdonnées).
- [x] Auditer plusieurs questionnaires antérieurs ; identifier le demi-échantillon `PE1_AB` en 2020–2021 et exclure ces années du pilote.
- [ ] Établir les libellés, méthodes et populations de chaque vague supplémentaire avant toute extension de l'historique DREES.
- [ ] Vérifier les libellés CEVIPOF retenus vague par vague.
- [ ] Clarifier par écrit la licence du CEVIPOF ; blocage de publication tant qu'une licence applicable ou une autorisation explicite n'est pas obtenue.
- [ ] Vérifier la licence de chaque ressource Eurobaromètre retenue.
- [ ] Vérifier s'il existe un export autorisé pour Elabe et Ipsos.
- [x] Définir la représentation des lacunes/ruptures dans l'interface (courbes segmentées ; aucune interpolation).

## Sources de référence

- [INSEE — enquête Camme](https://www.insee.fr/fr/metadonnees/source/serie/s1208)
- [DREES — fiche du Baromètre d'opinion](https://drees.solidarites-sante.gouv.fr/sources-outils-et-enquetes/le-barometre-dopinion-de-la-drees)
- [DREES — catalogue des pièces jointes et licence](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/431_le-barometre-d-opinion)
- [CEVIPOF — Baromètre de la confiance politique](https://www.sciencespo.fr/cevipof/fr/content/le-barometre-de-la-confiance-politique.html)
- [Portail Eurobaromètre](https://europa.eu/eurobarometer/)
- [GESIS — Eurobarometer Data Service](https://www.gesis.org/en/eurobarometer-data-service/home)
- [Eurostat — réutilisation des données](https://ec.europa.eu/eurostat/web/main/help/copyright-notice)
- [data.gouv.fr — licences de réutilisation](https://www.data.gouv.fr/fr/pages/legal/licences/)
- [AFA — évolution de la tolérance à la corruption](https://www.data.gouv.fr/datasets/afa-eurobarometre-evolution-tolerance-corruption-france)
- [Elabe — Baromètre politique, évolutions et historiques](https://elabe.fr/observatoire-politique/)
- [Ipsos — Baromètre politique Ipsos bva–CESI](https://www.ipsos.com/fr-fr/barometre-politique-ipsos-la-tribune-dimanche)
