# Journal des décisions

Toute décision qui engage le périmètre, la méthode ou l'organisation est notée
ici avec sa date et sa justification (section 11 du cahier des charges). Non
tracée, une décision n'existe pas pour le jury.

---

## 2026-11-18 — Sujet retenu

Sujet 5, sécurité des produits de consommation (RappelConso V2). Équipe de
trois : Adam, Franck, Feriel.

## 2026-11-18 — Répartition des rôles et rotation

| Membre | S47 (16-20/11) | S50 (07-11/12) |
| --- | --- | --- |
| Adam | Chef de projet + restitution | Chef de projet + dépôt |
| Franck | Données | Restitution |
| Feriel | Dépôt | Données |

Le chef de projet est fixe sur tout le projet et cumule un second rôle, l'équipe
comptant trois membres. Les trois autres rôles tournent à chaque semaine école ;
il ne reste qu'une rotation, appliquée en S50.

## 2026-11-18 — Deux jeux téléchargés, pas un

Les deux variantes de RappelConso V2 sont récupérées :
`rappelconso-v2-gtin-espaces` (une ligne par fiche) et
`rappelconso-v2-gtin-trie` (une ligne par produit, avec code-barres).

Justification : la jointure exigée par EF-06 se fait entre ces deux fichiers,
sur `numero_fiche` et `numero_version`. Télécharger un seul fichier rendrait
l'exigence intraitable.

## 2026-11-18 — Écart au jalon J3 assumé

Le jalon J3 attend un tableau de bord en version bêta au 20/11. Le projet
démarre le 18/11. Le tag v0.3 de vendredi contiendra : données chargées,
nettoyage v1, questions analytiques écrites, premiers indicateurs, squelette de
tableau de bord qui se lance.

Action : signaler l'écart au responsable pédagogique et archiver la réponse
dans le dépôt. Un écart signalé se discute, un écart masqué se découvre en
recette.

## 2026-11-18 — Le fichier des fiches reste la référence pour compter les rappels

Le fichier trié par code-barres exclut 34,3 % des fiches, qui n'ont aucun
produit avec GTIN (ANO-01). Tout dénombrement de rappels se fait donc sur
`rappelconso_fiches`, jamais sur le résultat d'une jointure interne.

La question Q5 est conservée : les dates de commercialisation sont remplies à
78 % et 77 %, et non « très incomplètes » comme nous le supposions.

## 2026-11-18 — Python 3.11 comme version de référence

Le cahier des charges demande Python 3.11 ou supérieur (ET-01). Nous figeons
3.11 pour toute l'équipe.

Justification : les versions figées dans `requirements.txt` (matplotlib 3.9.2,
pandas 2.2.3, pyarrow 18.1.0) n'ont pas de paquets précompilés pour Python
3.14. L'installation y bascule sur une compilation depuis les sources, qui
échoue. Constaté le 18/11 sur un poste en 3.14.8.

Deux sorties possibles si un membre n'a que 3.14 : installer 3.11, ou relever
les versions du `requirements.txt`. La seconde impose de revalider que tout le
monde obtient les mêmes résultats — à ne faire que si nécessaire, et à tracer
ici.

---

## 2026-12-10 — Schéma du jeu préparé

Le jeu préparé `data/processed/rappels.parquet` constitue le contrat de données utilisé par les Lots B et C.

Le schéma constaté après nettoyage est de **19 214 lignes et 22 colonnes**.

| Colonne | Type constaté |
|---|---|
| `numero_fiche` | string |
| `date_publication` | datetime64[ms] |
| `annee` | int16 |
| `mois` | string |
| `categorie_produit` | category |
| `sous_categorie_produit` | category |
| `marque_produit` | string |
| `risques` | object |
| `nature_juridique_rappel` | category |
| `rembourse` | boolean |
| `echange` | boolean |
| `repare` | boolean |
| `a_rapporter` | boolean |
| `a_detruire` | boolean |
| `a_contacter` | boolean |
| `zone_nationale` | boolean |
| `zones` | object |
| `date_fin_commercialisation` | datetime64[ms] |
| `delai_rappel_jours` | Int32 |
| `nb_produits_gtin` | Int32 |
| `a_code_barres` | boolean |
| `fiche_complete` | bool |

Ce schéma est celui observé lors de l’audit du 10 décembre 2026. Il pourra évoluer si le nettoyage est modifié ; toute évolution devra être documentée et communiquée aux Lots B et C.

## 2026-12-10 — Jointure des fiches et des produits

Les informations du fichier produits sont consolidées au niveau de la fiche de rappel, à partir des clés `numero_fiche` et `numero_version`.

La consolidation utilise une jointure gauche afin de conserver les fiches du fichier de référence, y compris celles sans produit associé avec code-barres.

Justification : une jointure interne entraînerait la perte de fiches. Le dénombrement global des rappels repose donc sur les fiches distinctes, tandis que les indicateurs produits doivent préciser leur propre unité de compte.

Le contrôle de consolidation du téléchargement audité n’a identifié aucun produit orphelin.

## 2026-12-10 — Traitement des valeurs conventionnelles de marque

Les valeurs conventionnelles de `marque_produit`, notamment `sans marque`, `/`, `-` et les chaînes vides, sont assimilées à des valeurs manquantes lors du nettoyage.

Justification : ces valeurs ne correspondent pas nécessairement à une marque commerciale exploitable. Elles ne doivent pas être interprétées comme une marque dans les classements.

Cette règle ne constitue pas une normalisation complète des noms de marques.

## Décisions restant à trancher

- [ ] **Méthode de regroupement de `marque_produit`** — Feriel, Lot B. Définir une méthode de regroupement des variantes de marques pour les classements et la documenter avant l’interprétation des résultats.
- [ ] **Identifiants GitHub des membres** — compléter les identifiants de Franck et Feriel dans le README, après confirmation par les intéressés.
