"""Contrat JSON de l'API : formats acceptés en entrée et renvoyés en sortie."""

from collections.abc import Sequence
from datetime import datetime, time
from typing import Annotated, Self

from fastapi import Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from app.api.links import school_links, student_links
from app.domain.models import Attendance, DaySchedule, PresenceStatus, School, Student, Weekday, WeeklySchedule

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Links = Annotated[dict[str, str], Field(description="URLs des ressources liées (HATEOAS)")]

EXAMPLE_SCHEDULE = [
    {"day": "monday", "arrival": "08:30", "departure": "17:00"},
    {"day": "tuesday", "arrival": "08:30", "departure": "17:00"},
    {"day": "wednesday", "arrival": "08:30", "departure": "12:00"},
    {"day": "thursday", "arrival": "08:30", "departure": "17:00"},
    {"day": "friday", "arrival": "08:30", "departure": "16:00"},
    {"day": "saturday", "arrival": None, "departure": None},
    {"day": "sunday", "arrival": None, "departure": None},
]


# --- Entrées ---------------------------------------------------------------


class SchoolCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [{"name": "EPSI Paris"}]})

    name: Name


class DayScheduleIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    day: Weekday
    arrival: time | None = Field(description="Heure d'arrivée (HH:MM), null si pas de cours ce jour-là")
    departure: time | None = Field(description="Heure de départ théorique (HH:MM), null si pas de cours ce jour-là")

    @model_validator(mode="after")
    def check_hours(self) -> Self:
        # Les règles vivent dans le domaine ; leur ValueError devient une erreur 422.
        self.to_domain()
        return self

    def to_domain(self) -> DaySchedule:
        return DaySchedule(self.day, self.arrival, self.departure)


class StudentCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"examples": [{"first_name": "Ada", "last_name": "Lovelace", "schedule": EXAMPLE_SCHEDULE}]},
    )

    first_name: Name
    last_name: Name
    schedule: list[DayScheduleIn] = Field(
        min_length=7,
        max_length=7,
        description="Un créneau par jour de la semaine, dans n'importe quel ordre",
    )

    @field_validator("schedule")
    @classmethod
    def check_week(cls, schedule: list[DayScheduleIn]) -> list[DayScheduleIn]:
        WeeklySchedule(tuple(day.to_domain() for day in schedule))
        return schedule

    def to_weekly_schedule(self) -> WeeklySchedule:
        return WeeklySchedule(tuple(day.to_domain() for day in self.schedule))


# --- Sorties ---------------------------------------------------------------


class SchoolOut(BaseModel):
    id: int
    name: str
    links: Links

    @classmethod
    def from_domain(cls, school: School, request: Request) -> Self:
        return cls(id=school.id, name=school.name, links=school_links(request, school.id))


class DayScheduleOut(BaseModel):
    day: Weekday
    arrival: time | None
    departure: time | None


class StudentOut(BaseModel):
    id: int
    school_id: int
    first_name: str
    last_name: str
    schedule: list[DayScheduleOut]
    links: Links

    @classmethod
    def from_domain(cls, student: Student, request: Request) -> Self:
        return cls(
            id=student.id,
            school_id=student.school_id,
            first_name=student.first_name,
            last_name=student.last_name,
            schedule=[
                DayScheduleOut(day=d.day, arrival=d.arrival, departure=d.departure) for d in student.schedule.days
            ],
            links=student_links(request, student.school_id, student.id),
        )


class AttendanceOut(BaseModel):
    id: int
    first_name: str
    last_name: str
    status: PresenceStatus = Field(
        description="present, not_arrived (pas encore arrivé), left (déjà parti) ou day_off (pas de cours ce jour)"
    )
    links: Links


class PresenceOut(BaseModel):
    at: datetime = Field(description="Heure de réception de la requête, utilisée pour le calcul")
    count: int
    students: list[AttendanceOut]

    @classmethod
    def from_domain(cls, at: datetime, attendances: Sequence[Attendance], request: Request) -> Self:
        return cls(
            at=at,
            count=len(attendances),
            students=[
                AttendanceOut(
                    id=a.student.id,
                    first_name=a.student.first_name,
                    last_name=a.student.last_name,
                    status=a.status,
                    links=student_links(request, a.student.school_id, a.student.id),
                )
                for a in attendances
            ],
        )


class ErrorOut(BaseModel):
    detail: str
