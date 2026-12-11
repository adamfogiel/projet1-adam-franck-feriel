# Rapport d’audit Lot A
## Préparation et qualité des données RappelConso V2

**Projet :** Projet 1 DIA2 RappelConso V2  
**Responsable Lot A :** Franck (S47)  
**Équipe :** Adam — Lot C / pilotage ; Feriel — Lot B / analyse  
**Date du téléchargement audité :** 10 décembre 2026  
**Statut :** Rapport d’audit des données préparées

---

# 1. Synthèse exécutive

Le Lot A porte sur la préparation, le nettoyage et le contrôle de qualité des données issues de RappelConso V2, afin de fournir un jeu de données exploitable pour les analyses statistiques et la réalisation du tableau de bord.

Les données brutes comprennent deux fichiers Parquet : un fichier de fiches de rappel et un fichier de produits associés. Le traitement applique un périmètre temporel à partir de 2021, contrôle les identifiants, traite les dates et consolide les informations produits.

À l’issue du traitement, le jeu préparé contient **19 214 fiches**, dont **17 249 fiches complètes** et **1 965 fiches incomplètes**.

Les principaux points de vigilance identifiés concernent :
- l’absence de produit associé pour certaines fiches ;
- la relation un-à-plusieurs entre fiches et produits ;
- les dates de fin de commercialisation manquantes ;
- les délais hors domaine neutralisés ;
- les informations métier absentes dans certaines fiches ;
- les valeurs conventionnelles de marques assimilées à des valeurs manquantes.

Ces constats sont documentés dans le journal des anomalies `docs/anomalies.md`.

---

# 2. Objectifs du Lot A

Les objectifs du Lot A sont les suivants :

- charger les données brutes issues de la source RappelConso V2 ;
- définir un périmètre temporel cohérent ;
- contrôler la qualité et l’intégrité des identifiants ;
- traiter les données manquantes et les incohérences temporelles ;
- préparer un jeu de données consolidé pour les analyses ;
- documenter les transformations et les limites ;
- garantir la traçabilité et la reproductibilité du traitement.

Le Lot A constitue la base technique sur laquelle reposent les analyses statistiques du Lot B et le tableau de bord du Lot C.

---

# 3. Sources et périmètre des données

## 3.1 Sources utilisées

Deux fichiers Parquet sont utilisés :

| Fichier | Description |
|---|---|
| `rappelconso_fiches.parquet` | Informations générales sur les fiches de rappel |
| `rappelconso_produits.parquet` | Informations sur les produits associés aux rappels |

Les fichiers proviennent de la source publique RappelConso V2.

Les manifestes présents dans `data/raw` documentent notamment les sources, les producteurs, la licence, la date de téléchargement et le volume annoncé.

## 3.2 Volumes bruts

| Indicateur | Valeur |
|---|---:|
| Nombre de fiches brutes | 19 452 |
| Nombre de produits bruts | 19 215 |
| Nombre de fiches distinctes dans le fichier brut | 19 452 |

Ces volumes correspondent au téléchargement du 10 décembre 2026. La source étant actualisée régulièrement, les volumes peuvent évoluer.

## 3.3 Périmètre temporel

Le traitement retient les fiches à partir de l’année 2021.

Les fiches antérieures à 2021 sont exclues du jeu préparé.

| Indicateur | Valeur |
|---|---:|
| Fiches antérieures à 2021 écartées | 238 |
| Fiches préparées après filtrage | 19 214 |

Ce choix définit le périmètre temporel de l’analyse. Les résultats produits à partir du jeu préparé ne représentent donc pas l’ensemble de l’historique RappelConso.

---

# 4. Méthodologie de préparation

Le traitement est réalisé par le script `src/cleaning.py`.

Les principales étapes sont les suivantes :

1. Chargement des deux fichiers Parquet.
2. Contrôle de l’unicité des identifiants de fiches.
3. Conversion et contrôle des dates.
4. Calcul du délai entre la date de publication et la date de fin de commercialisation.
5. Neutralisation des délais hors domaine.
6. Normalisation des marques et assimilation des valeurs conventionnelles à des valeurs manquantes.
7. Création des indicateurs de complétude des fiches.
8. Consolidation des informations produits au niveau des fiches.
9. Application du filtre temporel à partir de 2021.
10. Production du jeu de données préparé dans `data/processed/rappels.parquet`.

