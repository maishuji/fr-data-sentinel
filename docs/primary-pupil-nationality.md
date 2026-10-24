# Nationalité des enfants scolarisés en âge de primaire

## Objectif et statut

Ce document évalue la faisabilité d'indicateurs sur les enfants de nationalité
étrangère scolarisés en France. Il décrit une extension **planifiée**, qui n'est
pas encore intégrée au pipeline ni publiée dans le tableau de bord.

L'indicateur retenu est :

> **Part des enfants scolarisés de 6 à 10 ans de nationalité étrangère**

Il s'agit d'un proxy fondé sur l'âge et le recensement, et non d'un décompte
direct des élèves inscrits dans une école primaire. Il ne doit donc pas être
renommé « part des élèves étrangers du primaire ».

## Distinction statistique indispensable

La nationalité étrangère désigne ici une **nationalité actuelle autre que
française**. Elle ne mesure pas et ne permet pas d'inférer :

- une origine ethnique ou familiale ;
- le pays de naissance de l'enfant ou de ses parents ;
- le statut d'immigré ou de descendant d'immigré ;
- la langue parlée à la maison ;
- le statut d'élève allophone ou l'inscription en UPE2A ;
- une nationalité passée ou une double nationalité comprenant la nationalité
  française.

La distinction entre étranger et immigré suit les
[définitions de l'Insee](https://www.insee.fr/fr/information/2108548). Le tableau
de bord ne doit employer ni noms, ni langues étudiées, ni autres caractéristiques
comme substituts de la nationalité.

## Sources examinées

### RERS et données DEPP

Les index et ressources 2025 et 2026 de *Repères et références statistiques*
(RERS) ont été contrôlés. Les thèmes du premier degré ne proposent pas de tableau
sur la nationalité des élèves. Les occurrences relatives à la nationalité des
étudiants concernent l'enseignement supérieur et ne répondent pas au besoin.

Le jeu ouvert DEPP sur les
[effectifs et le nombre de classes dans les écoles du premier degré](https://data.education.gouv.fr/explore/dataset/fr-en-ecoles-effectifs-nb_classes/)
ne comporte pas non plus de variable de nationalité. Ces sources ne permettent
donc ni le KPI demandé, ni une ventilation par école.

### Recensement de la population Insee

Le fichier détail individus localisés au canton-ou-ville du recensement 2021 est
diffusé sur
[data.gouv.fr](https://www.data.gouv.fr/datasets/recensement-de-la-population-fichiers-detail-individus-localises-au-canton-ou-ville).
La ressource Parquet contrôlée est
[`rp2021-indcvi.parquet`](https://static.data.gouv.fr/resources/recensement-de-la-population-fichiers-detail-individus-localises-au-canton-ou-ville-2020-1/20250211-164757/rp2021-indcvi.parquet),
accompagnée du
[dictionnaire des variables](https://static.data.gouv.fr/resources/recensement-de-la-population-fichiers-detail-individus-localises-au-canton-ou-ville-2020-1/20250211-165315/varmod-indcvi-2021.csv)
et de la
[documentation Insee](https://www.insee.fr/fr/statistiques/8205966).

Les variables nécessaires sont disponibles :

| Variable | Usage prévu |
| --- | --- |
| `INATC` | Nationalité actuelle condensée : Français ou étranger |
| `ETUD` | Inscription dans un établissement d'enseignement |
| `AGEREV` | Âge détaillé en années révolues |
| `IPONDI` | Poids statistique individuel |
| `REGION` | Région de résidence |
| `DEPT` | Département de résidence |

Le fichier ne fournit ni niveau d'enseignement ni nationalité détaillée. L'âge
6–10 ans approche la population d'âge primaire, mais inclut potentiellement des
enfants scolarisés à un autre niveau et ne couvre pas tous les élèves du primaire
ayant avancé ou redoublé.

## Décision de faisabilité

| Besoin | Décision | Limite principale |
| --- | --- | --- |
| Part nationale d'enfants scolarisés de nationalité étrangère | Faisable comme proxy | Population scolarisée âgée de 6 à 10 ans, pas niveau primaire observé |
| Ventilation régionale | Faisable | Région de résidence, pas région de l'établissement |
| Ventilation départementale | Faisable sous réserve des contrôles de précision | Département de résidence, pas département de l'établissement |
| Ventilation par grande région du monde | Non faisable avec cette source | `INATC` distingue seulement Français et étranger |
| Ventilation par pays de nationalité | Non faisable avec cette source | Aucun pays de nationalité dans le fichier public contrôlé |
| Résultat par école | Non faisable et non prévu | Aucun identifiant d'école ; granularité inadaptée |
| Mesure de l'origine familiale ou migratoire | Hors périmètre | Concept différent de la nationalité actuelle |

Une ventilation territoriale ne sera publiée que si les contrôles de pondération,
de couverture et de précision permettent une interprétation robuste. Une valeur
indisponible ne sera pas estimée à partir d'une autre variable.

## Définition et calcul proposés

Population de référence : personnes âgées de 6 à 10 ans révolus, déclarées
inscrites dans un établissement d'enseignement au recensement 2021.

Pour la France entière ou chaque territoire de résidence :

```text
100 × somme(IPONDI pour ETUD = Oui, AGEREV entre 6 et 10 et INATC = Étranger)
    / somme(IPONDI pour ETUD = Oui et AGEREV entre 6 et 10)
```

Le numérateur pondéré, le dénominateur pondéré, le millésime, la géographie et la
méthode doivent être conservés avec le pourcentage. Les codes exacts des modalités
doivent être lus depuis le dictionnaire archivé et testés ; ils ne doivent pas
être déduits de leur libellé lors de chaque exécution.

## Plan technique

1. Enregistrer le fichier Parquet, le dictionnaire et leurs métadonnées comme une
   source Insee versionnée, avec URL, date de récupération et empreinte SHA-256.
2. Lire uniquement `INATC`, `ETUD`, `AGEREV`, `IPONDI`, `REGION` et `DEPT` par
   projection de colonnes ; ne pas copier le fichier individuel dans Git.
3. Valider les types, modalités, poids non négatifs, âges et codes géographiques
   avant tout remplacement Bronze.
4. Produire en Silver uniquement les agrégats pondérés national, régionaux et,
   après contrôle, départementaux.
5. Tester le calcul sur un échantillon synthétique, puis vérifier que les
   agrégats territoriaux se réconcilient avec le total du périmètre publié.
6. Ajouter au catalogue machine-readable un contrat distinct, marqué comme
   proxy d'âge, avec `residence` comme sens de la géographie.
7. Publier le KPI et ses effectifs pondérés d'appui avec la limite méthodologique
   visible à proximité du graphique et dans l'export CSV.

## Protection et présentation

Seuls des agrégats seront conservés en Silver/Gold et exposés dans l'application.
Aucune ligne individuelle du recensement ne sera publiée ou ajoutée au dépôt.
Les petits effectifs et territoires atypiques devront faire l'objet d'un contrôle
avant une éventuelle publication départementale.

La présentation utilisera toujours « de nationalité étrangère ». Elle ne devra
pas transformer une différence territoriale descriptive en explication causale,
ni assimiler la nationalité à l'origine, l'intégration, la langue ou les
performances scolaires.

## Travail restant avant publication

- confirmer la géographie exacte couverte par le millésime et le traitement des
  collectivités ultramarines ;
- archiver et contrôler le dictionnaire de modalités en UTF-8 ;
- calculer les agrégats pondérés et les confronter aux publications Insee
  disponibles pour détecter une erreur de filtre ou de pondération ;
- définir les règles de masquage ou de non-publication territoriale ;
- évaluer les millésimes suivants sans mélanger des géographies ou méthodes
  incompatibles.

Aucune ventilation par pays ou région du monde ne sera ajoutée tant qu'une source
officielle fournissant directement cette information pour le même périmètre
scolaire n'aura pas été identifiée et auditée.
