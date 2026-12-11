
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.cleaning import construit_table, COLONNES_FINALES

from src.cleaning import (
    controle_unicite_fiches,
    decoupe_multivalues,
    extrait_drapeaux,
    joint_produits,
    normalise_marques,
    renomme_colonnes,
    type_dates,
)


def test_controle_unicite_fiches_valide():
    df = pd.DataFrame({"numero_fiche": ["A", "B", "C"]})
    assert controle_unicite_fiches(df) is None


def test_controle_unicite_fiches_doublon():
    df = pd.DataFrame({"numero_fiche": ["A", "A", "B"]})
    with pytest.raises(ValueError):
        controle_unicite_fiches(df)


def test_renomme_colonnes():
    df = pd.DataFrame({"date_date_fin_commercialisation": ["2021-01-01"]})
    resultat = renomme_colonnes(df)
    assert "date_fin_commercialisation" in resultat.columns


def test_decoupe_multivalues():
    serie = pd.Series(["France|Belgique", "Paris | Lyon", None, ""])
    resultat = decoupe_multivalues(serie)

    assert resultat.iloc[0] == ["France", "Belgique"]
    assert resultat.iloc[1] == ["Paris", "Lyon"]
    assert resultat.iloc[2] == []
    assert resultat.iloc[3] == []


def test_normalise_marques():
    df = pd.DataFrame(
        {"marque_produit": ["  BOSS  ", "sans marque", "/", "Nike"]}
    )
    resultat = normalise_marques(df)

    assert resultat["marque_produit"].iloc[0] == "BOSS"
    assert pd.isna(resultat["marque_produit"].iloc[1])
    assert pd.isna(resultat["marque_produit"].iloc[2])
    assert resultat["marque_produit"].iloc[3] == "Nike"


def test_type_dates_delai_valide():
    df = pd.DataFrame(
        {
            "date_publication": ["2022-01-11T00:00:00+00:00"],
            "date_debut_commercialisation": ["2021-01-01"],
            "date_fin_commercialisation": ["2022-01-01"],
        }
    )

    resultat = type_dates(df)

    assert resultat["delai_rappel_jours"].iloc[0] == 10
    assert resultat["annee"].iloc[0] == 2022
    assert resultat["mois"].iloc[0] == "2022-01"


def test_type_dates_delai_negatif_mis_a_nul():
    df = pd.DataFrame(
        {
            "date_publication": ["2022-01-01"],
            "date_debut_commercialisation": ["2022-02-01"],
            "date_fin_commercialisation": ["2022-02-01"],
        }
    )

    resultat = type_dates(df)

    assert pd.isna(resultat["delai_rappel_jours"].iloc[0])

from src.cleaning import extrait_drapeaux


def test_extrait_drapeaux_indicateurs():
    df = pd.DataFrame(
        {
            "numero_version": ["1"],
            "conduites_a_tenir_par_le_consommateur": [
                "rapporter|détruire|contacter"
            ],
            "modalites_de_compensation": [
                "remboursement|echange|réparation"
            ],
            "zone_geographique_de_vente": ["France entière"],
            "nature_juridique_rappel": ["volontaire"],
            "risques_encourus": ["blessure|brûlure"],
        }
    )

    resultat = extrait_drapeaux(df)

    assert resultat["a_rapporter"].iloc[0] == True
    assert resultat["a_detruire"].iloc[0] == True
    assert resultat["a_contacter"].iloc[0] == True
    assert resultat["rembourse"].iloc[0] == True
    assert resultat["echange"].iloc[0] == True
    assert resultat["repare"].iloc[0] == True
    assert resultat["zone_nationale"].iloc[0] == True
    assert resultat["zones"].iloc[0] == []
    assert resultat["risques"].iloc[0] == ["blessure", "brûlure"]


