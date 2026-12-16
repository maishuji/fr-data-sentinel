# Aides sociales en France : indicateurs RSA et limites

## Objectif et statut

Ce document décrit la faisabilité, l'implémentation et les limites des
indicateurs sur le revenu de solidarité active (RSA) dans le dashboard France.
Quatre familles de mesures sont **implémentées** : le nombre de personnes
couvertes, la part de la population couverte, les profils des adultes
bénéficiaires et trois indicateurs de trajectoire/persistance. Les sources
DREES sont
archivées en Bronze lors de la récupération, normalisées en Silver et Gold,
contrôlées avant publication et affichées dans l'onglet **Niveau de vie**, rubrique **Aides sociales (RSA)**.

La part de la population couverte est calculée avec la série BDM Insee auditée,
en alignant le stock RSA au 31 décembre sur la population au 1er janvier suivant.
Une source DREES structurée fournit désormais trois indicateurs de trajectoire
proches de la durée, publiés avec leurs fenêtres et populations exactes. Ils ne
sont pas présentés comme une durée moyenne complète et continue au RSA. Aucune
raison d'entrée n'est reconstruite.

Dernier contrôle : **22 octobre 2026**.

L'implémentation répond aux questions publiques avec les termes statistiques
exacts. Elle ne confond pas allocataires, bénéficiaires
adultes, personnes couvertes, personnes soumises aux droits et devoirs,
personnes orientées et personnes ayant un contrat d'engagement réciproque
(CER).

## Décision de faisabilité

| Demande initiale | Faisabilité | Décision pour le plan |
| --- | --- | --- |
| Pourcentage de la population au RSA | **Implémenté** | Publier la **part de la population couverte par le RSA au 31 décembre** : personnes couvertes divisées par la population résidente au 1er janvier suivant, sur le même champ France. |
| Durée moyenne passée au RSA | **Approchée par trois indicateurs implémentés, mais pas mesurable exactement** | Publier séparément les mesures ENIACRAMS : nombre moyen de fins d'année avec un minimum social sur les dix années précédentes, ancienneté continue en fin d'année plafonnée à dix ans, et taux annuel de sortie du RSA. Ne jamais les libeller « durée moyenne au RSA ». |
| Répartition du RSA « par raison » | **Notion non identifiée dans les données administratives contrôlées** | Remplacer cette formulation par **profil des bénéficiaires du RSA**. L'incrément actuel publie le sexe et la configuration familiale ; les orientations et actions de CER appartiennent à une vue distincte sur l'accompagnement et ne décrivent pas les raisons d'entrée au RSA. |
| Nationalité des bénéficiaires du RSA | **Non disponible dans les sources publiques nationales contrôlées** | Ne pas déduire la nationalité du pays de naissance, du statut d'immigré ou d'un titre de séjour. L'enquête BMS 2018 permet seulement un éventuel profil ponctuel distinct par **lieu de naissance**. |

## Définitions à conserver

Les fichiers DREES distinguent trois populations qui répondent à des questions
différentes :

- **allocataires** : personnes au nom desquelles la prestation est versée ;
- **adultes bénéficiaires** : allocataires et conjoints ;
- **personnes couvertes** : allocataires, conjoints et personnes à charge.

Le KPI répondant le mieux à « combien de pour cent de la population est au
RSA ? » est donc :

```text
part de la population couverte par le RSA (%)
  = personnes couvertes par le RSA au 31 décembre
    / population résidente du même territoire et du même millésime
    × 100
```

Cette part mesure la population couverte par un foyer allocataire. Elle n'est
ni la part d'allocataires, ni la part d'adultes bénéficiaires, ni un taux de
pauvreté. L'interface et le CSV affichent le numérateur, le dénominateur, la
date de stock et le champ géographique.

## Sources officielles contrôlées

### Effectifs et profils RSA

