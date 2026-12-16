"""Contrats de stockage : le service dépend de ces interfaces, pas d'une implémentation précise."""

from typing import Protocol

from app.domain.models import School, Student, WeeklySchedule


class SchoolRepository(Protocol):
    def add(self, name: str) -> School: ...

    def get(self, school_id: int) -> School | None: ...

    def list_all(self) -> list[School]: ...


class StudentRepository(Protocol):
    def add(self, school_id: int, first_name: str, last_name: str, schedule: WeeklySchedule) -> Student: ...

    def get(self, student_id: int) -> Student | None: ...

    def list_by_school(self, school_id: int) -> list[Student]: ...
