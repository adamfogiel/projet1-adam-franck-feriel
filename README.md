# Rappels de produits de consommation — État des lieux

## Contexte

**Commanditaire :** association de défense des consommateurs (sujet 5, annexe A du cahier des charges CDC-DIA2-UE01-2026).

**Besoin exprimé :** publier un état des lieux des rappels de produits : quelles familles de produits, quels risques, quelles marques reviennent le plus, et si la situation s’aggrave.

## Questions analytiques

Les questions analytiques sont documentées dans [`docs/questions.md`](docs/questions.md).

Elles portent notamment sur :
- l’évolution des rappels par famille de produits ;
- les risques et motifs récurrents ;
- l’évolution temporelle des rappels ;
- les marques et distributeurs concernés ;
- les délais entre la fin de commercialisation et la publication du rappel.

La formulation définitive des questions et des hypothèses doit être validée dans le cadre du Lot B (EF-01 et EF-05).

## Données

| Élément | Description |
|---|---|
| Source | [data.economie.gouv.fr](https://data.economie.gouv.fr) — plateforme Opendatasoft du ministère de l’Économie |
| Jeux de données | `rappelconso-v2-gtin-espaces` et `rappelconso-v2-gtin-trie` |
| Fichier fiches | `rappelconso_fiches.parquet` — informations générales sur les rappels |
| Fichier produits | `rappelconso_produits.parquet` — informations sur les produits associés |
| Producteurs | DGCCRF, DGAL, DGEC, DGPR |
| Licence | Licence Ouverte Etalab 2.0 |
| Période historique de la source | À partir du 19/01/2018 |
| Périmètre du jeu préparé | Fiches à partir de 2021 |

Les deux jeux n’ont pas le même périmètre : le fichier des produits triés par code-barres ne couvre pas les produits sans GTIN identifiable.

La date de téléchargement et les volumes obtenus sont consignés dans les manifestes de `data/raw/`.

### Volumes du téléchargement audité

Téléchargement du 10 décembre 2026 :

| Indicateur | Volume |
|---|---:|
| Fiches brutes | 19 452 |
| Produits bruts | 19 215 |
| Fiches exclues avant 2021 | 238 |
| Fiches préparées | 19 214 |

Ces volumes sont susceptibles d’évoluer lors des actualisations de la source.

## Dépôt

Dépôt GitHub public :

[https://github.com/adamfogiel/projet1-adam-franck-feriel](https://github.com/adamfogiel/projet1-adam-franck-feriel)

La branche de référence du dépôt est `main`.

## Installation

Prérequis : Python 3.11 ou supérieur, selon la compatibilité des dépendances du projet.

Sous Windows PowerShell :

```powershell
git clone https://github.com/adamfogiel/projet1-adam-franck-feriel.git
cd projet1-adam-franck-feriel

python -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r requirements.txt
```

Si l’activation de l’environnement virtuel est bloquée par PowerShell, il est possible d’utiliser directement l’interpréteur de l’environnement :

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Reproduire le traitement

1. Télécharger les données brutes :

```powershell
python src/download.py
```

2. Exécuter le nettoyage :

```powershell
python src/cleaning.py
```

3. Vérifier les résultats dans :

```text
data/processed/rappels.parquet
```

4. Exécuter le notebook exploratoire :

```text
notebooks/01_exploration.ipynb
```

5. Lancer le tableau de bord :

```powershell
streamlit run app/dashboard.py
```

Les analyses statistiques du notebook et les indicateurs du tableau de bord doivent être finalisés pour permettre une reproduction complète des résultats EF-03 à EF-05.

## Résultats principaux — Lot A

L’audit du jeu préparé met en évidence les constats suivants :

- Le jeu final contient 19 214 fiches de rappel, avec une ligne par fiche et un identifiant `numero_fiche` distinct.
- 17 249 fiches sont considérées comme complètes (89,8 %) et 1 965 comme incomplètes (10,2 %), selon la règle fondée sur `numero_version`.
- 6 449 fiches ne disposent pas de produit associé avec code-barres dans le fichier consolidé.
- 2 131 fiches sont associées à plusieurs produits ; une fiche est associée à un maximum de 88 produits.
- 4 475 dates de fin de commercialisation sont absentes et 871 délais hors domaine ont été neutralisés avant le filtrage temporel.

Ces constats décrivent la qualité et la structure des données. Ils ne constituent pas encore les conclusions statistiques finales sur les risques, les familles de produits ou l’évolution des rappels.

## Limites

Le jeu préparé présente plusieurs limites :

- Le périmètre analytique est limité aux fiches publiées à partir de 2021.
- Le jeu recense les rappels publiés, et non l’ensemble des défauts de produits. Une hausse du nombre de rappels peut traduire un renforcement des contrôles ou des obligations de déclaration, autant qu’une dégradation de la sécurité des produits.
- Le fichier trié par code-barres exclut les produits sans GTIN identifiable. Les totaux des deux jeux ne sont donc pas directement comparables.
- Certaines fiches sont incomplètes, notamment concernant les informations métier.
- Les dates de fin de commercialisation sont manquantes pour une partie des fiches.
- Les délais ne sont calculables que sur les observations disposant de dates valides.
- Les champs multivalués peuvent produire des comptages incorrects s’ils ne sont pas traités explicitement.
- Les valeurs conventionnelles de marque sont assimilées à des valeurs manquantes.
- La source étant actualisée régulièrement, les volumes peuvent varier.

Les anomalies et les décisions de traitement sont documentées dans [`docs/anomalies.md`](docs/anomalies.md).

## Équipe

| Membre | Rôle S47 | Rôle S50 | GitHub |
|---|---|---|---|
| Adam | Chef de projet, restitution | Chef de projet, dépôt | @adamfogiel |
| Franck | Données | Restitution | À compléter |
| Feriel | Dépôt | Données | À compléter |

La répartition détaillée est documentée dans [`docs/decisions.md`](docs/decisions.md).

## Documents associés

- `src/download.py` — téléchargement des données brutes
- `src/cleaning.py` — préparation et nettoyage des données
- `src/indicators.py` — fonctions d’indicateurs statistiques
- `notebooks/01_exploration.ipynb` — notebook d’exploration
- `docs/rapport-audit-lot-a.md` — rapport d’audit du Lot A
- `docs/anomalies.md` — journal des anomalies
- `docs/contrat-de-donnees.md` — contrat de données
- `docs/questions.md` — questions analytiques
- `docs/decisions.md` — journal des décisions
- `data/raw/` — données brutes et manifestes
- `data/processed/rappels.parquet` — jeu de données préparé
- `app/dashboard.py` — tableau de bord Streamlit
