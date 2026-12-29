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

## 2026-12-07 — Thème sombre et palette validée

Le tableau de bord passe en fond sombre avec trois teintes, au lieu du
monochrome gris et noir. La demande est esthétique ; les choix qui en
découlent ne le sont pas.

**Fond.** `#0b0b0b`, le plan le plus profond de la palette de référence, pour
les graphiques ; `#191919`, le plan au-dessus, pour la barre latérale, qui se
détache ainsi sans bordure. Le noir pur a été écarté : avec des aplats
saturés il fait vibrer les bords.

**Palette.** Deux teintes, bleu `#338ced` et orange `#e76624`, vérifiées par
outil sur `#0b0b0b` : bande de luminosité, plancher de
saturation, séparation pour les daltonismes (protanopie, deutéranopie,
tritanopie) et contraste sur le fond. La vérification est outillée, pas jugée
à l'œil.

**Le contrôle « toutes paires » ne s'applique pas ici, et il faut savoir le
dire.** Il vise les graphiques où de nombreuses séries partagent un même
repère — nuages de points, cartes choroplèthes. Nos trois teintes ne se
croisent jamais dans un même graphique : la seule paire qui coexiste
réellement est bleu / orange dans la vue temporelle, et elle passe largement
(ΔE 27,5 sous protanopie, pour un seuil de 8). La teinte du treemap ne répond
donc que des contrôles individuels, qu'elle passe.

Appliqué sans ce raisonnement, le contrôle « toutes paires » rejetait les
trois teintes candidates pour le treemap, ce qui aurait conduit à choisir une
couleur contrainte par une exigence hors sujet.

**Une série, une couleur dans les graphiques à barres.** Sur des catégories
sans ordre naturel, foncer la plus grande barre encode la valeur deux fois,
par la longueur et par la teinte, et gaspille le seul canal encore libre. Les
teintes changent d'un graphique à l'autre, jamais d'une barre à l'autre. La
vue temporelle en porte deux, parce qu'elle compare deux séries, et elle a une
légende.

Les sous-catégories alimentaires reprennent le bleu des familles : ce bloc est
un zoom du premier, la teinte le dit.

**Le treemap des marques fait exception, et c'est un choix.** Il porte un
dégradé à cinq paliers, du plus clair au plus foncé, la marque la plus
rappelée étant la plus foncée.

La règle ci-dessus vise les graphiques à barres, où la longueur se lit sur un
axe et sur une ligne de base commune. Le treemap n'a ni l'un ni l'autre :
« adelie » y est un rectangle large et « mercedes-benz » un rectangle haut, et
deux surfaces de formes différentes ne se comparent pas à l'œil. Le dégradé
rend lisible un classement que l'aire seule laisse incertain. Ce n'est pas un
doublon d'encodage mais le seul encodage fiable du rang.

Cinq paliers et non dix : à dix nuances, l'écart de luminosité entre deux
voisines tombe à 0,045 pour un plancher de perception de 0,06 — mesuré, pas
estimé. Deux rectangles voisins auraient alors la même teinte et le dégradé ne
dirait rien. La rampe retenue passe les quatre contrôles sur `#0b0b0b` :
luminosité monotone, écarts suffisants, teinte unique (4°), et palier le plus
foncé à 2,50:1 sur le fond.

**Le dégradé est bleu, et l'orange a été écarté pour une raison de sens.**
Une rampe framboise avait d'abord été retenue, puis abandonnée : elle
introduisait une troisième teinte qui ne disait rien. La rampe actuelle est le
bleu de la page décliné en clarté — même teinte à quatre degrés près, palier
médian égal à `BLEU`. Le treemap prolonge ainsi la couleur des familles, et le
lien est juste : les deux vues répondent à « ce qui est rappelé », quand
l'orange répond à « pourquoi ».

L'orange porte le danger dans cette page : risques encourus, part de la
listeria. Peindre les marques en orange les aurait rangées du côté du danger,
exactement le contresens que la limite affichée sous le graphique combat — une
marque très présente en rayon a mécaniquement plus de rappels, et ce classement
ne mesure pas une dangerosité. Une couleur qui contredit la légende est une
erreur de fond, pas d'esthétique.

Les libellés changent d'encre selon le palier : blanc sur les trois paliers
foncés, `#101010` sur les deux clairs, le seuil étant la luminance WCAG. Écrit
en blanc partout, le texte des petits rectangles serait illisible.

**Thème figé dans `.streamlit/config.toml`.** Les figures Matplotlib sont
rendues sur le fond de la page. Sans ce fichier, un poste réglé en mode clair
afficherait des cadres sombres sur fond blanc le jour de la démonstration.

---

## 2026-12-10 — Soutenance reportée d'un mois

La restitution orale passe du 11/12/2026 au 11/01/2027, sur décision du
responsable pédagogique.

Ce que le report change, et ce qu'il ne change pas. Le périmètre reste celui
du cahier des charges : le délai supplémentaire sert à compléter ce qui
manquait, pas à élargir le sujet. Les exigences souhaitées (vue
cartographique TB-07, export CSV TB-08) deviennent atteignables, et sont donc
remises à l'ordre du jour.

Ce que le report a permis de reprendre, dans l'ordre où nous l'avons fait :

1. Le notebook s'arrêtait après le profil du jeu de données. Quatre exigences
   obligatoires — distributions, agrégations, hypothèses, jointure — n'étaient
   que des titres. Elles sont écrites.
2. Les hypothèses H1 et H2, laissées en attente depuis le 18/11, sont
   formulées, testées et tranchées.
3. `docs/questions.md` avait divergé du tableau de bord : numérotation
   inversée entre Q3 et Q4, et une Q5 qui n'était pas celle affichée.

---

## À trancher cette semaine

- [ ] **Schéma de `data/processed/rappels.parquet`** — Franck, avant toute
      ligne de nettoyage. Liste des colonnes conservées et leurs types, à
      recopier ici. C'est le contrat sur lequel Feriel et Adam travaillent.
- [ ] **Type de jointure entre les deux fichiers** — voir ANO-01 et ANO-02.
      Une jointure interne perd 34 % des rappels, une jointure gauche multiplie
      les lignes. Le choix se fait indicateur par indicateur et s'écrit ici.
- [x] **Sort de la valeur `sans marque`** — tranché : mise à nul, voir
      ANO-04. Le regroupement des graphies d'enseigne est traité en ANO-07.
- [ ] **Méthode de regroupement de `marque_produit`** — voir Q4. La source
      étant déjà en minuscules, il s'agit d'un regroupement manuel sur les
      marques les plus fréquentes, pas d'une normalisation automatique.
- [ ] **Identifiants GitHub des trois membres** à reporter dans le README.
