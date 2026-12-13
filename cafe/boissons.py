"""Boissons : pattern Decorator."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class CompositionBoisson:
    base: str
    supplements: tuple[str, ...] = ()


class Boisson(ABC):
    @property
    @abstractmethod
    def nom_base(self) -> str:
        """Nom de la boisson de base."""

    @property
    @abstractmethod
    def supplements(self) -> tuple[str, ...]:
        """Tuple ordonné des suppléments ajoutés."""

    def composition(self) -> CompositionBoisson:
        return CompositionBoisson(base=self.nom_base, supplements=self.supplements)

    def ingredients(self) -> list[str]:
        return [self.nom_base, *self.supplements]

    def correspond_a(self, attendue: Boisson | CompositionBoisson, *,
                     respecter_ordre: bool = False) -> bool:
        cible = attendue.composition() if isinstance(attendue, Boisson) else attendue
        if self.nom_base != cible.base:
            return False
        if respecter_ordre:
            return self.supplements == cible.supplements
        return Counter(self.supplements) == Counter(cible.supplements)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Boisson):
            return NotImplemented
        return self.correspond_a(other)

    def __hash__(self) -> int:
        return hash((self.nom_base, tuple(sorted(self.supplements))))

    def __str__(self) -> str:
        return " + ".join(self.ingredients())


class BoissonSimple(Boisson):
    nom = ""

    @property
    def nom_base(self) -> str:
        return self.nom

    @property
    def supplements(self) -> tuple[str, ...]:
        return ()


class Cafe(BoissonSimple):
    nom = "café"


class The(BoissonSimple):
    nom = "thé"


class Lait(BoissonSimple):
    nom = "lait"


class Supplement(Boisson):
    nom = ""

    def __init__(self, boisson: Boisson) -> None:
        self._boisson = boisson

    @property
    def nom_base(self) -> str:
        return self._boisson.nom_base

    @property
    def supplements(self) -> tuple[str, ...]:
        return (*self._boisson.supplements, self.nom)


class Miel(Supplement):
    nom = "miel"


class Epices(Supplement):
    nom = "épices"


class Chantilly(Supplement):
    nom = "chantilly"


BASES = {c.nom: c for c in (Cafe, The, Lait)}
SUPPLEMENTS = {c.nom: c for c in (Miel, Epices, Chantilly)}
