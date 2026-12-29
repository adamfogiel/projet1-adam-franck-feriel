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