Les transformations sont réalisées de manière reproductible à partir des données brutes et du script de nettoyage.

Le traitement conserve les fiches comme unité de référence pour le dénombrement global des rappels.

---

# 5. Contrôles de qualité et d’intégrité

## 5.1 Unicité des fiches

Le jeu préparé contient 19 214 lignes et 19 214 identifiants `numero_fiche` distincts.

| Contrôle | Résultat |
|---|---:|
| Nombre de lignes préparées | 19 214 |
| Nombre d’identifiants distincts | 19 214 |
| Identifiants manquants ou dupliqués constatés | 0 |

Ce contrôle permet de confirmer que chaque fiche occupe une seule ligne dans le jeu préparé.

## 5.2 Relation entre fiches et produits

La source présente une relation un-à-plusieurs : une fiche de rappel peut concerner plusieurs produits.

Sur le téléchargement actuel :
- 6 449 fiches conservées après filtrage temporel ne disposent d’aucun produit à code-barres associé ;
- 2 131 fiches disposent de plusieurs produits associés ;
- le nombre maximal de produits associés à une fiche est de 88 ;
- aucun produit orphelin n’a été constaté lors du contrôle de consolidation.

Le nombre de fiches sans produit à code-barres est calculé sur le jeu consolidé après filtrage temporel. Il ne doit donc pas être rapporté directement au volume brut de 19 452 fiches.

Le nombre de lignes produits ne doit pas être utilisé directement pour compter les rappels.

Pour les indicateurs portant sur les rappels, l’unité de compte doit être la fiche distincte. Pour les indicateurs portant sur les produits, l’unité de compte doit être le produit.

## 5.3 Données complètes et incomplètes

Le jeu préparé distingue les fiches complètes des fiches incomplètes à l’aide du champ `fiche_complete`.

La règle utilisée dans le script est la suivante : une fiche est considérée comme complète lorsque `numero_version` est différent de `"0"`.

| Statut | Nombre | Part |
|---|---:|---:|
| Fiches complètes | 17 249 | 89,8 % |
| Fiches incomplètes | 1 965 | 10,2 % |
| Total | 19 214 | 100 % |

Les fiches incomplètes ne sont pas supprimées du jeu préparé. Leur statut est conservé afin de permettre une interprétation adaptée aux indicateurs utilisés.

Les champs métier concernés comprennent notamment les modalités de remboursement, d’échange, de réparation, de retour ou de destruction du produit, ainsi que certaines informations sur les zones et la nature juridique du rappel.

La variable `fiche_complete` constitue un indicateur défini par le script ; elle ne représente pas une vérification exhaustive de la complétude de chaque champ métier.

## 5.4 Contrôle des dates

Les dates constituent un point de vigilance important pour l’analyse des délais de rappel.

Les contrôles réalisés sur le téléchargement du 10 décembre 2026 montrent :

| Contrôle | Résultat |
|---|---:|
| Dates de fin de commercialisation absentes | 4 475 |
| Délais hors domaine neutralisés | 871 |
| Délais supérieurs à 3 650 jours conservés | 0 |

Les compteurs de dates absentes et de délais hors domaine sont calculés avant le filtrage temporel. Ils portent donc sur le périmètre des données brutes.

Le délai est calculé à partir de la différence entre la date de publication et la date de fin de commercialisation. Les valeurs hors domaine sont neutralisées par le nettoyage.

Ces observations ne permettent pas, à elles seules, de conclure que toutes les dates concernées sont erronées. Elles doivent être interprétées avec prudence.

Les analyses portant sur les délais doivent être calculées uniquement sur les observations disposant d’un délai valide. Les valeurs manquantes ne doivent pas être interprétées comme des délais nuls.

---

# 6. Anomalies documentées

Les anomalies sont recensées dans le fichier `docs/anomalies.md`.

Les principaux sujets documentés sont :

