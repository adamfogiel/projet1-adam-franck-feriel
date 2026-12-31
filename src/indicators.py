"""Calcul des indicateurs. — Lot B.

Ce module est appelé par le notebook **et** par le tableau de bord (exigence
QC-03). Un indicateur calculé directement dans le notebook ou dans Streamlit,
et pas ici, finira recodé deux fois et les deux versions divergeront.

Les signatures suivent le contrat d'interface (docs/contrat-de-donnees.md).
Chaque fonction reçoit le DataFrame **déjà filtré** par période et par
catégorie : les filtres sont appliqués une seule fois, en amont (TB-02).

Deux règles tiennent tout le module :

- `risques` est une colonne de listes. On la dépile avant de compter, sinon
  « listeria|salmonella » devient un risque qui n'existe pas. La somme des
  parts dépasse donc 100 %, ce que l'affichage doit annoncer.
- Les champs métier (compensation, conduites, nature juridique, zone) sont
  nuls pour les fiches où `fiche_complete` est faux. Tout taux calculé sur
  eux a pour dénominateur ce sous-ensemble, pas la table entière.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
TABLE_NETTOYEE = RACINE / "data" / "processed" / "rappels.parquet"

#: Au-delà de ce délai entre la fin de commercialisation et la publication,
#: le rappel est dit tardif : le produit a eu le temps d'être consommé.
SEUIL_TARDIF_JOURS = 30

CATEGORIE_ALIMENTAIRE = "alimentation"


def charge_rappels() -> pd.DataFrame:
    """Point d'entrée unique vers la table nettoyée, pour le notebook et le dashboard."""
    if not TABLE_NETTOYEE.exists():
        raise FileNotFoundError(
            f"{TABLE_NETTOYEE.name} absent. Lancer : python src/download.py "
            "puis python src/cleaning.py"
        )
    return pd.read_parquet(TABLE_NETTOYEE)


def _abrege(libelle: str) -> str:
    """Retire la glose entre parenthèses d'un libellé de risque.

    La source écrit « listeria monocytogenes (agent responsable de la
    listériose) ». La glose est utile dans une fiche, illisible sur un axe.
    Elle est réintroduite en clair dans le tableau de bord, qui explique au
    lecteur ce que chaque risque veut dire.
    """
    return libelle.split(" (")[0].strip()


def _risques_a_plat(df: pd.DataFrame) -> pd.Series:
    """Dépile la colonne de listes en une ligne par couple (fiche, risque)."""
    return df["risques"].explode().dropna().map(_abrege)


def _part(effectif: float, total: float) -> float:
    """Pourcentage, ou 0 quand le dénominateur est vide (filtre trop étroit)."""
    return round(100 * effectif / total, 1) if total else 0.0


def indicateurs_cles(df: pd.DataFrame) -> pd.DataFrame:
    """Une ligne : les cinq chiffres affichés en tête du tableau de bord (TB-01).

    `evolution_12_mois` compare les douze derniers mois aux douze précédents,
    et jamais l'année civile en cours à une année pleine : la dernière année
    est tronquée, la comparer brute fabrique une baisse qui n'existe pas.

    `part_rembourse` et `part_tardif` ont des dénominateurs différents du
    total, respectivement les fiches renseignées et celles qui portent une
    date de fin de vente exploitable. Ils sont renvoyés pour être affichés.
    """
    total = len(df)
    if not total:
        return pd.DataFrame([{
            "total": 0, "evolution_12_mois": 0.0, "part_alimentaire": 0.0,
            "risque_n1": "—", "part_risque_n1": 0.0, "part_rembourse": 0.0,
            "part_tardif": 0.0, "base_metier": 0, "base_delai": 0,
        }])

    fin = df["date_publication"].max()
    recents = (df["date_publication"] > fin - pd.Timedelta(days=365)).sum()
    precedents = (
        (df["date_publication"] <= fin - pd.Timedelta(days=365))
        & (df["date_publication"] > fin - pd.Timedelta(days=730))
    ).sum()
    evolution = round(100 * (recents / precedents - 1), 1) if precedents else 0.0

    risques = _risques_a_plat(df).value_counts()
    metier = df[df["fiche_complete"]]
    delais = df["delai_rappel_jours"].dropna()

    return pd.DataFrame([{
        "total": total,
        "evolution_12_mois": evolution,
        "part_alimentaire": _part((df["categorie_produit"] == CATEGORIE_ALIMENTAIRE).sum(), total),
        "risque_n1": risques.index[0] if len(risques) else "—",
        "part_risque_n1": _part(risques.iloc[0], total) if len(risques) else 0.0,
        "part_rembourse": _part(metier["rembourse"].sum(), len(metier)),
        "part_tardif": _part((delais > SEUIL_TARDIF_JOURS).sum(), len(delais)),
        "base_metier": len(metier),
        "base_delai": len(delais),
    }])


