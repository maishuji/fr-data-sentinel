# Nationalité des enfants scolarisés aux âges du primaire et du collège

## Objectif et statut

Ce document évalue et décrit l'intégration des indicateurs sur les enfants de
nationalité étrangère scolarisés en France. Le recensement ne renseigne pas le
niveau scolaire fréquenté : les mesures publiées sont donc des proxies d'âge et
non des décomptes directs d'élèves inscrits dans un niveau.

Les groupes proposés sont :

- **Âge du primaire (6–10 ans)** ;
- **Âge du collège (11–14 ans)**.

Ils ne doivent pas être renommés « part des élèves étrangers du primaire » ou
« part des élèves étrangers du collège ». Les données DEPP/RERS ne fournissent
pas le croisement public de nationalité et de niveau requis pour ces intitulés.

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

Le fichier ne fournit ni niveau d'enseignement ni nationalité détaillée. Les tranches 6–10 et 11–14 ans sont des groupes d'âge approchant respectivement
le primaire et le collège. Elles incluent potentiellement des enfants scolarisés
à un autre niveau et omettent les élèves du niveau correspondant qui ont avancé
ou redoublé.

## Décision de faisabilité

| Besoin | Décision | Limite principale |
| --- | --- | --- |
| Part nationale d'enfants scolarisés de nationalité étrangère âgés de 6–10 ans | Faisable comme proxy | Pas le niveau primaire effectivement observé |
| Part nationale d'enfants scolarisés de nationalité étrangère âgés de 11–14 ans | Faisable comme proxy | Pas le niveau collège effectivement observé |
| Ventilation régionale | Faisable | Région de résidence, pas région de l'établissement |
| Ventilation départementale | Différée | Contrôles de précision et de confidentialité à mener avant publication |
| Ventilation par grande région du monde | Non faisable avec cette source | `INATC` distingue seulement Français et étranger |
| Ventilation par pays de nationalité | Non faisable avec cette source | Aucun pays de nationalité dans le fichier public contrôlé |
| Résultat par école | Non faisable et non prévu | Aucun identifiant d'école ; granularité inadaptée |
| Mesure de l'origine familiale ou migratoire | Hors périmètre | Concept différent de la nationalité actuelle |

Une ventilation territoriale ne sera publiée que si les contrôles de pondération,
de couverture et de précision permettent une interprétation robuste. Une valeur
indisponible ne sera pas estimée à partir d'une autre variable.

## Définition et calcul proposés

Populations de référence : personnes âgées de 6 à 10 ans ou de 11 à 14 ans
révolus, déclarées inscrites dans un établissement d'enseignement au recensement
2021. Le premier groupe est un proxy de l'âge du primaire, le second de l'âge du
collège.

Pour la France entière ou chaque territoire de résidence, appliquer séparément
aux tranches 6–10 ans (proxy primaire) et 11–14 ans (proxy collège) :

```text
100 × somme(IPONDI pour ETUD = Oui, âge dans la tranche et INATC = Étranger)
    / somme(IPONDI pour ETUD = Oui et âge dans la tranche)
```

Le numérateur pondéré, le dénominateur pondéré, le millésime, la géographie et la
méthode doivent être conservés avec le pourcentage. Les codes exacts des modalités
doivent être lus depuis le dictionnaire archivé et testés ; ils ne doivent pas
être déduits de leur libellé lors de chaque exécution.

## Implémentation et prochaine étape

Les étapes suivantes sont réalisées :

1. Le fichier Parquet est enregistré dans le registre des sources avec l'URL,
   l'éditeur, le millésime et la provenance de récupération/empreinte dans le
   manifeste Bronze local.
2. Le lecteur Parquet ne projette que `INATC`, `ETUD`, `AGEREV`, `IPONDI` et
   `REGION`. Les lignes individuelles ne sont pas écrites dans Silver/Gold ni
   ajoutées au dépôt.
3. Les types, modalités `INATC`/`ETUD` et poids non négatifs sont vérifiés.
4. Silver/Gold contiennent les seuls agrégats pondérés France et régionaux pour
   les deux tranches d'âge.
5. Des tests synthétiques vérifient les poids, filtres, modalités et colonnes
   projetées. Sur le fichier RP 2021 contrôlé, les 17 totaux régionaux se
   réconcilient avec les totaux France pour les numérateurs et dénominateurs.
6. Deux contrats machine-readable distincts documentent la formule, le champ et
   la limite de proxy d'âge.
7. La rubrique **Nationalité des enfants scolarisés** (onglet **Population**) présente les comparaisons régionales et l'export CSV
   contient les agrégats pondérés, la source et les notes de définition.

La ventilation par département reste différée jusqu'à validation de sa précision
et de règles de confidentialité. Les taux du RP 2021 forment un instantané, pas
une série temporelle annuelle.

## Résultats calculés sur le fichier RP 2021

Le fichier officiel a été téléchargé dans Bronze local puis traité en projetant
les seules colonnes nécessaires. Résultats France obtenus :

| Groupe d'âge (proxy) | Part pondérée de nationalité étrangère | Numérateur pondéré | Dénominateur pondéré |
| --- | ---: | ---: | ---: |
| Primaire, 6–10 ans | 7,93 % | 317 026 | 3 995 975 |
| Collège, 11–14 ans | 5,90 % | 195 458 | 3 310 255 |

Les 17 agrégats régionaux de chaque tranche se réconcilient avec le total France
pour les numérateurs et dénominateurs. Ces valeurs sont des calculs produits par
le pipeline de ce dépôt, pas des taux d'élèves par niveau publiés par la DEPP.
Une confrontation indépendante à un tableau Insee compatible reste à faire.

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

- archiver le dictionnaire de modalités et compléter la vérification des
  modalités ; le fichier contient 17 codes de région et aucun code 06 : le total
  « France » exclut donc Mayotte ;
- confronter le calcul aux tableaux Insee publiés sur des populations compatibles
  pour apporter un contrôle externe du filtre et de la pondération ;
- définir les règles de masquage ou de non-publication avant toute ventilation
  départementale ;
- évaluer les millésimes suivants sans mélanger des géographies ou méthodes
  incompatibles.

Aucune ventilation par pays ou région du monde ne sera ajoutée tant qu'une source
officielle fournissant directement cette information pour le même périmètre
scolaire n'aura pas été identifiée et auditée. Les taux produits à partir du RP
2021 forment un instantané, pas une série temporelle annuelle.
