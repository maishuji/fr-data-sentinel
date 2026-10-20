# Aides sociales en France : faisabilité des indicateurs RSA

## Objectif et statut

Ce document évalue l'ajout d'indicateurs sur le revenu de solidarité active
(RSA) au dashboard France. Il décrit des **fonctionnalités planifiées** : aucun
fichier RSA n'est encore archivé dans le dépôt, aucun pipeline ne les prépare et
aucun de ces indicateurs n'est affiché par l'application.

Dernier contrôle : **19 octobre 2026**.

Le premier incrément doit répondre aux questions publiques avec les termes
statistiques exacts. Il ne doit pas confondre allocataires, bénéficiaires
adultes, personnes couvertes, personnes soumises aux droits et devoirs,
personnes orientées et personnes ayant un contrat d'engagement réciproque
(CER).

## Décision de faisabilité

| Demande initiale | Faisabilité | Décision pour le plan |
| --- | --- | --- |
| Pourcentage de la population au RSA | **Faisable sous condition** | Publier la **part de la population couverte par le RSA au 31 décembre** : personnes couvertes divisées par la population résidente du même champ géographique et du même millésime. Une série Insee de population compatible reste à sélectionner et auditer. |
| Durée moyenne passée au RSA | **Non disponible dans les agrégats publics contrôlés** | Ne pas calculer de moyenne à partir de classes d'ancienneté ou d'un délai d'orientation. Préparer séparément des indicateurs officiels de trajectoire ou d'ancienneté lorsque leur champ et leur dénominateur sont disponibles. |
| Répartition du RSA « par raison » | **Notion non identifiée dans les données administratives contrôlées** | Remplacer cette formulation par **profil des bénéficiaires du RSA** : configuration familiale, sexe et type de RSA. Les orientations et actions de CER appartiennent à une vue distincte sur l'accompagnement ; elles ne décrivent pas les raisons d'entrée au RSA. |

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
pauvreté. L'interface et le CSV doivent afficher le numérateur, le dénominateur,
la date de stock et le champ géographique.

## Sources officielles contrôlées

### Effectifs et profils RSA

