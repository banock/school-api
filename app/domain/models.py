"""Modèle métier : écoles, étudiants, emploi du temps et calcul de présence.

Ce module ne dépend ni de FastAPI ni du stockage : il ne contient que les règles métier.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time
from enum import StrEnum


class Weekday(StrEnum):
    MONDAY = "monday"
    TUESDAY = "tuesday"
    WEDNESDAY = "wednesday"
    THURSDAY = "thursday"
    FRIDAY = "friday"
    SATURDAY = "saturday"
    SUNDAY = "sunday"

    @classmethod
    def of(cls, day: date) -> "Weekday":
        """Jour de la semaine d'une date (date.weekday() renvoie 0 pour lundi)."""
        return list(cls)[day.weekday()]


class PresenceStatus(StrEnum):
    NOT_ARRIVED = "not_arrived"
    PRESENT = "present"
    LEFT = "left"
    DAY_OFF = "day_off"


@dataclass(frozen=True)
class DaySchedule:
    """Horaires théoriques d'un jour, identiques chaque semaine.

    Un jour sans cours a `arrival` et `departure` à None.
    """

    day: Weekday
    arrival: time | None
    departure: time | None

    def __post_init__(self) -> None:
        if (self.arrival is None) != (self.departure is None):
            raise ValueError(
                "arrival et departure doivent être renseignés tous les deux, "
                "ou tous les deux null pour un jour sans cours"
            )
        for value in (self.arrival, self.departure):
            if value is not None and value.tzinfo is not None:
                raise ValueError("les heures ne doivent pas contenir de fuseau horaire")
        if self.arrival is not None and self.departure is not None and self.arrival >= self.departure:
            raise ValueError("arrival doit être strictement avant departure")

    def status_at(self, moment: time) -> PresenceStatus:
        """Présent si arrival <= moment < departure : l'heure de départ est exclue."""
        if self.arrival is None or self.departure is None:
            return PresenceStatus.DAY_OFF
        if moment < self.arrival:
            return PresenceStatus.NOT_ARRIVED
        if moment >= self.departure:
            return PresenceStatus.LEFT
        return PresenceStatus.PRESENT


@dataclass(frozen=True)
class WeeklySchedule:
    """Emploi du temps type : exactement un DaySchedule par jour de la semaine."""

    days: tuple[DaySchedule, ...]

    def __post_init__(self) -> None:
        if len(self.days) != len(Weekday) or {d.day for d in self.days} != set(Weekday):
            raise ValueError("l'emploi du temps doit contenir les 7 jours de la semaine, chacun une seule fois")

    def for_day(self, day: Weekday) -> DaySchedule:
        return next(d for d in self.days if d.day is day)


@dataclass(frozen=True)
class School:
    id: int
    name: str


@dataclass(frozen=True)
class Student:
    id: int
    school_id: int
    first_name: str
    last_name: str
    schedule: WeeklySchedule

    def status_at(self, moment: datetime) -> PresenceStatus:
        """Situation de l'étudiant à un instant donné, d'après l'horaire du jour correspondant."""
        return self.schedule.for_day(Weekday.of(moment)).status_at(moment.time())


@dataclass(frozen=True)
class Attendance:
    """Situation d'un étudiant à l'instant du calcul."""

    student: Student
    status: PresenceStatus


@dataclass(frozen=True)
class PresenceReport:
    """Répartition des étudiants d'une école entre présents (inside) et absents (outside)."""

    at: datetime
    inside: tuple[Attendance, ...]
    outside: tuple[Attendance, ...]

    @classmethod
    def compute(cls, students: Iterable[Student], at: datetime) -> "PresenceReport":
        attendances = [Attendance(student, student.status_at(at)) for student in students]
        return cls(
            at=at,
            inside=tuple(a for a in attendances if a.status is PresenceStatus.PRESENT),
            outside=tuple(a for a in attendances if a.status is not PresenceStatus.PRESENT),
        )
