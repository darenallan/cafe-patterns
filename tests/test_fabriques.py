"""Tests des patterns de création : Builder et fabrique simple."""

import random

import pytest

from cafe.boissons import Cafe, Chantilly, Epices, Miel, The
from cafe.clients import Client
from cafe.fabriques import BoissonBuilder, FabriqueClients


# --- Builder -----------------------------------------------------------------
def test_builder_construit_une_boisson_simple():
    assert BoissonBuilder().base("thé").construire() == The()


def test_builder_enchaine_les_supplements():
    boisson = BoissonBuilder().base("café").ajouter("miel").ajouter("chantilly").construire()
    assert boisson == Chantilly(Miel(Cafe()))
    assert boisson.ingredients() == ["café", "miel", "chantilly"]


def test_builder_sans_base_refuse_de_construire():
    with pytest.raises(ValueError):
        BoissonBuilder().construire()


def test_builder_refuse_un_ingredient_inconnu():
    with pytest.raises(ValueError):
        BoissonBuilder().base("soda")
    with pytest.raises(ValueError):
        BoissonBuilder().base("café").ajouter("ketchup")


def test_builder_limite_le_nombre_de_supplements():
    builder = BoissonBuilder().base("lait")
    for _ in range(4):
        builder.ajouter("miel")
    with pytest.raises(ValueError):
        builder.construire()


def test_depuis_texte_accepte_les_mots_sans_accents():
    assert BoissonBuilder.depuis_texte("the epices") == Epices(The())
    assert BoissonBuilder.depuis_texte("Café + Miel") == Miel(Cafe())


def test_depuis_texte_vide_refuse():
    with pytest.raises(ValueError):
        BoissonBuilder.depuis_texte("   ")


# --- Fabrique de clients -------------------------------------------------------
def test_fabrique_cree_un_client_avec_une_commande():
    fabrique = FabriqueClients(hasard=random.Random(1), patience=4)
    client = fabrique.creer()
    assert isinstance(client, Client)
    assert client.patience == 4
    assert client.commande.nom_base in ("café", "thé", "lait")
    assert len(client.commande.supplements) <= 2


def test_fabrique_reproductible_avec_la_meme_graine():
    a = FabriqueClients(hasard=random.Random(42))
    b = FabriqueClients(hasard=random.Random(42))
    for _ in range(5):
        ca, cb = a.creer(), b.creer()
        assert ca.nom == cb.nom
        assert ca.commande == cb.commande
