"""Source de l'heure courante, injectée dans le service pour pouvoir être figée en test."""

from datetime import datetime, tzinfo
from typing import Protocol


class Clock(Protocol):
    def now(self) -> datetime: ...


class SystemClock:
    """Heure réelle du serveur, dans le fuseau horaire de l'école."""

    def __init__(self, timezone: tzinfo) -> None:
        self._timezone = timezone

    def now(self) -> datetime:
        return datetime.now(self._timezone)


class FixedClock:
    """Horloge figée sur un instant choisi : rend les tests indépendants de l'heure réelle."""

    def __init__(self, moment: datetime) -> None:
        self.moment = moment

    def now(self) -> datetime:
        return self.moment