def rappels_par_annee(df: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par année, avec la part due à la listeria (EF-04, EF-07).

    La part est indispensable : le volume annuel est stable depuis 2022, et
    c'est la composition qui a changé. Sans la part, la conclusion « ça
    s'aggrave » ou « ça ne s'aggrave pas » n'est pas tranchable.

    L'année en cours est renvoyée telle quelle. Elle est incomplète, et c'est
    au tableau de bord de le signaler : un indicateur ne cache pas une ligne.
    """
    listeria = df["risques"].map(
        lambda valeurs: any("listeria" in str(v).lower() for v in valeurs)
    )
    par_annee = df.assign(listeria=listeria).groupby("annee", observed=True).agg(
        rappels=("numero_fiche", "nunique"),
        listeria=("listeria", "sum"),
    ).reset_index()
    par_annee["part_listeria"] = (
        100 * par_annee["listeria"] / par_annee["rappels"]
    ).round(1)
    return par_annee.sort_values("annee").reset_index(drop=True)


def rappels_par_categorie(df: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par famille de produits, triée du plus au moins rappelé (EF-04).

    La part accompagne toujours le volume (EF-07) : l'alimentaire pèse les
    trois quarts du jeu, et les volumes bruts ne se comparent pas d'une
    période à l'autre si le total change.
    """
    total = len(df)
    compte = (
        df.groupby("categorie_produit", observed=True)["numero_fiche"]
        .nunique().rename("rappels").reset_index()
        .rename(columns={"categorie_produit": "categorie"})
    )
    compte = compte[compte["rappels"] > 0]
    compte["part"] = (100 * compte["rappels"] / total).round(1) if total else 0.0
    return compte.sort_values("rappels", ascending=False).reset_index(drop=True)


def sous_categories(df: pd.DataFrame, categorie: str = CATEGORIE_ALIMENTAIRE,
                    n: int = 15) -> pd.DataFrame:
    """Les n premières sous-catégories d'une famille donnée.

    C'est le grain utile sous les trois quarts de l'alimentaire : sans lui, la
    répartition par famille se résume à une seule barre et n'apprend rien.
    """
    retenues = df[df["categorie_produit"] == categorie]
    compte = (
        retenues.groupby("sous_categorie_produit", observed=True)["numero_fiche"]
        .nunique().rename("rappels").reset_index()
        .rename(columns={"sous_categorie_produit": "sous_categorie"})
    )
    compte = compte[compte["rappels"] > 0]
    return compte.sort_values("rappels", ascending=False).head(n).reset_index(drop=True)


def risques_dominants(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Les n risques les plus fréquents (EF-04).

    Une fiche peut citer plusieurs risques : la somme des parts dépasse 100 %.
    Le dénominateur reste le nombre de fiches, pas le nombre de couples
    (fiche, risque), pour que « 19 % » se lise « 19 % des rappels ».
    """
    total = len(df)
    compte = _risques_a_plat(df).value_counts().head(n)
    return pd.DataFrame({
        "risque": compte.index,
        "rappels": compte.to_numpy(),
        "part": [_part(v, total) for v in compte.to_numpy()],
    })


def nombre_de_marques(df: pd.DataFrame) -> int:
    """Nombre de marques distinctes citées, mentions vides exclues.

    Sert à cadrer le classement : sans ce chiffre, dix rectangles donnent
    l'impression que dix marques se partagent les rappels, alors qu'il en
    existe des milliers et que les dix premières en pèsent une fraction.
    """
    return int(df["marque_produit"].nunique())


def marques_recurrentes(df: pd.DataFrame, n: int = 15) -> pd.DataFrame:
    """Les n marques les plus souvent rappelées, avec leur contexte (EF-04).

    Les mentions vides (`sans marque`, `/`) ont été mises à nul par le lot A
    et sont donc exclues d'office : comptées comme des marques, elles
    occupent les deux premières places.

    Le résultat nomme des entreprises réelles. Il est rendu avec son contexte
    — famille et risque dominants — et le tableau de bord affiche sa limite :
    une marque très présente en rayon a mécaniquement plus de rappels, ce
    classement ne mesure pas une dangerosité.
    """
    nommees = df[df["marque_produit"].notna()]
    compte = nommees["marque_produit"].value_counts().head(n)

    lignes = []
    for marque, rappels in compte.items():
        sous_ensemble = nommees[nommees["marque_produit"] == marque]
        familles = sous_ensemble["categorie_produit"].mode()
        risques = _risques_a_plat(sous_ensemble).value_counts()
        lignes.append({
            "marque": marque,
            "rappels": int(rappels),
            "categorie_dominante": familles.iloc[0] if len(familles) else "—",
            "risque_dominant": risques.index[0] if len(risques) else "—",
        })
    return pd.DataFrame(lignes)

# Feriel : rappels par mois (question Q4)
def rappels_par_mois(df: pd.DataFrame) -> pd.DataFrame:
    """Compte le nombre de rappels pour chaque mois (question Q4)."""
    # numero_fiche est unique : on compte des rappels, pas des lignes.
    compte = df.groupby("mois")["numero_fiche"].nunique()

    tableau = compte.reset_index()
    tableau.columns = ["mois", "rappels"]

    # Le dernier mois n'est pas fini : on le signale pour éviter une fausse baisse.
    dernier_mois = tableau["mois"].max()
    tableau["incomplet"] = tableau["mois"] == dernier_mois

    return tableau

# Feriel : rappels par famille et par année (issue 26)
def categorie_par_annee(df: pd.DataFrame) -> pd.DataFrame:
    """Compte les rappels par année et par famille, avec leur part (EF-04)."""
    groupes = df.groupby(["annee", "categorie_produit"], observed=True)
    tableau = groupes["numero_fiche"].nunique().reset_index()
    tableau.columns = ["annee", "categorie", "rappels"]

    # Les années n'ont pas le même total : la part permet de les comparer.
    total_annee = tableau.groupby("annee")["rappels"].transform("sum")
    tableau["part"] = (100 * tableau["rappels"] / total_annee).round(1)

    return tableau


# Feriel : délai de rappel par famille (issue 29)
def delai_par_categorie(df: pd.DataFrame) -> pd.DataFrame:
    """Délai médian et part de rappels tardifs, pour chaque famille (EF-03)."""
    # Je garde seulement les rappels dont le délai est connu.
    connus = df[df["delai_rappel_jours"].notna()].copy()

    # Un rappel est tardif s'il arrive plus de 30 jours après la fin de la vente.
    connus["tardif"] = connus["delai_rappel_jours"] > SEUIL_TARDIF_JOURS

    groupes = connus.groupby("categorie_produit", observed=True)

    tableau = groupes["numero_fiche"].nunique().reset_index()
    tableau.columns = ["categorie", "rappels"]
    tableau["delai_median"] = groupes["delai_rappel_jours"].median().to_list()
    tableau["part_tardif"] = (100 * groupes["tardif"].mean()).round(1).to_list()

    return tableau

# Feriel : part de rappels tardifs par année (issue 33)
def part_tardif_par_annee(df: pd.DataFrame) -> pd.DataFrame:
    """Part de rappels publiés plus de 30 jours après la fin de la vente."""
    connus = df[df["delai_rappel_jours"].notna()].copy()
    connus["tardif"] = connus["delai_rappel_jours"] > SEUIL_TARDIF_JOURS

    tableau = (100 * connus.groupby("annee")["tardif"].mean()).round(1).reset_index()
    tableau.columns = ["annee", "part_tardif"]

    return tableau

# Feriel : borne haute des délais aberrants (issue 17)
def borne_delai_aberrant(df: pd.DataFrame) -> float:
    """Borne haute du délai : Q3 + 1,5 fois l'écart interquartile."""
    delai = df["delai_rappel_jours"].dropna()
    q1 = delai.quantile(0.25)
    q3 = delai.quantile(0.75)

    return q3 + 1.5 * (q3 - q1)

# Feriel : une colonne est-elle du texte libre ? (issues 27 et 28)
def texte_libre(df: pd.DataFrame, colonne: str) -> dict:
    """Compte les textes différents et les cases vides d'une colonne."""
    differents = df[colonne].nunique()
    vides = int(df[colonne].isna().sum())

    return {"differents": differents, "vides": vides}