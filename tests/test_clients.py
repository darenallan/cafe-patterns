"""Tests du pattern State : les humeurs du client."""

import pytest

from cafe.clients import Client, EtatContent, EtatImpatient, EtatParti, EtatServi

 
def test_un_client_arrive_content():
    client = Client("Alice", "latte", patience=6)
    assert isinstance(client.etat, EtatContent)
    assert client.humeur == "content"


def test_patience_invalide_refusee():
    with pytest.raises(ValueError):
        Client("Alice", "latte", patience=0)


def test_attendre_fait_perdre_un_point_de_patience():
    client = Client("Alice", "latte", patience=6)
    client.attendre()
    assert client.patience == 5
    assert client.humeur == "content"


def test_devient_impatient_a_la_moitie_de_sa_patience():
    client = Client("Alice", "latte", patience=6)
    for _ in range(3):  # 6 -> 3, c'est la moitié
        client.attendre()
    assert isinstance(client.etat, EtatImpatient)


def test_part_quand_la_patience_tombe_a_zero():
    client = Client("Alice", "latte", patience=4)
    for _ in range(4):
        client.attendre()
    assert isinstance(client.etat, EtatParti)
    assert client.est_parti
    assert client.a_fini


def test_bonne_boisson_quand_content_donne_un_pourboire():
    client = Client("Alice", "latte")
    assert client.recevoir("latte") is True
    assert isinstance(client.etat, EtatServi)
    assert client.pourboire == 2


def test_bonne_boisson_quand_impatient_sans_pourboire():
    client = Client("Alice", "latte", patience=2)
    client.attendre()  # 2 -> 1 : impatient
    assert client.humeur == "impatient"
    assert client.recevoir("latte") is True
    assert client.est_servi
    assert client.pourboire == 0


def test_mauvaise_boisson_coute_deux_points():
    client = Client("Alice", "latte", patience=6)
    assert client.recevoir("espresso") is False
    assert client.patience == 4
    assert not client.a_fini


def test_mauvaise_boisson_peut_faire_partir_le_client():
    client = Client("Alice", "latte", patience=2)
    client.recevoir("espresso")
    assert client.est_parti


def test_un_client_servi_ne_reagit_plus():
    client = Client("Alice", "latte", patience=6)
    client.recevoir("latte")
    client.attendre()
    assert client.patience == 6          # l'attente ne compte plus
    assert client.recevoir("latte") is False
    assert client.est_servi


def test_un_client_parti_ne_peut_plus_etre_servi():
    client = Client("Alice", "latte", patience=1)
    client.attendre()
    assert client.recevoir("latte") is False
    assert client.est_parti
