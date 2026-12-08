"""Tests du pattern Observer : le comptoir prévient ses observateurs."""

from cafe.boissons import Cafe, Chantilly, Miel
from cafe.clients import Client
from cafe.services import ScoreAvecBonus
from cafe.comptoir import (
    CLIENT_ARRIVE,
    CLIENT_PARTI,
    CLIENT_SERVI,
    MAUVAISE_BOISSON,
    Caisse, 
    Comptoir,
    Journal,
    ObservateurComptoir,
)


class Espion(ObservateurComptoir):
    """Faux observateur qui retient tous les événements reçus."""

    def __init__(self):
        self.evenements = []

    def notifier(self, evenement, client):
        self.evenements.append((evenement, client.nom))


def nouveau_comptoir():
    comptoir = Comptoir()
    espion = Espion()
    comptoir.abonner(espion)
    return comptoir, espion


def test_accueillir_previent_les_observateurs():
    comptoir, espion = nouveau_comptoir()
    comptoir.accueillir(Client("Alice", "latte"))
    assert espion.evenements == [(CLIENT_ARRIVE, "Alice")]
    assert comptoir.client_actuel.nom == "Alice"


def test_servir_la_bonne_boisson():
    comptoir, espion = nouveau_comptoir()
    comptoir.accueillir(Client("Alice", "latte"))
    assert comptoir.servir("latte") is True
    assert (CLIENT_SERVI, "Alice") in espion.evenements
    assert comptoir.client_actuel is None


def test_servir_une_vraie_boisson_decoree():
    # Le client veut un café + miel + chantilly ; l'ordre des suppléments ne compte pas.
    comptoir, _ = nouveau_comptoir()
    comptoir.accueillir(Client("Alice", Chantilly(Miel(Cafe()))))
    assert comptoir.servir(Miel(Chantilly(Cafe()))) is True


def test_servir_une_boisson_avec_un_supplement_manquant():
    comptoir, _ = nouveau_comptoir()
    comptoir.accueillir(Client("Alice", Chantilly(Cafe())))
    assert comptoir.servir(Cafe()) is False


def test_caisse_utilise_la_strategie_de_score_injectee():
    comptoir = Comptoir()
    caisse = Caisse(ScoreAvecBonus())  # 10 + 2 * patience restante
    comptoir.abonner(caisse)
    comptoir.accueillir(Client("Alice", "latte", patience=6))
    comptoir.servir("latte")
    assert caisse.points == 10 + 2 * 6 + 2  # + pourboire du client content


def test_mauvaise_boisson_le_client_reste():
    comptoir, espion = nouveau_comptoir()
    comptoir.accueillir(Client("Alice", "latte", patience=6))
    assert comptoir.servir("espresso") is False
    assert (MAUVAISE_BOISSON, "Alice") in espion.evenements
    assert comptoir.client_actuel.nom == "Alice"


def test_mauvaise_boisson_de_trop_le_client_part():
    comptoir, espion = nouveau_comptoir()
    comptoir.accueillir(Client("Alice", "latte", patience=2))
    comptoir.servir("espresso")
    assert espion.evenements[-2:] == [(MAUVAISE_BOISSON, "Alice"), (CLIENT_PARTI, "Alice")]
    assert comptoir.client_actuel is None


def test_servir_sans_client_ne_fait_rien():
    comptoir, espion = nouveau_comptoir()
    assert comptoir.servir("latte") is False
    assert espion.evenements == []


def test_faire_patienter_retire_les_clients_partis():
    comptoir, espion = nouveau_comptoir()
    comptoir.accueillir(Client("Alice", "latte", patience=1))
    comptoir.accueillir(Client("Bob", "mocha", patience=5))
    comptoir.faire_patienter()
    assert (CLIENT_PARTI, "Alice") in espion.evenements
    assert [c.nom for c in comptoir.clients_en_attente] == ["Bob"]


def test_desabonner_coupe_les_notifications():
    comptoir, espion = nouveau_comptoir()
    comptoir.desabonner(espion)
    comptoir.accueillir(Client("Alice", "latte"))
    assert espion.evenements == []


def test_abonner_deux_fois_ne_notifie_qu_une_fois():
    comptoir, espion = nouveau_comptoir()
    comptoir.abonner(espion)
    comptoir.accueillir(Client("Alice", "latte"))
    assert len(espion.evenements) == 1


def test_caisse_compte_les_points_et_les_clients():
    comptoir = Comptoir()
    caisse = Caisse()
    comptoir.abonner(caisse)

    comptoir.accueillir(Client("Alice", "latte"))           # servie contente : 10 + 2
    comptoir.servir("latte")
    comptoir.accueillir(Client("Bob", "mocha", patience=1))  # part sans être servi
    comptoir.faire_patienter()

    assert caisse.points == 12
    assert caisse.clients_servis == 1
    assert caisse.clients_perdus == 1


def test_journal_ecrit_un_message_par_evenement():
    messages = []
    comptoir = Comptoir()
    comptoir.abonner(Journal(ecrire=messages.append))  # on injecte la fonction d'écriture

    comptoir.accueillir(Client("Alice", "latte"))
    comptoir.servir("latte")

    assert len(messages) == 2
    assert "Alice" in messages[0] and "latte" in messages[0]
    assert "servi" in messages[1]
