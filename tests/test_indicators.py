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