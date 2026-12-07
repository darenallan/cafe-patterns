"""Les clients du café et leur humeur.

Pattern utilisé : STATE (État).

Un client passe par plusieurs humeurs pendant qu'il attend sa boisson :

    Content  --(patience à moitié)-->  Impatient  --(patience à 0)-->  Parti
       |                                   |
       +------(bonne boisson)------> Servi <------(bonne boisson)------+

Au lieu d'écrire de gros "if humeur == ... elif ..." dans la classe Client,
chaque humeur est une petite classe qui sait :
  - ce qui se passe quand le client attend un tour de plus ;
  - ce qui se passe quand on lui donne une boisson ;
  - quel pourboire il laisse s'il est servi.
Le Client garde juste une référence vers son état actuel et lui délègue le travail.
"""

from abc import ABC, abstractmethod


# ---------------------------------------------------------------------------
# L'interface commune à tous les états
# ---------------------------------------------------------------------------
class EtatClient(ABC):
    """Une humeur du client. Chaque sous-classe décide de son comportement."""

    nom = "?"  # nom lisible de l'état (pour l'affichage et les tests)

    @abstractmethod
    def attendre(self, client: "Client") -> None:
        """Le client attend un tour de plus sans être servi."""

    @abstractmethod
    def recevoir(self, client: "Client", nom_boisson: str) -> bool:
        """On donne une boisson au client. Renvoie True si c'était la bonne."""

    def est_termine(self) -> bool:
        """True si le client a fini (servi ou parti) : il ne réagit plus."""
        return False


# ---------------------------------------------------------------------------
# Base des états "en attente" (Content et Impatient se ressemblent beaucoup)
# ---------------------------------------------------------------------------
class _EtatEnAttente(EtatClient):
    """Code commun aux deux états où le client attend encore sa boisson."""

    pourboire = 0  # pourboire laissé si le client est servi dans cet état

    def attendre(self, client: "Client") -> None:
        # Chaque tour d'attente coûte 1 point de patience.
        self._perdre_patience(client, 1)

    def recevoir(self, client: "Client", nom_boisson: str) -> bool:
        if nom_boisson == client.commande:
            # Bonne boisson : le client paie le pourboire de son humeur actuelle.
            client.pourboire = self.pourboire
            client.changer_etat(EtatServi())
            return True
        # Mauvaise boisson : le client s'agace, il perd 2 points de patience.
        self._perdre_patience(client, 2)
        return False

    def _perdre_patience(self, client: "Client", points: int) -> None:
        client.patience = max(0, client.patience - points)
        self.verifier_patience(client)

    @abstractmethod
    def verifier_patience(self, client: "Client") -> None:
        """Chaque état décide lui-même vers quel état passer selon la patience."""


# ---------------------------------------------------------------------------
# Les états concrets
# ---------------------------------------------------------------------------
class EtatContent(_EtatEnAttente):
    """Le client vient d'arriver, il est de bonne humeur."""

    nom = "content"
    pourboire = 2

    def verifier_patience(self, client: "Client") -> None:
        if client.patience == 0:
            client.changer_etat(EtatParti())
        elif client.patience <= client.patience_max // 2:
            client.changer_etat(EtatImpatient())


class EtatImpatient(_EtatEnAttente):
    """Le client a trop attendu : il paiera encore, mais sans pourboire."""

    nom = "impatient"
    pourboire = 0

    def verifier_patience(self, client: "Client") -> None:
        if client.patience == 0:
            client.changer_etat(EtatParti())


class EtatServi(EtatClient):
    """Le client a reçu sa boisson. État final : il ne réagit plus."""

    nom = "servi"

    def attendre(self, client: "Client") -> None:
        pass  # déjà servi, l'attente ne le concerne plus

    def recevoir(self, client: "Client", nom_boisson: str) -> bool:
        return False  # il a déjà sa boisson

    def est_termine(self) -> bool:
        return True


class EtatParti(EtatClient):
    """Le client est parti furieux. État final : il ne réagit plus."""

    nom = "parti"

    def attendre(self, client: "Client") -> None:
        pass  # il n'est plus là

    def recevoir(self, client: "Client", nom_boisson: str) -> bool:
        return False  # trop tard !

    def est_termine(self) -> bool:
        return True


# ---------------------------------------------------------------------------
# Le client (le "contexte" du pattern State)
# ---------------------------------------------------------------------------
class Client:
    """Un client qui commande une boisson et attend d'être servi."""

    def __init__(self, nom: str, commande: str, patience: int = 6) -> None:
        if patience <= 0:
            raise ValueError("La patience doit être positive.")
        self.nom = nom
        self.commande = commande        # nom de la boisson voulue, ex. "cappuccino"
        self.patience = patience        # points de patience restants
        self.patience_max = patience    # patience de départ (sert à calculer la moitié)
        self.pourboire = 0              # rempli par l'état au moment où il est servi
        self.etat: EtatClient = EtatContent()  # tout client arrive content

    # --- utilisé par les états pour faire avancer le client -----------------
    def changer_etat(self, nouvel_etat: EtatClient) -> None:
        self.etat = nouvel_etat

    # --- actions : le client délègue tout à son état actuel -----------------
    def attendre(self) -> None:
        """Un tour passe sans que le client soit servi."""
        self.etat.attendre(self)

    def recevoir(self, nom_boisson: str) -> bool:
        """On sert une boisson au client. Renvoie True si c'est la bonne."""
        return self.etat.recevoir(self, nom_boisson)

    # --- petites questions pratiques ----------------------------------------
    @property
    def humeur(self) -> str:
        return self.etat.nom

    @property
    def est_servi(self) -> bool:
        return isinstance(self.etat, EtatServi)

    @property
    def est_parti(self) -> bool:
        return isinstance(self.etat, EtatParti)

    @property
    def a_fini(self) -> bool:
        return self.etat.est_termine()

    def __repr__(self) -> str:
        return f"Client({self.nom!r}, veut {self.commande!r}, {self.humeur}, patience={self.patience})"
