"""Tests des indicateurs."""

import pandas as pd

from src import indicators


# Feriel : test des rappels par mois
def test_rappels_par_mois():
    # Un petit tableau dont on connaît déjà la réponse.
    exemple = pd.DataFrame({
        "numero_fiche": ["A1", "A2", "A3"],
        "mois": ["2026-10", "2026-10", "2026-11"],
    })

    resultat = indicators.rappels_par_mois(exemple)

    assert list(resultat["mois"]) == ["2026-10", "2026-11"]
    assert list(resultat["rappels"]) == [2, 1]
    assert list(resultat["incomplet"]) == [False, True]


# Feriel : test des rappels par famille et par année (issue 26)
def test_categorie_par_annee():
    # 2025 : 2 rappels alimentation, 1 jouets. 2026 : 1 rappel alimentation.
    exemple = pd.DataFrame({
        "numero_fiche": ["A1", "A2", "A3", "A4"],
        "annee": [2025, 2025, 2025, 2026],
        "categorie_produit": [
            "alimentation", "alimentation", "jouets", "alimentation",
        ],
    })

    resultat = indicators.categorie_par_annee(exemple)

    assert list(resultat["rappels"]) == [2, 1, 1]
    assert list(resultat["part"]) == [66.7, 33.3, 100.0]


    # Feriel : test du délai de rappel par famille (issue 29)
def test_delai_par_categorie():
    # Alimentation : délais de 2, 4 et 60 jours. Jouets : 100 jours et un inconnu.
    exemple = pd.DataFrame({
        "numero_fiche": ["A1", "A2", "A3", "A4", "A5"],
        "categorie_produit": [
            "alimentation", "alimentation", "alimentation", "jouets", "jouets",
        ],
        "delai_rappel_jours": pd.array([2, 4, 60, 100, None], dtype="Int32"),
    })

    resultat = indicators.delai_par_categorie(exemple)

    assert list(resultat["rappels"]) == [3, 1]
    assert list(resultat["delai_median"]) == [4, 100]
    assert list(resultat["part_tardif"]) == [33.3, 100.0]


    # Feriel : test de la part de rappels tardifs par année (issue 33)
def test_part_tardif_par_annee():
    # 2025 : délais de 5 et 40 jours. 2026 : 50 jours et un inconnu.
    exemple = pd.DataFrame({
        "annee": [2025, 2025, 2026, 2026],
        "delai_rappel_jours": pd.array([5, 40, 50, None], dtype="Int32"),
    })

    resultat = indicators.part_tardif_par_annee(exemple)

    assert list(resultat["part_tardif"]) == [50.0, 100.0]

    # Feriel : test de la borne des délais aberrants (issue 17)
def test_borne_delai_aberrant():
    # Délais : 0, 10, 20, 30, 40 et un inconnu. Q1 = 10, Q3 = 30.
    exemple = pd.DataFrame({
        "delai_rappel_jours": pd.array([0, 10, 20, 30, 40, None], dtype="Int32"),
    })

    resultat = indicators.borne_delai_aberrant(exemple)

    assert resultat == 60

    # Feriel : test du comptage des textes différents (issues 27 et 28)
def test_texte_libre():
    # 4 fiches : deux fois "listeria", une fois "verre", une case vide.
    exemple = pd.DataFrame({"motif": ["listeria", "listeria", "verre", None]})

    resultat = indicators.texte_libre(exemple, "motif")

    assert resultat == {"differents": 2, "vides": 1}