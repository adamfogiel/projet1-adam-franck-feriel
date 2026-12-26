"""Tests du regroupement des graphies de marques (ANO-07 de la branche Lot B)."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.cleaning import (
    GROUPES_MARQUES,
    HOMONYMES,
    normalise_marques,
    rattache_enseigne,
)


def _normalise(*valeurs):
    """Passe des mentions brutes dans normalise_marques et rend la colonne."""
    return normalise_marques(pd.DataFrame({"marque_produit": list(valeurs)}))["marque_produit"]


@pytest.mark.parametrize(
    ("mention", "attendu"),
    [
        ("carrefour bio", "carrefour"),
        ("filière qualité carrefour", "carrefour"),
        ("e.leclerc morlaix", "leclerc"),
        ("centre e. leclerc de gouesnou", "leclerc"),
        ("intermarche", "intermarché"),
        ("intermarché auch", "intermarché"),
        ("supermarches match", "supermarché match"),
        ("match", "supermarché match"),
        ("mercedes- benz", "mercedes-benz"),
        ("citroen", "citroën"),
        ("citroën", "citroën"),
        ("u", "système u"),
        ("u saveurs", "système u"),
        ("systeme u bio", "système u"),
        ("super u vertou", "système u"),
    ],
)
def test_variantes_rattachees(mention, attendu):
    assert rattache_enseigne(mention) == attendu


@pytest.mark.parametrize(
    "mention",
    [
        "domaine picard",
        "ficelle picarde",
        "coraya",
        "realdiet",
        "baruffaldi",
        "comforder",
        "cornetto",
        "u pecurinu",
        "ghisoni u fium'orbu",
        "adelie",
    ],
)
def test_faux_amis_et_marques_inconnues_inchanges(mention):
    assert rattache_enseigne(mention) == mention


def test_picard_surgeles_reste_reconnu():
    assert rattache_enseigne("picard") == "picard"


def test_homonyme_n_empeche_pas_une_autre_enseigne():
    assert rattache_enseigne("domaine picard / carrefour") == "carrefour"


def test_homonymes_designent_des_groupes_existants():
    """Une clé mal orthographiée rendrait l'exclusion muette."""
    assert set(HOMONYMES) <= set(GROUPES_MARQUES)


def test_domaine_picard_dans_normalise_marques():
    assert _normalise("  domaine   picard ", "picard").tolist() == ["domaine picard", "picard"]


def test_regroupement_idempotent():
    for nom in [*GROUPES_MARQUES, "système u"]:
        assert rattache_enseigne(nom) == nom


@pytest.mark.parametrize(
    "valeurs",
    [
        ("carrefour bio", "adelie", None),
        ("carrefour bio", "adelie"),
        ("sans marque", "/", None),
    ],
    ids=["avec nuls", "sans nul", "tout nul"],
)
def test_type_string_du_contrat(valeurs):
    """Le contrat impose `string`, que `map` seul transformait en `object`."""
    assert _normalise(*valeurs).dtype == pd.StringDtype()


def test_type_string_conserve_apres_parquet(tmp_path):
    chemin = tmp_path / "marques.parquet"
    _normalise("carrefour bio", None).to_frame().to_parquet(chemin, index=False)
    relu = pd.read_parquet(chemin)["marque_produit"]

    assert relu.dtype == pd.StringDtype()
    assert relu.iloc[0] == "carrefour"
    assert pd.isna(relu.iloc[1])


def test_mentions_vides_restent_nulles():
    assert _normalise("sans marque", "/", "-", "", None).isna().all()


@pytest.mark.parametrize(
    ("mention", "attendu"),
    [
        ("citroen, peugeot", "peugeot"),
        ("kermaree / su / carrefour / intermarche", "carrefour"),
        ("casino, franprix, leader price, monoprix", "casino"),
    ],
)
def test_multimarques_comportement_provisoire(mention, attendu):
    """Constat, pas décision : l'ordre de GROUPES_MARQUES tranche aujourd'hui.

    La règle attend une validation de l'équipe. Ce test signale tout changement
    involontaire d'ici là, et sera à réécrire avec la règle retenue.
    """
    assert rattache_enseigne(mention) == attendu
