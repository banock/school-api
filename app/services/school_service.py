"""Cas d'utilisation de l'API : orchestre le stockage, l'horloge et les règles métier."""

from app.clock import Clock
from app.domain.errors import SchoolNotFound, StudentNotFound
from app.domain.models import PresenceReport, School, Student, WeeklySchedule
from app.repositories.base import SchoolRepository, StudentRepository


class SchoolService:
    def __init__(self, schools: SchoolRepository, students: StudentRepository, clock: Clock) -> None:
        self._schools = schools
        self._students = students
        self._clock = clock

    def create_school(self, name: str) -> School:
        return self._schools.add(name)

    def list_schools(self) -> list[School]:
        return self._schools.list_all()

    def get_school(self, school_id: int) -> School:
        school = self._schools.get(school_id)
        if school is None:
            raise SchoolNotFound(school_id)
        return school

    def create_student(self, school_id: int, first_name: str, last_name: str, schedule: WeeklySchedule) -> Student:
        self.get_school(school_id)
        return self._students.add(school_id, first_name, last_name, schedule)

    def list_students(self, school_id: int) -> list[Student]:
        self.get_school(school_id)
        return self._students.list_by_school(school_id)

    def get_student(self, school_id: int, student_id: int) -> Student:
        self.get_school(school_id)
        student = self._students.get(student_id)
        if student is None or student.school_id != school_id:
            raise StudentNotFound(school_id, student_id)
        return student

    def presence(self, school_id: int) -> PresenceReport:
        """Présents et absents à l'heure de la requête.

        L'heure est lue une seule fois : tous les étudiants sont évalués au même instant.
        """
        self.get_school(school_id)
        return PresenceReport.compute(self._students.list_by_school(school_id), self._clock.now())