| Anomalie | Risque | Décision ou vigilance |
|---|---|---|
| Fiches sans produit associé | Sous-estimation des rappels si jointure interne | Conserver les fiches comme référence |
| Relation un-à-plusieurs | Multiplication artificielle des lignes | Définir l’unité de compte par indicateur |
| Champs multivalués | Comptages incorrects avant éclatement | Examiner les séparateurs par colonne |
| Valeur « sans marque » | Classement biaisé des marques | Ne pas l’interpréter comme une marque commerciale |
| Nom de colonne source incorrect | Confusion de lecture | Renommer au nettoyage et tracer la transformation |
| Champs fortement incomplets | Information limitée | Écarter seulement si non nécessaires aux questions retenues |
| Délais hors domaine | Indicateurs temporels incohérents | Neutraliser et documenter |
| Fiches incomplètes | Disponibilité variable des informations métier | Conserver le statut de complétude |
| Valeurs conventionnelles de marque | Biais dans les classements de marques | Assimiler à des valeurs manquantes |

Les anomalies historiques mesurées le 18 novembre 2026 sont conservées comme référence. Les contrôles recalculés le 10 décembre 2026 sont distingués afin de ne pas confondre les versions de la source.

---

# 7. Limites du jeu préparé

Le jeu de données préparé présente plusieurs limites à prendre en compte dans les analyses :

- Le périmètre temporel est limité aux fiches à partir de 2021.
- Certaines fiches ne disposent d’aucun produit à code-barres associé dans le fichier trié.
- Les informations métier ne sont pas renseignées de manière uniforme.
- Les dates de fin de commercialisation sont absentes pour une partie des fiches.
- Les délais de rappel ne sont pas calculables ou valides pour toutes les observations.
- Les champs multivalués nécessitent une attention particulière avant tout comptage.
- Les valeurs conventionnelles de marque sont assimilées à des valeurs manquantes.
- Les volumes peuvent varier lors des téléchargements futurs, car la source est mise à jour quotidiennement.

Ces limites doivent être prises en compte lors de la formulation des conclusions statistiques et de la présentation du tableau de bord.

---

# 8. Recommandations pour les Lots B et C

## 8.1 Pour le Lot B — Analyse statistique

- Utiliser le jeu préparé comme base d’analyse.
- Compter les fiches distinctes pour les indicateurs portant sur les rappels.
- Définir explicitement l’unité de compte pour chaque indicateur.
- Calculer les délais uniquement sur les valeurs valides.
- Distinguer les fiches complètes et incomplètes lorsque les champs métier sont utilisés.
- Ne pas interpréter les valeurs manquantes comme des valeurs nulles.
- Documenter les limites des analyses portant sur les marques et les produits.
- Préciser le périmètre utilisé pour chaque indicateur.

## 8.2 Pour le Lot C — Tableau de bord

- Afficher clairement le périmètre temporel à partir de 2021.
- Préciser l’unité de compte des indicateurs.
- Éviter les dénombrements fondés directement sur les lignes produits.
- Signaler les limites liées aux données manquantes.
- Permettre une lecture compréhensible des indicateurs de délai.
- Présenter les résultats de manière transparente, sans masquer les limites du jeu.

---

# 9. Conclusion

Le Lot A a permis de préparer un jeu de données exploitable pour les analyses statistiques et la réalisation du tableau de bord RappelConso V2.

Le jeu préparé comporte 19 214 fiches, avec une distinction entre fiches complètes et incomplètes. Les contrôles réalisés portent notamment sur l’unicité des identifiants, la relation entre fiches et produits, la complétude des informations métier et la cohérence des délais.

Les principales anomalies et décisions de traitement sont consignées dans le journal dédié. Les limites du jeu doivent être prises en compte par les Lots B et C afin de garantir la fiabilité et la transparence des résultats.

La qualité du jeu préparé repose sur la traçabilité des transformations, la reproductibilité du nettoyage et l’explicitation des limites analytiques.

---

**Documents associés :**
- `src/cleaning.py` — script de préparation des données
- `docs/anomalies.md` — journal des anomalies
- `docs/contrat-de-donnees.md` — contrat de données
- `data/raw/rappelconso_fiches.manifeste.json` — manifeste des fiches
- `data/raw/rappelconso_produits.manifeste.json` — manifeste des produits
- `data/processed/rappels.parquet` — jeu de données préparé