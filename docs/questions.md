# Questions analytiques

Reformulation du besoin du commanditaire en questions tranchables par un
calcul (exigence EF-01), et hypothèses testées (EF-05).

Le besoin exprimé par l'association de défense des consommateurs :

> « Nous voulons publier un état des lieux des rappels de produits : quelles
> familles de produits, quels risques, quelles marques reviennent le plus, et
> si la situation s'aggrave. »

Chaque question nomme les colonnes qui permettent d'y répondre. Une question
sans colonne en face n'est pas traitable et doit être retirée ou reformulée.

**La numérotation ci-dessous est celle du tableau de bord.** Chaque vue porte
son numéro de question en légende, de sorte qu'un lecteur passe de l'écran à
ce document sans avoir à deviner la correspondance.

---

## Q1. Quelles familles de produits concentrent les rappels ?

- **Colonnes** : `categorie_produit`
- **Calcul** : nombre de fiches distinctes par famille, et part du total
  affiché. `src/indicators.py` → `rappels_par_categorie()`.
- **Vue** : barres horizontales des dix familles.
- **Résultat** : l'alimentation pèse 74 % des rappels, soit 14 087 sur 19 025.
  La deuxième famille, l'automobile, est huit fois plus petite.
- **Limite à énoncer** : on compte des fiches, pas des produits. Un rappel
  automobile couvre des dizaines de milliers de véhicules sous une seule
  fiche, là où un lot alimentaire fait une fiche par lot. La comparaison entre
  familles porte sur des événements de rappel, pas sur des volumes mis sur le
  marché.

## Q2. Quels risques dominent ?

- **Colonnes** : `risques` (colonne de listes)
- **Calcul** : fréquence de chaque risque après dépilement, rapportée au
  nombre de fiches. `src/indicators.py` → `risques_dominants()`.
- **Vue** : barres horizontales des huit risques les plus fréquents.
- **Résultat** : la listeria arrive en tête avec 19 % des rappels. Les deux
  bactéries principales, listeria et salmonelle, totalisent 4 973 rappels.
- **Limite à énoncer** : un rappel peut citer plusieurs risques. La somme des
  parts dépasse donc 100 %, et le dénominateur reste le nombre de fiches pour
  que « 19 % » se lise « 19 % des rappels ».
- **Réserve de nomenclature** : « autres contaminants chimiques » et « autre
  risque » sont des fourre-tout de la source. Nous ne les avons pas redécoupés,
  faute de pouvoir justifier un découpage.

## Q3. Quelles marques reviennent le plus souvent ?

- **Colonnes** : `marque_produit`, `numero_fiche`
- **Calcul** : nombre de fiches par marque après regroupement des graphies.
  `src/indicators.py` → `marques_recurrentes()` et `nombre_de_marques()`.
- **Vue** : rectangles proportionnels (treemap), surface et intensité suivant
  le nombre de rappels.
- **Résultat** : Carrefour, 415 rappels. Six enseignes de grande distribution
  occupent les six premières places.
- **Traitement déterminant** : sans regroupement, ce classement mesurait la
  tenue du formulaire et non la réalité. Carrefour était écrit de 52 façons,
  Leclerc de 96, et aucun des deux n'apparaissait au palmarès (ANO-07).
  Les mentions vides ont par ailleurs été mises à nul (ANO-04).
- **Limite à énoncer** : sur 6 221 marques citées, ces dix-là ne font que 11 %
  des rappels. Une marque très présente en rayon a mécaniquement plus de
  rappels ; ce classement ne mesure pas une dangerosité.
- **Déontologie** : il nomme des entreprises réelles. Il est publié avec son
  dénominateur et sa limite, jamais comme un palmarès.

## Q4. La situation s'aggrave-t-elle ?

- **Colonnes** : `date_publication`, `annee`, `risques`
- **Calcul** : nombre de fiches distinctes par année, et part due à la
  listeria. `src/indicators.py` → `rappels_par_annee()`.
- **Vue** : deux courbes, volume annuel et part de la listeria.
- **Résultat** : le volume est stable depuis 2022, autour de 3 000 rappels par
  an. La part de la listeria passe de 7 % en 2021 à 24 % en 2026. **Le volume
  ne s'aggrave pas, sa composition oui.** C'est la réponse à la question, et
  elle tient en une phrase.