def test_extrait_drapeaux_fiche_incomplete():
    df = pd.DataFrame(
        {
            "numero_version": ["0"],
            "conduites_a_tenir_par_le_consommateur": [None],
            "modalites_de_compensation": [None],
            "zone_geographique_de_vente": [None],
            "nature_juridique_rappel": [None],
            "risques_encourus": [None],
        }
    )

    resultat = extrait_drapeaux(df)

    assert resultat["fiche_complete"].iloc[0] == False
    assert pd.isna(resultat["a_rapporter"].iloc[0])
    assert pd.isna(resultat["rembourse"].iloc[0])
    assert pd.isna(resultat["zone_nationale"].iloc[0])


def test_joint_produits_jointure_normale():
    fiches = pd.DataFrame(
        {
            "numero_fiche": ["A", "B"],
            "numero_version": ["1", "1"],
        }
    )

    produits = pd.DataFrame(
        {
            "numero_fiche": ["A", "A", "B"],
            "numero_version": ["1", "1", "1"],
        }
    )

    rapport = {}
    resultat = joint_produits(fiches, produits, rapport)

    assert len(resultat) == 2
    assert resultat["nb_produits_gtin"].tolist() == [2, 1]
    assert resultat["a_code_barres"].tolist() == [True, True]
    assert rapport["produits_orphelins"] == 0
    assert rapport["cles_communes"] == 2


def test_joint_produits_fiche_sans_produit():
    fiches = pd.DataFrame(
        {
            "numero_fiche": ["A", "B"],
            "numero_version": ["1", "1"],
        }
    )

    produits = pd.DataFrame(
        {
            "numero_fiche": ["A"],
            "numero_version": ["1"],
        }
    )

    resultat = joint_produits(fiches, produits)

    assert len(resultat) == 2
    assert resultat["nb_produits_gtin"].tolist() == [1, 0]
    assert resultat["a_code_barres"].tolist() == [True, False]


def test_joint_produits_produit_orphelin():
    fiches = pd.DataFrame(
        {
            "numero_fiche": ["A"],
            "numero_version": ["1"],
        }
    )

    produits = pd.DataFrame(
        {
            "numero_fiche": ["Z"],
            "numero_version": ["1"],
        }
    )

    rapport = {}
    resultat = joint_produits(fiches, produits, rapport)

    assert len(resultat) == 1
    assert resultat["nb_produits_gtin"].iloc[0] == 0
    assert rapport["produits_orphelins"] == 1
    assert rapport["cles_communes"] == 0

def test_construit_table_schema_final():
    fiches = pd.DataFrame({
        "numero_fiche": ["A"],
        "numero_version": ["1"],
        "date_publication": ["2024-01-15T10:00:00+01:00"],
        "date_debut_commercialisation": ["2023-01-01"],
        "date_fin_commercialisation": ["2024-01-10"],
        "categorie_produit": ["Alimentaire"],
        "sous_categorie_produit": ["Produit"],
        "marque_produit": ["Marque A"],
        "risques_encourus": ["Risque"],
        "conduites_a_tenir_par_le_consommateur": ["Rapporter le produit"],
        "nature_juridique_rappel": ["Volontaire"],
        "modalites_de_compensation": ["Remboursement"],
        "modalites_de_rapport": ["Rapporter"],
        "zone_geographique_de_vente": ["France entière"],
        "numero_version": ["1"], 
    })

    produits = pd.DataFrame({
        "numero_fiche": ["A"],
        "numero_version": ["1"],
        "gtin": ["1234567890123"],
    })

    table, rapport = construit_table(fiches, produits)

    assert list(table.columns) == COLONNES_FINALES
    assert len(table) == 1
    assert table.loc[0, "numero_fiche"] == "A"
    assert table.loc[0, "annee"] == 2024
    assert table.loc[0, "nb_produits_gtin"] == 1
    assert table.loc[0, "a_code_barres"]
    assert rapport["produits_orphelins"] == 0

def test_charge_brut_fichier_absent(monkeypatch, tmp_path):
    from src import cleaning

    monkeypatch.setattr(cleaning, "RAW_DIR", tmp_path)

    with pytest.raises(FileNotFoundError, match="absent"):
        cleaning.charge_brut("fiches")

