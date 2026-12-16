"""Stockage en mémoire : les données sont perdues à l'arrêt du serveur.

FastAPI exécute les routes synchrones dans plusieurs threads : un verrou protège
la génération des identifiants et le parcours des dictionnaires.
"""

from itertools import count
from threading import Lock

from app.domain.models import School, Student, WeeklySchedule


class InMemorySchoolRepository:
    def __init__(self) -> None:
        self._schools: dict[int, School] = {}
        self._ids = count(1)
        self._lock = Lock()

    def add(self, name: str) -> School:
        with self._lock:
            school = School(id=next(self._ids), name=name)
            self._schools[school.id] = school
        return school

    def get(self, school_id: int) -> School | None:
        return self._schools.get(school_id)

    def list_all(self) -> list[School]:
        with self._lock:
            return list(self._schools.values())


class InMemoryStudentRepository:
    def __init__(self) -> None:
        self._students: dict[int, Student] = {}
        self._ids = count(1)
        self._lock = Lock()

    def add(self, school_id: int, first_name: str, last_name: str, schedule: WeeklySchedule) -> Student:
        with self._lock:
            student = Student(
                id=next(self._ids),
                school_id=school_id,
                first_name=first_name,
                last_name=last_name,
                schedule=schedule,
            )
            self._students[student.id] = student
        return student

    def get(self, student_id: int) -> Student | None:
        return self._students.get(student_id)

    def list_by_school(self, school_id: int) -> list[Student]:
        with self._lock:
            return [s for s in self._students.values() if s.school_id == school_id]