- **Limite à énoncer** : on mesure les rappels **publiés**, pas les défauts
  réels. Une hausse peut venir d'un renforcement des contrôles. L'année en
  cours est incomplète et tracée en pointillés : elle ne se compare pas aux
  années pleines.

## Q5. Qu'y a-t-il sous la famille dominante ?

- **Colonnes** : `sous_categorie_produit`, `categorie_produit`
- **Calcul** : les huit premières sous-catégories de la famille en tête du
  filtre courant. `src/indicators.py` → `sous_categories()`.
- **Vue** : barres horizontales, dans la teinte de Q1 pour dire qu'il s'agit
  d'un zoom.
- **Pourquoi cette question** : elle ne figure pas dans le besoin exprimé.
  Elle est née de Q1 : les trois quarts des rappels tombant dans une seule
  famille, la première vue se résume à une barre géante et n'apprend rien de
  plus. Q5 est le grain qui rend Q1 exploitable.
- **Résultat** : dans l'alimentaire, les viandes arrivent en tête avec 3 350
  rappels.

---

## Deux questions posées au départ, et ce qu'elles sont devenues

Les traçer évite de laisser croire qu'elles ont été oubliées.

- **La durée de commercialisation avant rappel** était une question à part
  entière. Elle n'est pas devenue une vue du tableau de bord : elle sert
  l'hypothèse H2 dans le notebook, et le tableau de bord en publie la part
  qui intéresse un consommateur — 16 % des rappels sont publiés plus de trente
  jours après la fin de la vente.
- **Les distributeurs** devaient accompagner les marques. La colonne est vide
  pour 1 954 des 19 025 fiches retenues, et redondante avec `marque_produit`
  dès lors que les enseignes rappellent sous leur propre nom. Elle est
  écartée, et le classement des marques porte seul la question.

---

## Hypothèses (EF-05)

Formulées **avant** calcul, testées dans `notebooks/01_exploration.ipynb`,
section 8, et tranchées par écrit. Une hypothèse infirmée serait un résultat :
la réécrire après coup pour qu'elle tombe juste serait une faute.

### H1 — La nature des risques s'est déplacée des contaminants chimiques vers les bactéries

**Énoncé.** Entre 2021 et 2026, la part des rappels motivés par un risque
chimique (pesticides, contaminants chimiques, métaux lourds) recule, tandis
que celle des risques bactériens (listeria, salmonelle, E. coli) progresse.
Nous nous attendons à un croisement des deux courbes.

**Verdict : confirmée.** Les risques chimiques passent de 53,0 % des rappels
en 2021 à 5,1 % en 2026 ; les bactériens de 11,8 % à 36,4 %. Les deux parts
se rejoignent en 2022 et se croisent l'année suivante.

**Contre-épreuve.** Juillet 2021 compte 964 fiches à lui seul, une reprise de
stock à l'ouverture du service. Ce mois retiré, la part des risques chimiques
en 2021 tombe de 53,0 % à 44,6 %. Il pèse donc huit points, ce qu'il serait
malhonnête de taire — mais 44,6 % contre 5,1 % laisse le renversement intact.

**Ce que H1 ne démontre pas.** Impossible de dire si les produits sont devenus
plus sûrs sur le plan chimique ou si le dépistage bactériologique s'est
intensifié. Trancher demanderait les protocoles de contrôle des services.

### H2 — Un produit vendu longtemps est rappelé plus tardivement

**Énoncé.** Plus un produit est resté en vente, plus le rappel risque
d'arriver après la fin de sa commercialisation. Un produit frais sort des
rayons en quelques jours ; un produit de longue conservation peut avoir été
consommé bien avant l'alerte.

**Verdict : confirmée.** La part de rappels tardifs passe de 4,2 % pour les
produits vendus moins d'un mois à 28,1 % pour ceux vendus plus d'un an. La
progression est monotone sur les quatre tranches, ce qui écarte l'hypothèse
d'un effet de seuil.

**Ce que H2 ne démontre pas.** Une durée de vente longue va de pair avec un
produit de longue conservation : les deux caractères sont confondus ici. Nous
observons une association, pas une cause. Le test porte en outre sur les
seules fiches où les deux dates existent, et ce remplissage n'est pas uniforme
entre familles.

**Pourquoi ce résultat compte pour l'association.** C'est le plus
actionnable : il désigne les produits de longue conservation comme ceux pour
lesquels l'alerte arrive le plus souvent trop tard, donc ceux où l'information
du consommateur a le plus de valeur.
