"""Tests du pattern Strategy : le calcul du score."""

from cafe.boissons import Cafe
from cafe.clients import Client
from cafe.comptoir import Caisse, Comptoir
from cafe.services import ScoreAvecBonus, ScoreFixe, StrategieScore


def test_score_fixe_donne_toujours_10():
    client = Client("Alice", Cafe(), patience=6)
    assert ScoreFixe().calculer(client) == 10
    client.patience = 1
    assert ScoreFixe().calculer(client) == 10


def test_score_avec_bonus_depend_de_la_patience():
    client = Client("Alice", Cafe(), patience=6)
    assert ScoreAvecBonus().calculer(client) == 10 + 2 * 6
    client.patience = 1
    assert ScoreAvecBonus().calculer(client) == 10 + 2 * 1


def test_la_caisse_utilise_score_fixe_par_defaut():
    comptoir = Comptoir()
    caisse = Caisse()
    comptoir.abonner(caisse)
    comptoir.accueillir(Client("Alice", Cafe(), patience=6))
    comptoir.servir(Cafe())
    assert caisse.points == 10 + 2  # 10 points + pourboire du client content


def test_on_peut_donner_sa_propre_strategie_a_la_caisse():
    class ScoreDouble(StrategieScore):
        def calculer(self, client):
            return 20

    comptoir = Comptoir()
    caisse = Caisse(ScoreDouble())
    comptoir.abonner(caisse)
    comptoir.accueillir(Client("Alice", Cafe(), patience=6))
    comptoir.servir(Cafe())
    assert caisse.points == 20 + 2
