"""Export à plat de la table nettoyée, pour un outil de BI externe.

Le tableau de bord noté reste l'application Streamlit (ET-03). Ce module sert
une piste parallèle : rejouer les mêmes vues dans Looker Studio (ex-Google Data
Studio), Power BI ou Plotly, pour comparer les restitutions.

Il existe parce que `rappels.parquet` n'est pas importable tel quel. Deux
colonnes, `risques` et `zones`, contiennent des **listes** Python : aucun outil
de BI ne sait les lire. Les aplatir est le travail réel de ce fichier.

Deux fichiers sont produits, et ce n'est pas une redondance :

- `rappels_bi.csv` — une ligne par rappel. C'est la table de référence : les
  totaux y sont justes, et un décompte de lignes donne un nombre de rappels.
- `rappels_par_risque_bi.csv` — une ligne par couple (rappel, risque). Un
  rappel qui cite trois risques y occupe trois lignes. Compter les lignes de
  ce fichier **surestime** les rappels ; il sert aux seules ventilations par
  risque, où la table de référence ne peut pas répondre.

Lancement, depuis la racine du dépôt :

    python src/export_bi.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from src import indicators  # noqa: E402  (après l'ajout de la racine au chemin)

DOSSIER = RACINE / "data" / "processed"

#: Séparateur des colonnes de listes remises à plat. L'espace autour du tube
#: évite qu'un outil de BI recolle deux libellés en un seul mot.
SEPARATEUR = " | "

#: Colonnes booléennes de la table nettoyée. Elles sont nulles — et non
#: fausses — hors du périmètre métier, et cette distinction doit survivre à
#: l'export : un CSV qui écrit « 0 » partout transformerait 1 954 absences de
#: donnée en 1 954 refus de remboursement.
BOOLEENS = [
    "rembourse", "echange", "repare",
    "a_rapporter", "a_detruire", "a_contacter",
    "zone_nationale", "a_code_barres", "fiche_complete",
]

COLONNES_LISTES = ["risques", "zones"]


def aplatit_listes(df: pd.DataFrame) -> pd.DataFrame:
    """Transforme les colonnes de listes en texte, et ajoute deux colonnes utiles.

    `risque_principal` donne le premier risque cité, pour un découpage simple
    en une dimension unique. `listeria` est sorti à part parce que c'est le
    risque dominant du jeu de données et que toutes nos vues s'y réfèrent.
    """
    df = df.copy()
    for colonne in COLONNES_LISTES:
        df[colonne] = df[colonne].map(
            lambda valeurs: SEPARATEUR.join(valeurs) if len(valeurs) else pd.NA
        )

    risques = df["risques"].fillna("")
    df["risque_principal"] = risques.str.split(r"\s\|\s", regex=True).str[0]
    df.loc[df["risque_principal"] == "", "risque_principal"] = pd.NA
    df["listeria"] = risques.str.contains("listeria", case=False).astype("int8")
    df["nb_risques"] = df["risques"].fillna("").str.count(r"\|") + 1
    df.loc[df["risques"].isna(), "nb_risques"] = 0
    return df


def convertit_booleens(df: pd.DataFrame) -> pd.DataFrame:
    """Passe les booléens en 1 / 0, en laissant les nuls vides.

    Un outil de BI lit alors la colonne comme une mesure : sa moyenne est
    directement le taux, et les lignes vides sont exclues du dénominateur —
    exactement le comportement voulu pour le remboursement.
    """
    df = df.copy()
    for colonne in BOOLEENS:
        df[colonne] = df[colonne].astype("Int8")
    return df


def table_a_plat(df: pd.DataFrame) -> pd.DataFrame:
    """Table de référence : une ligne par rappel, toutes colonnes lisibles."""
    df = convertit_booleens(aplatit_listes(df))
    df["date_publication"] = df["date_publication"].dt.strftime("%Y-%m-%d")
    df["date_fin_commercialisation"] = (
        df["date_fin_commercialisation"].dt.strftime("%Y-%m-%d")
    )
    return df


def table_par_risque(df: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par couple (rappel, risque), pour les ventilations par risque.

    Les colonnes reprises sont réduites au strict nécessaire : republier ici
    les vingt colonnes de la table de référence inviterait à y compter les
    rappels, ce qui donnerait un total faux.
    """
    depile = df[["numero_fiche", "annee", "categorie_produit",
                 "marque_produit", "risques"]].explode("risques")
    depile = depile.rename(columns={"risques": "risque"})
    return depile[depile["risque"].notna()].reset_index(drop=True)


def main() -> None:
    rappels = indicators.charge_rappels()
    DOSSIER.mkdir(parents=True, exist_ok=True)

    reference = table_a_plat(rappels)
    chemin_reference = DOSSIER / "rappels_bi.csv"
    # utf-8-sig : sans la marque d'ordre, Excel affiche « Listéria » en
    # « ListÃ©ria ». Looker Studio et Power BI lisent les deux formes.
    reference.to_csv(chemin_reference, index=False, encoding="utf-8-sig")

    par_risque = table_par_risque(rappels)
    chemin_risques = DOSSIER / "rappels_par_risque_bi.csv"
    par_risque.to_csv(chemin_risques, index=False, encoding="utf-8-sig")

    print(f"{chemin_reference.name} : {len(reference)} lignes, "
          f"{len(reference.columns)} colonnes")
    print(f"{chemin_risques.name} : {len(par_risque)} lignes "
          f"({par_risque['numero_fiche'].nunique()} rappels distincts)")
    print("\nRappel : compter les lignes du second fichier surestime les "
          "rappels. Il ne sert qu'aux ventilations par risque.")


if __name__ == "__main__":
    main()
