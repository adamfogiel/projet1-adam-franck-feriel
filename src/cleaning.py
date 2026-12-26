"""Nettoyage et typage des fiches de rappel. — Lot A.

Ce module transforme les fichiers bruts de `data/raw/` en une table unique
`data/processed/rappels.parquet`, qui est le contrat sur lequel l'analyse
(`src/indicators.py`) et le tableau de bord (`app/dashboard.py`) travaillent.

Le schéma produit ici est celui figé dans `docs/contrat-de-donnees.md`. S'il
doit changer, c'est une décision écrite, annoncée aux deux autres membres le
jour même : leurs travaux reposent dessus.

Chaque anomalie rencontrée est consignée dans `docs/anomalies.md`, y compris
celles qu'on choisit de ne pas traiter. Les contrôles de volume de ce module
lèvent plutôt que de corriger en silence : une table fausse qui s'écrit sans
bruit coûte plus cher qu'un plantage.

Usage :
    python src/cleaning.py
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
RAW_DIR = RACINE / "data" / "raw"
PROCESSED_DIR = RACINE / "data" / "processed"
TABLE_NETTOYEE = PROCESSED_DIR / "rappels.parquet"

#: Première année retenue. RappelConso a ouvert en avril 2021 : janvier 2021
#: compte 8 fiches, mars 42, juillet 964. Les années 2018 à 2020 totalisent
#: 238 fiches et décrivent la montée en charge de la plateforme, pas les
#: rappels. Elles sont écartées ici, et non dans le tableau de bord, pour que
#: le notebook et le dashboard voient le même périmètre.
PREMIERE_ANNEE = 2021

#: Séparateur des champs multivalués du fichier des fiches (voir ANO-03).
SEPARATEUR = "|"

#: Valeurs de `marque_produit` qui ne désignent aucune marque. Traitées comme
#: des marques, elles occupent les deux premières places du classement.
MARQUES_VIDES = {"sans marque", "/", "-", ""}

#: Enseignes et constructeurs que la source éclate en dizaines de graphies :
#: Carrefour en compte 52, Leclerc 96, Système U 28. Sans regroupement, le
#: classement des marques mesure la façon dont chaque magasin a rempli son
#: formulaire, pas la fréquence réelle des rappels — Carrefour, première
#: marque du jeu avec 415 rappels, n'apparaissait pas dans les dix premières.
#:
#: La clé est le nom retenu, la valeur un motif cherché **entre frontières de
#: mot**. Sans ces frontières, « cora » avalerait coraya et les coquilles
#: coraillées, « aldi » attraperait realdiet et baruffaldi, « ford » prendrait
#: comforder. L'ordre compte : une mention qui cite plusieurs enseignes est
#: rattachée à la première reconnue.
GROUPES_MARQUES = {
    "carrefour": r"carrefour",
    "leclerc": r"leclerc",
    "auchan": r"auchan",
    "intermarché": r"intermarche|intermarché",
    "netto": r"netto",
    "casino": r"casino",
    "monoprix": r"monoprix",
    "cora": r"cora",
    "lidl": r"lidl",
    "aldi": r"aldi",
    "franprix": r"franprix",
    "picard": r"picard",
    "supermarché match": r"match",
    "grand frais": r"grand frais",
    "mercedes-benz": r"mercedes",
    "peugeot": r"peugeot",
    "citroën": r"citroen|citroën",
    "renault": r"renault",
    "bmw": r"bmw",
    "ford": r"ford",
    "volkswagen": r"volkswagen",
    "toyota": r"toyota",
}

#: Système U est traité à part : son nom de marque est la lettre « u » seule,
#: qui est aussi l'article défini corse. « u pecurinu », « ghisoni u
#: fium'orbu » sont des fromages, pas des produits de l'enseigne.
MOTIF_SYSTEME_U = r"\bu\b|systeme u|système u|super u|hyper u|u express"
MOTIF_CORSE = r"pecurinu|muntagnolu|ghisoni|fium'orbu"

#: Homonymes : mentions qui contiennent le nom d'une enseigne sans la désigner.
#: « domaine picard » est une charcuterie vendue chez Auchan, Carrefour ou
#: Leclerc, sans rapport avec les surgelés Picard. La clé est un nom de
#: GROUPES_MARQUES, le motif est cherché entre frontières de mot.
HOMONYMES = {
    "picard": r"domaine picard",
}

#: Au-delà, l'écart entre fin de commercialisation et publication n'est pas
#: un délai de rappel mais une date aberrante.
DELAI_MAX_JOURS = 3650


def charge_brut(nom: str) -> pd.DataFrame:
    """Lit un fichier brut sans rien modifier, pour partir de la source telle quelle."""
    chemin = RAW_DIR / f"rappelconso_{nom}.parquet"
    if not chemin.exists():
        raise FileNotFoundError(
            f"{chemin.name} absent. Lancer d'abord : python src/download.py"
        )
    return pd.read_parquet(chemin)


def renomme_colonnes(df: pd.DataFrame) -> pd.DataFrame:
    """Corrige le nom fautif de la source (voir ANO-05)."""
    return df.rename(columns={"date_date_fin_commercialisation": "date_fin_commercialisation"})


def controle_unicite_fiches(df: pd.DataFrame) -> None:
    """Vérifie que le fichier des fiches garde une ligne par fiche.

    Mesuré le 18/11 : 19 263 valeurs distinctes de `numero_fiche` pour
    19 263 lignes. Le cahier des charges annonce une fiche répétée sur
    plusieurs lignes ; ce n'est pas le cas ici (voir anomalies.md). La source
    étant mise à jour chaque jour, ce contrôle doit rester en place : si
    l'hypothèse tombe, tous les comptages sont à revoir.
    """
    doublons = len(df) - df["numero_fiche"].nunique()
    if doublons:
        raise ValueError(
            f"{doublons} fiches apparaissent sur plusieurs lignes : "
            "l'hypothèse d'unicité ne tient plus, ouvrir une anomalie."
        )


def type_dates(df: pd.DataFrame, rapport: dict | None = None) -> pd.DataFrame:
    """Type les colonnes de dates et calcule le délai de rappel.

    `date_publication` arrive horodatée avec fuseau. On convertit en UTC puis
    on retire le fuseau : les deux colonnes de commercialisation, elles, sont
    sans fuseau, et les soustraire à une colonne avec fuseau lève une
    `TypeError`. C'est le piège rencontré le 19/11.

    `errors="coerce"` est nécessaire et non défensif : une fiche porte
    `9999-12-31` en date de fin de procédure, valeur sentinelle qui fait
    déborder l'horodatage de pandas.

    Le délai négatif (rappel publié avant la fin de commercialisation
    annoncée) et le délai supérieur à dix ans sont mis à nul : ce sont des
    saisies incohérentes, pas des délais. Leur nombre est contrôlé en sortie.
    """
    df = df.copy()
    publication = pd.to_datetime(df["date_publication"], errors="coerce", utc=True)
    df["date_publication"] = publication.dt.tz_localize(None)
    for colonne in ("date_debut_commercialisation", "date_fin_commercialisation"):
        df[colonne] = pd.to_datetime(df[colonne], errors="coerce").dt.tz_localize(None)

    delai = (df["date_publication"] - df["date_fin_commercialisation"]).dt.days
    hors_domaine = delai.notna() & ((delai < 0) | (delai > DELAI_MAX_JOURS))
    df["delai_rappel_jours"] = delai.where(~hors_domaine).astype("Int32")
    if rapport is not None:
        rapport["delais_hors_domaine"] = int(hors_domaine.sum())
        rapport["dates_fin_absentes"] = int(df["date_fin_commercialisation"].isna().sum())

    df["annee"] = df["date_publication"].dt.year.astype("int16")
    df["mois"] = df["date_publication"].dt.strftime("%Y-%m").astype("string")
    return df


def rattache_enseigne(valeur: str) -> str:
    """Rend le nom retenu pour une enseigne reconnue, la valeur d'origine sinon.

    Une mention non reconnue n'est jamais réécrite : le regroupement ne porte
    que sur la liste explicite de GROUPES_MARQUES, et les milliers de marques
    de fabricants restent telles que la source les écrit. Les homonymes connus
    (HOMONYMES) ne sont pas rattachés non plus.
    """
    for nom, motif in GROUPES_MARQUES.items():
        homonyme = nom in HOMONYMES and re.search(rf"\b(?:{HOMONYMES[nom]})\b", valeur)
        if not homonyme and re.search(rf"\b(?:{motif})\b", valeur):
            return nom
    if re.search(MOTIF_SYSTEME_U, valeur) and not re.search(MOTIF_CORSE, valeur):
        return "système u"
    return valeur


def normalise_marques(df: pd.DataFrame) -> pd.DataFrame:
    """Nettoie les mentions de marque et regroupe les enseignes éclatées.

    Trois opérations, dans cet ordre :

    1. Espaces superflus retirés.
    2. Mentions vides passées à nul (`sans marque`, 1 743 fiches ; `/`, 89
       fiches). Comptées comme des marques, elles arrivent premières.
    3. Graphies d'une même enseigne rattachées à un nom unique.

    L'étape 3 change une conclusion du livrable, et c'est voulu : sans elle,
    le classement mesure la tenue du formulaire et non la fréquence des
    rappels. Carrefour, éclaté en 52 graphies, totalise 415 rappels et devance
    toutes les autres marques — il n'apparaissait pourtant pas dans les dix
    premières.

    Deux limites subsistent, à énoncer avec le classement :

    - Le regroupement ne couvre que les enseignes listées. Une marque de
      fabricant éclatée reste éclatée, donc sous-comptée.
    - Quand une fiche cite plusieurs marques dans le même champ, elle est
      rattachée à la première reconnue. Le cas est rare (une poignée de
      fiches) mais il attribue un rappel à une enseigne sur deux ou trois.
    """
    df = df.copy()
    marques = df["marque_produit"].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
    marques = marques.where(~marques.str.lower().isin(MARQUES_VIDES))
    # `map` rend une colonne `object` : le contrat de données impose `string`.
    df["marque_produit"] = marques.map(rattache_enseigne, na_action="ignore").astype("string")
    return df


def decoupe_multivalues(serie: pd.Series) -> pd.Series:
    """Transforme une colonne « a|b|c » en colonne de listes, vides si absente."""
    decoupee = serie.fillna("").astype(str).str.split(SEPARATEUR)
    return decoupee.map(lambda valeurs: [v.strip() for v in valeurs if v.strip()])


def extrait_drapeaux(df: pd.DataFrame) -> pd.DataFrame:
    """Transforme les champs métier multivalués en booléens nommés.

    Ces champs sont vides pour les 2 192 fiches en `numero_version = 0` du
    fichier brut, dont 1 954 subsistent après le filtre de période.

    La coïncidence est exacte pour quatre d'entre eux : conduites à tenir,
    modalités de compensation, nature juridique et zone géographique sont
    vides sur exactement les mêmes lignes. `distributeurs` en compte deux de
    plus, qui portent la chaîne littérale « none » hors version 0. Ces deux
    lignes ne changent aucun indicateur, mais écrire que les cinq champs
    coïncident serait inexact.

    `fiche_complete` marque ces lignes, et les booléens y restent nuls plutôt
    que faux : une fiche sans information n'est pas une fiche sans
    remboursement.
    """
    df = df.copy()
    df["fiche_complete"] = df["numero_version"].astype(str) != "0"
    complete = df["fiche_complete"]

    conduites = df["conduites_a_tenir_par_le_consommateur"].astype("string").str.lower()
    compensation = df["modalites_de_compensation"].astype("string").str.lower()
    drapeaux = {
        "a_rapporter": conduites.str.contains("rapporter", na=False),
        "a_detruire": conduites.str.contains("détruire", na=False),
        "a_contacter": conduites.str.contains("contacter", na=False),
        "rembourse": compensation.str.contains("remboursement", na=False),
        "echange": compensation.str.contains("echange", na=False),
        "repare": compensation.str.contains("réparation", na=False),
    }
    for nom, valeurs in drapeaux.items():
        df[nom] = valeurs.where(complete).astype("boolean")

    zone = df["zone_geographique_de_vente"].astype("string").str.lower()
    nationale = zone.str.contains("france entière", na=False)
    df["zone_nationale"] = nationale.where(complete).astype("boolean")
    df["zones"] = decoupe_multivalues(df["zone_geographique_de_vente"].where(~nationale))

    df["nature_juridique_rappel"] = df["nature_juridique_rappel"].where(complete).astype("category")
    df["risques"] = decoupe_multivalues(df["risques_encourus"])
    return df


def joint_produits(fiches: pd.DataFrame, produits: pd.DataFrame, rapport: dict | None = None) -> pd.DataFrame:
    """Rattache à chaque fiche le nombre de produits à code-barres (EF-06).

    Clé : `numero_fiche` + `numero_version`. Structure mesurée le 18/11 :
    12 664 clés communes, 6 599 fiches sans aucun produit (34,3 %), zéro
    produit orphelin, et jusqu'à 88 produits pour une même fiche.

    La jointure est faite sur un **agrégat** et non ligne à ligne, pour deux
    raisons déjà mesurées : une jointure interne perdrait un tiers des rappels
    (ANO-01), et une jointure gauche multiplierait les lignes jusqu'à 88 pour
    une fiche (ANO-02), faussant tout comptage fait ensuite. La table garde
    donc une ligne par fiche, et gagne deux colonnes.

    Le volume est contrôlé avant et après : un `merge` dont on n'a pas vérifié
    le nombre de lignes n'est pas un merge contrôlé.
    """
    avant = len(fiches)
    compte = (
        produits.groupby(["numero_fiche", "numero_version"], observed=True)
        .size()
        .rename("nb_produits_gtin")
        .reset_index()
    )
    orphelins = len(compte.merge(
        fiches[["numero_fiche", "numero_version"]],
        on=["numero_fiche", "numero_version"],
        how="left",
        indicator=True,
    ).query("_merge == 'left_only'"))

    jointe = fiches.merge(compte, on=["numero_fiche", "numero_version"], how="left")
    if len(jointe) != avant:
        raise ValueError(
            f"la jointure a changé le nombre de lignes : {avant} -> {len(jointe)}. "
            "La clé n'est pas unique côté produits, revoir l'agrégat."
        )
    jointe["nb_produits_gtin"] = jointe["nb_produits_gtin"].fillna(0).astype("Int32")
    jointe["a_code_barres"] = jointe["nb_produits_gtin"] > 0
    if rapport is not None:
        rapport["produits_orphelins"] = orphelins
        rapport["cles_communes"] = int((jointe["nb_produits_gtin"] > 0).sum())
    return jointe


COLONNES_FINALES = [
    "numero_fiche", "date_publication", "annee", "mois",
    "categorie_produit", "sous_categorie_produit", "marque_produit",
    "risques", "nature_juridique_rappel",
    "rembourse", "echange", "repare",
    "a_rapporter", "a_detruire", "a_contacter",
    "zone_nationale", "zones",
    "date_fin_commercialisation", "delai_rappel_jours",
    "nb_produits_gtin", "a_code_barres", "fiche_complete",
]


def construit_table(fiches: pd.DataFrame, produits: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Enchaîne les étapes et rend la table au schéma du contrat, avec son rapport.

    Le rapport est renvoyé explicitement et non porté par `DataFrame.attrs` :
    les attrs ne survivent ni à `.copy()` ni à `merge`, et le compteur de
    délais hors domaine est revenu à zéro en silence au premier essai. Un
    contrôle qui affiche zéro parce qu'il s'est perdu est pire qu'absent.
    """
    rapport: dict = {}
    controle_unicite_fiches(fiches)
    table = type_dates(fiches, rapport)
    table = normalise_marques(table)
    table = extrait_drapeaux(table)
    table = joint_produits(table, produits, rapport)

    rapport["fiches_ecartees"] = int((table["annee"] < PREMIERE_ANNEE).sum())
    table = table[table["annee"] >= PREMIERE_ANNEE].copy()

    for colonne in ("categorie_produit", "sous_categorie_produit"):
        table[colonne] = table[colonne].astype("category")
    table["numero_fiche"] = table["numero_fiche"].astype("string")

    manquantes = [c for c in COLONNES_FINALES if c not in table.columns]
    if manquantes:
        raise ValueError(f"colonnes absentes de la table finale : {manquantes}")
    return table[COLONNES_FINALES].reset_index(drop=True), rapport