La source principale est le catalogue DREES
[Minima sociaux, RSA et prime d'activité](https://data.drees.solidarites-sante.gouv.fr/explore/dataset/336_minima-sociaux-rsa-et-prime-d-activite/)
et son
[API de métadonnées](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/336_minima-sociaux-rsa-et-prime-d-activite).
Le jeu annonce une mise à jour annuelle et une diffusion sous **Licence Ouverte
v2.0 (Etalab)**. Le catalogue Opendatasoft ne contient pas de lignes : les
données sont distribuées dans des pièces jointes XLSX.

Pièces jointes retenues comme candidates :

- [données nationales RSA et prime d'activité](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/336_minima-sociaux-rsa-et-prime-d-activite/attachments/rsa_et_prime_d_activite_donnees_nationales_xlsx) ;
- [données par sexe et configuration familiale](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/336_minima-sociaux-rsa-et-prime-d-activite/attachments/rsa_et_prime_d_activite_donnees_par_sexe_et_configuration_familiale_xlsx) ;
- [données départementales](https://data.drees.solidarites-sante.gouv.fr/api/explore/v2.1/catalog/datasets/336_minima-sociaux-rsa-et-prime-d-activite/attachments/rsa_et_prime_d_activite_donnees_departementales_xlsx).

Les classeurs ont été inspectés en mémoire pendant cette étude, mais ils n'ont
pas été archivés dans le dépôt. Le classeur national contrôlé va jusqu'à 2024.
Il fournit notamment les nombres d'allocataires, d'adultes bénéficiaires et de
personnes couvertes, ainsi que des ventilations telles que RSA seul, RSA avec
prime d'activité, RSA majoré et RSA jeune. Le classeur de profils fournit des
effectifs et pourcentages par sexe et configuration familiale.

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

La publication DREES
[Minima sociaux et prestations sociales — édition 2024](https://drees.solidarites-sante.gouv.fr/publications-communique-de-presse/panoramas-de-la-drees/minima-sociaux-et-prestations-sociales)
présente des indicateurs de sortie, de présence continue et d'allers-retours.
Ils constituent de meilleures pistes de trajectoire qu'une moyenne reconstruite,
mais leur champ peut porter sur plusieurs minima sociaux et sur une classe d'âge
précise. Chaque indicateur futur devra conserver ce champ exact au lieu d'être
étiqueté automatiquement « durée au RSA ».

### Population totale

Le dénominateur du taux de couverture doit provenir d'une série annuelle Insee
encore à sélectionner. Elle devra correspondre au même territoire et au même
millésime que le stock RSA. Le projet possède des séries de population utilisées
par certains indicateurs, mais ne possède pas encore de produit standardisé de
population totale dont le contrat a été validé pour ce calcul.

Le choix entre France métropolitaine et France entière doit être explicite. Les
DROM et Mayotte ne doivent pas être ajoutés ou retirés implicitement. Si aucune
population strictement compatible n'est disponible pour une année, le taux doit
rester manquant ; aucun dénominateur voisin ni aucune interpolation ne sera
utilisé.

## KPI proposés

### Premier incrément

| ID proposé | Libellé | Mesure | Statut |
| --- | --- | --- | --- |
| `rsa_covered_population_count` | Population couverte par le RSA au 31 décembre | Nombre de personnes couvertes | Planifié, source DREES identifiée |
| `rsa_covered_population_share` | Part de la population couverte par le RSA au 31 décembre | Pourcentage calculé avec une population Insee compatible | Planifié, bloqué par l'audit du dénominateur |
| `rsa_recipient_profile_share` | Profil des allocataires ou bénéficiaires du RSA | Pourcentage par configuration familiale, sexe ou type de RSA ; population de référence obligatoire | Planifié, dimensions finales à verrouiller |

Le premier affichage de profil doit privilégier les configurations familiales
et les types RSA majoré, non majoré et jeune. Chaque graphique doit préciser si
le dénominateur porte sur les allocataires, les adultes bénéficiaires ou les
personnes couvertes. Une catégorie ne doit pas être publiée si les sous-totaux
ne suivent pas les règles du fichier source.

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
- **Trajectoires** : taux de sortie annuel, présence continue et allers-retours
  pourront être étudiés uniquement avec le champ exact de la publication.
- **Durée moyenne au RSA** et **motif d'entrée au RSA** : non disponibles dans
  les agrégats publics contrôlés ; aucune valeur ne sera estimée ou inventée.

## Ruptures et limites de comparabilité

- Avant 2016, les publications distinguent notamment RSA socle et RSA activité ;
  le RSA activité a été remplacé par la prime d'activité en 2016. Cette réforme
  interdit de relier automatiquement les catégories avant et après 2016.
- Une rupture de production CNAF est signalée autour de 2016–2017. Le premier
  pipeline doit privilégier une série homogène à partir de 2017, sauf si l'audit
  colonne par colonne justifie explicitement un autre point de départ.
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

### Étape 0 — verrouiller le contrat statistique

1. Choisir France métropolitaine ou France entière selon le champ commun
   réellement disponible.
2. Valider les concepts, unités, dates de stock, catégories et ruptures dans les
   notes des classeurs.
3. Fixer le début de série comparable ; 2017 est l'hypothèse prudente, pas une
   décision acquise avant l'audit détaillé.
4. Identifier la série Insee de population totale compatible et documenter ses
   éventuelles valeurs provisoires ou ruptures.

### Étape 1 — archiver les sources DREES

1. Ajouter au registre des sources le classeur national et celui des profils.
2. Télécharger par HTTPS et archiver les fichiers bruts inchangés avec URL,
   date de récupération, millésime, licence, taille et empreinte SHA-256.
3. Refuser les réponses HTML, les classeurs illisibles et les pièces jointes
   dont le titre ou la structure attendue a changé.
4. Conserver les notes et libellés nécessaires à l'interprétation ; ne pas
   ingérer l'export vide du catalogue comme s'il contenait les observations.

### Étape 2 — standardiser le dénominateur Insee

1. Archiver une série annuelle officielle de population totale.
2. Produire une clé géographie–millésime compatible avec le stock au 31 décembre.
3. Conserver la définition territoriale, le statut provisoire et les ruptures.
4. Échouer ou laisser la part manquante quand le dénominateur n'est pas
   strictement compatible.

### Étape 3 — produire les effectifs et le taux de couverture

1. Parser par libellé, territoire, concept et année, jamais seulement par numéro
   de feuille ou position de colonne.
2. Produire `rsa_covered_population_count` sans changer son concept.
3. Joindre le dénominateur compatible et calculer
   `rsa_covered_population_share`.
4. Conserver les numérateur, dénominateur, source, version, notes et identifiant
   de rupture dans Silver, Gold et les exports.

### Étape 4 — produire les profils

1. Extraire les effectifs par configuration familiale, sexe et type de RSA.
2. Recalculer les parts à partir des effectifs lorsque le contrat le prévoit et
   comparer le résultat aux pourcentages publiés.
3. Séparer les dimensions et leurs dénominateurs ; ne pas additionner des
   catégories qui se chevauchent.
4. Exposer `rsa_recipient_profile_share` uniquement pour les ventilations dont
   la somme et le champ ont été validés.

### Étape 5 — étudier les trajectoires et l'accompagnement

1. Traiter OARSA comme une source distincte avec sa population de référence.
2. Privilégier les tableaux à champ constant recommandés par la DREES.
3. Ajouter éventuellement le délai de primo-orientation et les types
   d'orientation dans une vue dédiée.
4. N'ajouter un indicateur d'ancienneté ou de trajectoire que si ses effectifs,
   classes, exclusions et dénominateur sont explicitement disponibles.

### Étape 6 — intégrer l'interface et les exports

1. Créer une section France « Aides sociales — RSA » ; ne pas placer ces séries
   dans la comparaison internationale.
2. Afficher la date de stock, la population mesurée et les limites près de chaque
   graphique.
3. Fournir effectif et part ensemble lorsque cela aide à comprendre le
   dénominateur.
4. Inclure provenance, licence, statut, rupture, numérateur et dénominateur dans
   le CSV.
5. Ne pas publier la nouvelle section dans les préparations strictes tant que
   les sources nécessaires et les contrôles qualité ne sont pas présents.

## Contrôles qualité et tests requis

- vérifier que les personnes couvertes sont inférieures ou égales à la
  population totale compatible et que le taux reste entre 0 et 100 % ;
- vérifier les relations attendues entre total, RSA majoré, RSA non majoré et
  RSA jeune selon les règles exactes du classeur ;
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
  indicateur de durée au RSA.

## Critères de sortie du premier incrément

Le premier incrément est publiable seulement si :

1. les deux classeurs DREES retenus et la série Insee sont archivés avec leur
   provenance et leur licence ;
2. le territoire, le millésime et le concept du numérateur correspondent au
   dénominateur ;
3. les ruptures autour de 2016–2017 sont représentées ou le périmètre les exclut ;
4. les contrôles de total, sous-total et pourcentage passent sur les années
   publiées ;
5. l'interface et l'export nomment « population couverte » et affichent le
   dénominateur ;
6. aucune durée moyenne ni raison d'entrée n'est dérivée des données
   d'orientation ou de CER.

Le résultat attendu est un indicateur national honnête sur la couverture du RSA
et une description documentée des profils. Une mesure de durée ou de causalité
reste hors périmètre tant qu'une source officielle directement adaptée n'a pas
été contrôlée.
