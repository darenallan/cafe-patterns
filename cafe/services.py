"""Stratégies de calcul du score (pattern Strategy)."""
from abc import ABC, abstractmethod

from .clients import Client


class StrategieScore(ABC):
    @abstractmethod
    def calculer(self, client: Client) -> int:
        """Points d'une commande réussie."""


class ScoreFixe(StrategieScore):
    def calculer(self, client: Client) -> int:
        return 10


class ScoreAvecBonus(StrategieScore):
    def calculer(self, client: Client) -> int:
        return 10 + 2 * client.patience