La source principale est le catalogue DREES
[Minima sociaux, RSA et prime d'activité](https://data.drees.solidarites-sante.gouv.fr/explore/dataset/336_minima-sociaux-rsa-et-prime-d-activite/)
et son
[API de métadonnées](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/336_minima-sociaux-rsa-et-prime-d-activite).
Le jeu annonce une mise à jour annuelle et une diffusion sous **Licence Ouverte
v2.0 (Etalab)**. Le catalogue Opendatasoft ne contient pas de lignes : les
données sont distribuées dans des pièces jointes XLSX.

Pièces jointes retenues et intégrées :

- [données nationales RSA et prime d'activité](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/336_minima-sociaux-rsa-et-prime-d-activite/attachments/rsa_et_prime_d_activite_donnees_nationales_xlsx) ;
- [données par sexe et configuration familiale](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/336_minima-sociaux-rsa-et-prime-d-activite/attachments/rsa_et_prime_d_activite_donnees_par_sexe_et_configuration_familiale_xlsx).

Les données départementales ne sont pas intégrées dans cet incrément national.
Les classeurs retenus ne sont pas versionnés dans Git : la commande de
récupération les archive sous `data/bronze/` avec URL, date, millésime, licence,
taille et empreinte
SHA-256. Le classeur national contrôlé va jusqu'à 2024. Le pipeline publie le
bloc France des personnes couvertes ; il ne substitue pas les nombres
d'allocataires ou d'adultes bénéficiaires. Le classeur de profils fournit les
effectifs et pourcentages des adultes bénéficiaires par sexe et configuration
familiale.

### Nationalité et lieu de naissance

Les catalogues officiels data.gouv.fr, DREES et Data.Caf ont été recherchés pour
une ventilation nationale du RSA par nationalité. Les jeux RSA structurés
contrôlés proposent notamment le type de RSA, l'âge, le sexe, la configuration
familiale, les montants et la géographie, mais aucune variable de nationalité.
Le panel ENIACRAMS n'en contient pas non plus. Aucune série publique annuelle
nationale RSA par nationalité n'a donc été identifiée.

L'enquête DREES
[Bénéficiaires de minima sociaux (BMS) 2018 — conditions de vie](https://data.drees.solidarites-sante.gouv.fr/explore/dataset/les-conditions-de-vie-des-beneficiaires-de-minima-sociaux-enquete-bms-2018/)
fournit une information voisine mais sémantiquement différente : le **lieu de
naissance de l'enquêté**. Son classeur officiel est diffusé sous Licence Ouverte
v2.0. Le champ couvre les bénéficiaires au 31 décembre 2017 résidant en France
hors Mayotte. Pour le RSA, les bénéficiaires sont les allocataires et leurs
éventuels conjoints.

Parmi les répondants RSA à cette variable, les résultats pondérés sont :

- nés en France : **73,9 %**, soit environ **1 520 400** bénéficiaires ;
- nés à l'étranger : **26,1 %**, soit environ **536 800** bénéficiaires ;
- total répondant à la variable : environ **2 057 200** bénéficiaires.

Il s'agit d'une enquête ponctuelle, et non d'une série administrative annuelle.
Le dénominateur varie selon la variable en fonction des non-réponses. Ces valeurs
ne renseignent pas la nationalité actuelle : une personne née à l'étranger peut
être française et une personne née en France peut être étrangère. Elles ne
renseignent pas davantage le statut d'immigré au sens de l'Insee ni le type de
titre de séjour. Un éventuel futur affichage devra donc être nommé
« lieu de naissance — enquête BMS 2018 », rester séparé des KPI annuels et ne
jamais être présenté comme une répartition par nationalité ou origine.

### Orientation et accompagnement

La source DREES
[Orientation et accompagnement des bénéficiaires du RSA](https://data.drees.solidarites-sante.gouv.fr/explore/dataset/3035_orientation-et-accompagnement-des-beneficiaires-du-rsa/)
et son
[API de métadonnées](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/3035_orientation-et-accompagnement-des-beneficiaires-du-rsa)
sont également diffusées sous Licence Ouverte v2.0. La pièce jointe
[OARSA — principaux indicateurs 2015–2024](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/3035_orientation-et-accompagnement-des-beneficiaires-du-rsa/attachments/oarsa_principaux_indicateurs_de_2015_a_2024_actualisation_2024_xlsx)
documente notamment l'ancienneté, l'orientation et les CER.

Les séries longues contrôlées par classe d'ancienneté portent surtout sur le
**taux d'orientation au sein de chaque classe** — moins de six mois, six mois à
moins d'un an, et un an ou plus. Elles ne donnent pas la distribution de tous
les bénéficiaires entre ces classes et ne permettent donc pas de calculer une
durée moyenne nationale.

OARSA précise aussi que l'ancienneté d'une personne est celle de l'allocataire
du foyer, qu'elle peut dépasser l'ancienneté réelle de cette personne et qu'en
cas d'allers-retours elle est mesurée depuis l'entrée la plus récente. Le délai
moyen entre l'entrée au RSA et la primo-orientation, disponible dans le tableau
A1, mesure le fonctionnement de l'orientation ; ce n'est pas une durée passée
au RSA.

La source DREES
[Trajectoires des bénéficiaires de minima sociaux](https://data.drees.solidarites-sante.gouv.fr/explore/dataset/trajectoires-des-beneficiaires-de-minima-sociaux/)
et son [API](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/trajectoires-des-beneficiaires-de-minima-sociaux)
remplacent l'ancienne piste limitée aux tableaux du panorama. Le jeu est diffusé
sous Licence Ouverte v2.0, mis à jour annuellement, couvre 2007–2024 et contient
4 576 observations structurées issues du panel ENIACRAMS.

L'observation est annuelle, au 31 décembre. Pour le RSA, les bénéficiaires sont
les allocataires administratifs et leurs éventuels conjoints. Les trajectoires
sur dix ans concernent les bénéficiaires âgés de 35 à 64 ans et utilisent
l'échantillon historique du panel. La prestation `RSA` recouvre le RMI, l'API ou
le RSA selon l'année. Le pipeline retient exclusivement la maturité marquée
comme étant à privilégier et les valeurs au statut `Diffusée`.

Trois mesures répondent au besoin sans fabriquer une durée :

- `traj05`, moyenne du nombre de 31 décembre avec au moins un minimum social au
  cours des dix années précédentes : **6,16 sur 10** pour les bénéficiaires du
  RSA de 35–64 ans fin 2024 ;
- `traj06`, ancienneté continue immédiatement antérieure dans les minima sociaux,
  observée aux fins d'année et plafonnée à dix ans : **4,66 ans** fin 2024 ;
- `sor02`, taux de sortie du RSA entre deux fins d'année : **28,38 %** pour les
  bénéficiaires de 17 ans et plus entre fin 2023 et fin 2024. `sor01` mesure au
  contraire la sortie de tous les minima sociaux.

Ces mesures ne suivent ni tous les mois ni un épisode complet depuis son entrée
jusqu'à sa sortie. `traj05` et `traj06` peuvent inclure un autre minimum social
que le RSA au cours de la fenêtre. Leur âge, fenêtre, date d'observation et
population conditionnelle apparaissent dans le dashboard et l'export.

### Population totale

Un candidat officiel a été identifié : le tableau Insee
[Population par sexe et groupe d'âges — données annuelles 2026](https://www.insee.fr/fr/statistiques/2381474)
publie un effectif total pour le champ « France », au 1er janvier, à partir des
recensements et estimations de population. Sa date est naturellement adjacente
au stock RSA DREES au 31 décembre : le dénominateur du stock de fin d'année `N`
pourrait donc être la population au 1er janvier `N+1`, sans interpolation ni
inversion de pourcentages arrondis. La page consultée fournit notamment un total
au 1er janvier 2026, provisoire et arrêté à fin 2025 ; elle ne suffit pas, à elle
seule, à établir toute la série historique 2017–2024.

Le champ historique est mieux documenté par le [bilan démographique 2019 de
l'Insee](https://www.insee.fr/fr/statistiques/series/001641607) : il
indique que Mayotte est incluse dans le champ « France » à partir de 2014, tandis
que Saint-Martin et Saint-Barthélemy sont exclues de toutes les années diffusées
depuis leur changement de statut en 2007. Ce périmètre rend le candidat
territorialement plausible pour 2018–2025, mais la correspondance exacte avec le
bloc France DREES doit encore être confirmée à partir des notes des classeurs
RSA.

La série BDM Insee `001641607` a finalement été retenue. Un même instantané SDMX,
mis à jour le 28 novembre 2025, fournit les populations au début de chaque mois
et contient tous les 1ers janvier 2018–2025. Son titre précise « France (inclus
Mayotte à partir de 2014) » ; les observations sont définitives jusqu'en 2022 et
provisoires de 2023 à 2025. Le pipeline archive le XML complet avec son empreinte,
vérifie l'identifiant, la fréquence, le territoire, l'unité et les huit mois de
janvier requis, puis convertit une seule fois les milliers en personnes.

Les classeurs DREES officiels ont également été contrôlés directement. Le bloc
sélectionné porte sur la France, indique le démarrage du RSA dans les DOM en 2011
et repère sa mise en place à Mayotte en 2012. Les années publiées 2017–2024 sont
donc postérieures à ces deux extensions. Cette concordance permet la jointure
explicite du stock au 31 décembre `N` avec la population au 1er janvier `N+1`.

Le choix entre France métropolitaine et France entière doit rester explicite.
Les DROM et Mayotte ne doivent pas être ajoutés ou retirés implicitement. Si
l'inclusion territoriale, le millésime ou le statut d'une observation n'est pas
établi, le taux de cette année doit rester manquant ; aucun dénominateur voisin
ni aucune interpolation ne sera utilisé.

## KPI suivis

### Premier incrément

| ID | Libellé | Mesure | Statut |
| --- | --- | --- | --- |
| `rsa_covered_population_count` | Population couverte par le RSA au 31 décembre | Nombre de personnes couvertes | **Implémenté**, France, 2017–2024 |
| `rsa_covered_population_share` | Part de la population couverte par le RSA au 31 décembre | Stock DREES au 31 décembre N / population Insee au 1er janvier N+1 | **Implémenté**, France, 2017–2024 |
| `rsa_recipient_profile_share` | Profil des adultes bénéficiaires du RSA | Pourcentage par sexe ou sexe et configuration familiale, avec effectif et dénominateur | **Implémenté**, France, 2017–2024 |
| `rsa_minima_presence_years_10y_mean` | Présence passée dans les minima sociaux | Nombre moyen de fins d'année avec un minimum social sur les dix années précédentes | **Implémenté**, bénéficiaires RSA de 35–64 ans, 2016–2024 |
| `rsa_minima_continuous_seniority_10y_mean` | Ancienneté continue récente dans les minima sociaux | Nombre moyen de fins d'année immédiatement antérieures consécutives, plafonné à dix | **Implémenté**, bénéficiaires RSA de 35–64 ans, 2016–2024 |
| `rsa_exit_share_1y` | Sortie annuelle du RSA | Part des bénéficiaires RSA absents du dispositif au 31 décembre suivant | **Implémenté**, 17 ans et plus, 2018–2024 |

L'affichage sépare les deux dimensions de profil et précise que leur
dénominateur porte sur les adultes bénéficiaires — allocataires et conjoints —,
pas sur toutes les personnes couvertes. Une catégorie n'est publiée que si les
effectifs, pourcentages, sous-totaux et distributions complètes passent les
contrôles du fichier source.

### Indicateurs séparés ou différés

- **Délai jusqu'à la primo-orientation** : candidat pour une vue
  « accompagnement », avec son unité en jours et son champ OARSA ; jamais sous
  le libellé de durée au RSA.
- **Type d'organisme d'orientation** : France Travail, autre organisme du
  service public de l'emploi, conseil départemental ou organisme hors service
  public de l'emploi ; il ne s'agit pas d'un motif d'entrée au RSA.
- **Actions inscrites dans les CER** : formation et compétences, recherche
  d'emploi, lien social, logement, soins ou famille et parentalité. Ces actions
  concernent uniquement le sous-ensemble documenté par OARSA — personnes
  soumises aux droits et devoirs, orientées hors France Travail et ayant un CER.
  Elles peuvent ne pas être exclusives et ne constituent pas une répartition de
  tous les bénéficiaires.
- **Trajectoires complémentaires** : les distributions et allers-retours de
  `traj07` restent un complément possible après les trois KPI prioritaires déjà
  publiés.
- **Lieu de naissance — enquête BMS 2018** : profil ponctuel candidat, avec
  73,9 % de bénéficiaires RSA nés en France et 26,1 % nés à l'étranger parmi les
  répondants à cette variable. À publier uniquement dans un bloc d'enquête
  distinct si ce type de millésime historique est retenu.
- **Nationalité des bénéficiaires du RSA** : aucune série publique nationale
  adaptée n'a été trouvée. Le lieu de naissance, le statut d'immigré et le titre
  de séjour ne seront pas utilisés comme substituts.
- **Durée moyenne complète au RSA** et **motif d'entrée au RSA** : non
  disponibles dans les agrégats publics contrôlés ; aucune valeur ne sera
  estimée ou inventée.

## Ruptures et limites de comparabilité

- Avant 2016, les publications distinguent notamment RSA socle et RSA activité ;
  le RSA activité a été remplacé par la prime d'activité en 2016. Cette réforme
  interdit de relier automatiquement les catégories avant et après 2016.
- Une rupture de production CNAF est signalée autour de 2016–2017. Le pipeline
  publie uniquement la série homogène 2017–2024 issue du nouveau système de
  production.
- Les feuilles contiennent plusieurs blocs géographiques et des notes de
  rupture. Un parseur ne doit pas sélectionner une colonne uniquement par sa
  position.
- Une valeur manifestement incohérente a été observée dans une ancienne cellule
  « dont majoré ». L'ingestion doit contrôler les ordres de grandeur et les
  relations entre total et sous-catégories au lieu de faire confiance à chaque
  cellule.
- OARSA signale des variations de champ entre vagues et recommande un tableau à
  champ constant pour certaines évolutions. Le tableau A1 ne doit pas être
  transformé naïvement en série comparable.
- Les marqueurs `ND`, `NC` et `/` sont des valeurs manquantes, jamais des zéros.

## Plan technique mis à jour

### Étape 0 — contrat statistique verrouillé pour les mesures publiées

1. Utiliser le bloc **France** commun aux deux classeurs DREES.
2. Conserver les concepts, unités, dates de stock, catégories et ruptures des
   classeurs.
3. Publier uniquement 2017–2024 après la rupture de production CNAF de 2016.
4. Identifier encore la série Insee de population totale compatible avant tout
   calcul de part de population.

### Étape 1 — sources DREES archivées

1. Le registre contient le classeur national et celui des profils.
2. La récupération HTTPS archive les fichiers bruts inchangés avec URL, date de
   récupération, millésime, licence, taille et empreinte SHA-256.
3. La validation refuse les réponses HTML, les classeurs illisibles et les
   pièces jointes dont le titre, la structure ou les totaux attendus ont changé.
4. Le pipeline conserve les notes et libellés nécessaires à l'interprétation et
   n'ingère pas l'export vide du catalogue comme des observations.

### Étape 2 — dénominateur Insee audité et standardisé

1. La série BDM `001641607` est archivée comme XML SDMX avec URL, date de
   récupération, millésime, licence, taille et empreinte SHA-256.
2. Le stock RSA du 31 décembre `N` est joint exclusivement à l'observation Insee
   de janvier `N+1` ; une période manquante ou dupliquée fait échouer la série.
3. Le pipeline conserve le statut définitif ou provisoire de chaque dénominateur
   et sa traçabilité séparée de celle du numérateur DREES.
4. Les unités, le champ France, l'inclusion de Mayotte et les huit dates attendues
   sont validés avant archivage et avant publication.

### Étape 3 — effectif et taux de couverture implémentés

1. Le parseur sélectionne les libellés, le territoire, le concept et l'année,
   jamais seulement un numéro de feuille ou une position de colonne.
2. `rsa_covered_population_count` est publié sans changer son concept.
3. `rsa_covered_population_share` rapporte chaque stock au dénominateur du
   1er janvier suivant sans interpolation.
4. Silver, Gold et les exports conservent séparément les provenances, millésimes,
   dates, statuts et valeurs du numérateur DREES et du dénominateur Insee.

### Étape 4 — profils implémentés

1. Les effectifs sont extraits par sexe et par sexe et configuration familiale.
2. Les parts publiées sont contrôlées contre les effectifs et le dénominateur
   avec la tolérance d'arrondi documentée.
3. Les dimensions et leurs dénominateurs restent séparés ; les catégories qui se
   chevauchent ne sont pas additionnées.
4. `rsa_recipient_profile_share` est exposé uniquement pour les distributions
   dont la somme, les catégories et le champ sont complets.

### Étape 5 — trajectoires ENIACRAMS implémentées

1. Le CSV DREES est archivé inchangé avec URL, date, licence, taille et SHA-256.
2. Le schéma, les séries retenues, les unités, le statut de diffusion et la
   maturité à privilégier sont validés avant archivage et publication.
3. Le pipeline publie `rsa_minima_presence_years_10y_mean` (`traj05`),
   `rsa_minima_continuous_seniority_10y_mean` (`traj06`) et
   `rsa_exit_share_1y` (`sor02`) avec leurs âges et fenêtres exacts.
4. Le dashboard présente les deux moyennes comme des observations aux fins
   d'année parmi les bénéficiaires RSA de 35–64 ans, jamais comme une durée
   mensuelle ou une durée continue au RSA.
5. Le taux de sortie est affiché comme une transition entre deux 31 décembre et
   non comme la probabilité de sortie d'un épisode.
6. Garder OARSA dans une vue distincte sur l'accompagnement ; son délai de
   primo-orientation ne mesure pas une durée au RSA.

### Étape 6 — interface et exports implémentés pour les mesures disponibles

1. La section France « Aides sociales — RSA » reste hors comparaison
   internationale.
2. La date de stock, la population mesurée et les limites sont affichées près
   des graphiques.
3. Le profil affiche le pourcentage et conserve son effectif et son dénominateur.
4. Le CSV inclut notamment dimension de profil, date de référence, licence,
   effectif, dénominateur, âge, fenêtre, série source et maturité.
5. Les préparations strictes exigent les deux classeurs, le CSV ENIACRAMS et la
   série Insee; elles conservent la publication Gold précédente si une archive
   manque ou est invalide.

## Contrôles qualité

- avant de publier la part, vérifier que les personnes couvertes sont
  inférieures ou égales à la population totale compatible et que le taux reste
  entre 0 et 100 % ;
- vérifier la cohérence du total national de personnes couvertes avec ses
  sous-totaux RSA seul et RSA avec prime d'activité ;
- comparer les pourcentages publiés aux effectifs et au dénominateur, avec une
  tolérance d'arrondi documentée ;
- détecter la réforme et les ruptures autour de 2016–2017 et interdire une ligne
  continue non documentée à travers elles ;
- échouer si un libellé, une année, un territoire, un type de population ou une
  colonne attendue change ;
- rejeter les doublons territoire–année–concept et les valeurs négatives ;
- traiter les valeurs manquantes comme manquantes, sans zéro ni interpolation ;
- tester des classeurs fixtures où les feuilles et colonnes changent de position
  mais gardent leurs libellés, ainsi que des fixtures avec sous-totaux
  incohérents ;
- pour OARSA, conserver le champ et le dénominateur de chaque tableau et traiter
  `ND`, `NC` et `/` comme manquants ;
- interdire explicitement de mapper le délai de primo-orientation sur un
  indicateur de durée au RSA ;
- pour ENIACRAMS, exiger les années, âges, séries, maturités, unités et fenêtres
  exacts; borner les moyennes à 10 et le taux de sortie à 100 %.

## Critères de publication et reste à faire

Le dénombrement, les profils et les trajectoires satisfont les critères actuels :

1. les deux classeurs et le CSV DREES sont archivés avec provenance et licence ;
2. les séries utilisent le champ France et les stocks au 31 décembre ;
3. les effectifs et profils commencent en 2017 après la rupture de production
   CNAF; les trajectoires suivent leurs contrats séparés à partir de 2016 ou 2018 ;
4. les contrôles de total, sous-total, pourcentage et distribution complète
   passent sur toutes les années publiées ;
5. l'interface et l'export distinguent personnes couvertes et adultes
   bénéficiaires et conservent le dénominateur des profils ;
6. les trois KPI ENIACRAMS conservent série source, maturité, âge et fenêtre ;
7. aucune durée moyenne complète ni raison d'entrée n'est dérivée des données
   d'orientation ou de CER.

`rsa_covered_population_share` est publié pour 2017–2024 après validation du
territoire, des dates, des unités, du millésime et de l'arithmétique
numérateur–dénominateur. Les trois KPI ENIACRAMS ci-dessus sont publiés pour
2016–2024 (`traj05`, `traj06`) et 2018–2024 (`sor02`). Une durée complète
d'épisode au RSA et une causalité d'entrée restent hors périmètre faute de source
agrégée adaptée.
