"""Le comptoir du café : la file de clients et ceux qui surveillent ce qui s'y passe.

Pattern utilisé : OBSERVER (Observateur).

Quand un client est servi, se trompe de boisson ou part, plusieurs parties
du jeu doivent réagir : la caisse compte les points, le journal affiche un
message... Le Comptoir ne connaît aucune de ces classes en détail : il garde
une liste d'"observateurs" et les prévient tous avec la même méthode notifier().

Pour ajouter une nouvelle réaction (un son, des succès, une jauge de réputation),
il suffit d'écrire un nouvel observateur et de l'abonner : le Comptoir ne change pas.
"""

from abc import ABC, abstractmethod
from collections import deque
from typing import Callable

from cafe.clients import Client

# Les noms des événements envoyés aux observateurs
CLIENT_ARRIVE = "client_arrive"
CLIENT_SERVI = "client_servi"
MAUVAISE_BOISSON = "mauvaise_boisson"
CLIENT_PARTI = "client_parti"


# ---------------------------------------------------------------------------
# L'interface des observateurs
# ---------------------------------------------------------------------------
class ObservateurComptoir(ABC):
    """Tout objet qui veut être prévenu de ce qui se passe au comptoir."""

    @abstractmethod
    def notifier(self, evenement: str, client: Client) -> None:
        """Appelée par le Comptoir à chaque événement."""


# ---------------------------------------------------------------------------
# Le sujet observé : le Comptoir
# ---------------------------------------------------------------------------
class Comptoir:
    """Gère la file des clients et prévient les observateurs."""

    def __init__(self) -> None:
        self._observateurs: list[ObservateurComptoir] = []
        self._file: deque[Client] = deque()  # le premier de la file est servi en premier

    # --- gestion des abonnements -------------------------------------------
    def abonner(self, observateur: ObservateurComptoir) -> None:
        if observateur not in self._observateurs:
            self._observateurs.append(observateur)

    def desabonner(self, observateur: ObservateurComptoir) -> None:
        if observateur in self._observateurs:
            self._observateurs.remove(observateur)

    def _prevenir(self, evenement: str, client: Client) -> None:
        """Envoie l'événement à tous les observateurs abonnés."""
        for observateur in self._observateurs:
            observateur.notifier(evenement, client)

    # --- la file de clients --------------------------------------------------
    def accueillir(self, client: Client) -> None:
        """Un nouveau client entre et fait la queue."""
        self._file.append(client)
        self._prevenir(CLIENT_ARRIVE, client)

    @property
    def client_actuel(self) -> Client | None:
        """Le client devant le comptoir (None s'il n'y a personne)."""
        return self._file[0] if self._file else None

    @property
    def clients_en_attente(self) -> list[Client]:
        return list(self._file)

    # --- les actions du jeu --------------------------------------------------
    def servir(self, boisson) -> bool:
        """Donne une boisson au client actuel. Renvoie True si c'était la bonne.

        `boisson` peut être un simple texte ("cappuccino") ou n'importe quel
        objet qui possède un attribut `nom` (par exemple une boisson construite
        dans boissons.py).
        """
        client = self.client_actuel
        if client is None:
            return False

        nom_boisson = getattr(boisson, "nom", boisson)
        reussi = client.recevoir(nom_boisson)

        if reussi:
            self._file.popleft()
            self._prevenir(CLIENT_SERVI, client)
        else:
            self._prevenir(MAUVAISE_BOISSON, client)
            if client.est_parti:  # la mauvaise boisson a pu être la goutte de trop
                self._file.popleft()
                self._prevenir(CLIENT_PARTI, client)
        return reussi

    def faire_patienter(self) -> None:
        """Un tour passe : tous les clients de la file perdent patience.

        Ceux qui n'ont plus de patience quittent la file.
        """
        for client in list(self._file):  # copie, car on retire pendant la boucle
            client.attendre()
            if client.est_parti:
                self._file.remove(client)
                self._prevenir(CLIENT_PARTI, client)


# ---------------------------------------------------------------------------
# Les observateurs concrets
# ---------------------------------------------------------------------------
class Caisse(ObservateurComptoir):
    """Compte le score : les points gagnés, les clients servis et perdus."""

    POINTS_PAR_CLIENT = 10

    def __init__(self) -> None:
        self.points = 0
        self.clients_servis = 0
        self.clients_perdus = 0

    def notifier(self, evenement: str, client: Client) -> None:
        if evenement == CLIENT_SERVI:
            self.clients_servis += 1
            self.points += self.POINTS_PAR_CLIENT + client.pourboire
        elif evenement == CLIENT_PARTI:
            self.clients_perdus += 1


class Journal(ObservateurComptoir):
    """Écrit une phrase pour chaque événement.

    La fonction d'écriture est injectée : print() par défaut pour le jeu,
    mais les tests peuvent passer une autre fonction pour récupérer les messages.
    """

    def __init__(self, ecrire: Callable[[str], None] = print) -> None:
        self._ecrire = ecrire

    def notifier(self, evenement: str, client: Client) -> None:
        messages = {
            CLIENT_ARRIVE: f"{client.nom} arrive et commande un {client.commande}.",
            CLIENT_SERVI: f"{client.nom} est servi ! (pourboire : {client.pourboire})",
            MAUVAISE_BOISSON: f"{client.nom} : « Ce n'est pas ce que j'ai commandé ! »",
            CLIENT_PARTI: f"{client.nom} en a assez et s'en va...",
        }
        if evenement in messages:
            self._ecrire(messages[evenement])
