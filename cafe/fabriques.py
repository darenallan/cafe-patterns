"""Création des boissons et des clients.

Patterns utilisés (famille CRÉATION) :

  - BUILDER : BoissonBuilder prépare une boisson pas à pas
        BoissonBuilder().base("café").ajouter("miel").construire()
    Chaque méthode renvoie self pour enchaîner les appels, et la validation
    se fait dans construire(). Le reste du jeu n'a pas à savoir qu'une boisson
    est en réalité une pile de décorateurs (Miel(Chantilly(Cafe()))).

  - FABRIQUE SIMPLE : FabriqueClients est la seule porte d'entrée pour créer
    un client avec une commande au hasard. Le générateur de hasard est injecté,
    ce qui rend les tests reproductibles.
"""

import random
import unicodedata

from cafe.boissons import BASES, SUPPLEMENTS, Boisson
from cafe.clients import Client


def _sans_accents(texte: str) -> str:
    """'Épices' -> 'epices' : le joueur peut taper avec ou sans accents."""
    decompose = unicodedata.normalize("NFD", texte.strip().lower())
    return "".join(c for c in decompose if unicodedata.category(c) != "Mn")


def _trouver(nom: str, catalogue: dict) -> str:
    """Retrouve le vrai nom d'un ingrédient dans un catalogue (BASES ou SUPPLEMENTS)."""
    for vrai_nom in catalogue:
        if _sans_accents(vrai_nom) == _sans_accents(nom):
            return vrai_nom
    raise ValueError(f"Ingrédient inconnu : {nom!r} (possibles : {', '.join(catalogue)})")


# ---------------------------------------------------------------------------
# BUILDER : préparer une boisson étape par étape
# ---------------------------------------------------------------------------
class BoissonBuilder:
    """Assemble une boisson : une base, puis des suppléments, puis construire()."""

    MAX_SUPPLEMENTS = 3

    def __init__(self) -> None:
        self._base: str | None = None
        self._supplements: list[str] = []

    def base(self, nom: str) -> "BoissonBuilder":
        """Choisit la boisson de base (café, thé, lait)."""
        self._base = _trouver(nom, BASES)
        return self  # renvoyer self permet d'enchaîner les appels

    def ajouter(self, nom: str) -> "BoissonBuilder":
        """Ajoute un supplément (miel, épices, chantilly)."""
        self._supplements.append(_trouver(nom, SUPPLEMENTS))
        return self

    def construire(self) -> Boisson:
        """Vérifie la recette puis crée la boisson (base enveloppée de décorateurs)."""
        if self._base is None:
            raise ValueError("Il faut choisir une base avant de construire la boisson.")
        if len(self._supplements) > self.MAX_SUPPLEMENTS:
            raise ValueError(f"Pas plus de {self.MAX_SUPPLEMENTS} suppléments.")

        boisson: Boisson = BASES[self._base]()
        for nom in self._supplements:
            boisson = SUPPLEMENTS[nom](boisson)  # chaque supplément enveloppe la boisson
        return boisson

    @classmethod
    def depuis_texte(cls, texte: str) -> Boisson:
        """Construit une boisson à partir de ce que tape le joueur.

        'café miel chantilly' -> base café, suppléments miel et chantilly.
        """
        mots = texte.replace("+", " ").split()
        if not mots:
            raise ValueError("Tu n'as rien préparé !")
        builder = cls().base(mots[0])
        for mot in mots[1:]:
            builder.ajouter(mot)
        return builder.construire()


# ---------------------------------------------------------------------------
# FABRIQUE SIMPLE : créer des clients avec une commande au hasard
# ---------------------------------------------------------------------------
class FabriqueClients:
    """Crée les clients du café, chacun avec une commande tirée au hasard."""

    PRENOMS = ["Alice", "Bob", "Chloé", "David", "Emma", "Farid", "Gaëlle", "Hugo", "Inès", "Jules"]

    def __init__(self, hasard: random.Random | None = None, patience: int = 5,
                 max_supplements: int = 2) -> None:
        self._hasard = hasard or random.Random()  # injecté : un Random(42) dans les tests
        self._patience = patience
        self._max_supplements = max_supplements

    def creer_commande(self) -> Boisson:
        """Tire une boisson au hasard, construite avec le Builder."""
        builder = BoissonBuilder().base(self._hasard.choice(list(BASES)))
        nb = self._hasard.randint(0, self._max_supplements)
        for nom in self._hasard.sample(list(SUPPLEMENTS), nb):
            builder.ajouter(nom)
        return builder.construire()

    def creer(self) -> Client:
        """Crée un nouveau client prêt à entrer dans le café."""
        nom = self._hasard.choice(self.PRENOMS)
        return Client(nom, self.creer_commande(), patience=self._patience)
