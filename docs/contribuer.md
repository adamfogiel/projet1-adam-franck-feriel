# Contribuer au dépôt

Document destiné à l'équipe. Il décrit la seule procédure acceptée pour
modifier le dépôt, et pourquoi elle est imposée.

## Pourquoi cette procédure est obligatoire

Le cahier des charges demande que la contribution de chaque membre soit
identifiable dans l'historique (GIT-05). Ce n'est pas une préférence de
style : **« contribution d'un membre absente de l'historique » est un motif
de refus du livrable**, au même titre qu'un notebook qui ne s'exécute pas.

La revue de code de 30 minutes repose sur le même principe : chaque membre
explique une partie du code **qu'il a écrite**. Un commit poussé au nom de
quelqu'un d'autre ne trompe personne à ce moment-là.

Chacun commite donc sous son propre compte. C'est la seule façon.

## Ce qui est déjà en place

Les trois membres sont collaborateurs du dépôt avec droit de poussée. Aucune
demande d'accès n'est à faire.

La branche `main` est protégée :

- toute modification passe par une pull request ;
- une approbation d'un autre membre est requise ;
- une nouvelle poussée sur la branche annule l'approbation obtenue ;
- les commentaires de revue doivent être résolus avant la fusion ;
- la protection s'applique aussi à l'administrateur du dépôt.

Il n'y a pas de vérification automatique : la relecture humaine est le seul
contrôle. C'est une raison de plus de la prendre au sérieux.

## La procédure, étape par étape

```bash
# 1. Récupérer l'état du dépôt
git clone https://github.com/adamfogiel/projet1-adam-franck-feriel.git
cd projet1-adam-franck-feriel

# 2. Installer l'environnement (voir le README pour le détail)
python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/download.py

# 3. Partir de main, à jour
git switch main && git pull

# 4. Ouvrir une branche nommée d'après la tâche
git switch -c viz/carte-par-zone

# 5. Travailler, puis commiter par petits morceaux cohérents
#    (GIT-03 : un commit = une idée)
git add src/indicators.py
git commit

# 6. Pousser et ouvrir la pull request
git push -u origin viz/carte-par-zone
gh pr create --fill
```

Demander ensuite la relecture d'un autre membre. Ne jamais fusionner sa
propre pull request sans approbation : la protection le refuse, et c'est
voulu.

## Conventions de nommage des branches

| Préfixe | Pour |
| --- | --- |
| `data/` | chargement, nettoyage, qualité des données |
| `indic/` | calculs d'indicateurs dans `src/` |
| `viz/` | graphiques et vues du tableau de bord |
| `docs/` | journaux, README, synthèse, post-mortem |

## Messages de commit

Première ligne à l'impératif, sans point final, qui dit ce que le commit
fait : « Ajoute la vue cartographique par zone de vente ». Puis une ligne
vide, puis le pourquoi — c'est le pourquoi qui manque toujours six mois plus
tard, pas le quoi.

Un commit ne mélange pas deux sujets. S'il faut écrire « et » dans le titre,
c'est qu'il en fallait deux.

## Avant d'ouvrir une pull request

- `ruff check .` ne signale rien (QC-01) ;
- si le notebook est touché, il s'exécute de bout en bout après redémarrage
  du noyau (QC-02), et ses sorties ne sont pas commitées (QC-05) ;
- aucun chemin absolu ni identifiant n'apparaît dans le code (ET-04) ;
- toute décision structurante est notée dans `docs/decisions.md`, et toute
  anomalie de données dans `docs/anomalies.md`.
