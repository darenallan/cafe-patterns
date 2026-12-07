"""Score (pattern Strategy) et contrat des observateurs (pattern Observer)."""
from abc import ABC, abstractmethod
from typing import Protocol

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


class Observateur(Protocol):
    def notifier(self, evenement: str) -> None: ...