def main() -> int:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    fiches = renomme_colonnes(charge_brut("fiches"))
    produits = renomme_colonnes(charge_brut("produits"))
    print(f"fiches   : {fiches.shape[0]} lignes, {fiches.shape[1]} colonnes")
    print(f"produits : {produits.shape[0]} lignes, {produits.shape[1]} colonnes")

    table, rapport = construit_table(fiches, produits)

    print(f"\nécartées hors période (< {PREMIERE_ANNEE}) : {rapport['fiches_ecartees']}")
    print(f"dates de fin de vente absentes           : {rapport['dates_fin_absentes']}")
    print(f"délais hors domaine mis à nul            : {rapport['delais_hors_domaine']}")
    print(f"produits orphelins (attendu 0)           : {rapport['produits_orphelins']}")
    print(f"fiches sans données métier               : {int((~table['fiche_complete']).sum())}")
    print(f"fiches sans produit à code-barres        : {int((~table['a_code_barres']).sum())}")
    print(f"marques mises à nul                      : {int(table['marque_produit'].isna().sum())}")

    table.to_parquet(TABLE_NETTOYEE, index=False)
    print(f"\n{TABLE_NETTOYEE.relative_to(RACINE)} écrit : {len(table)} lignes, {len(table.columns)} colonnes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
