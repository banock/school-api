"""Tests unitaires des règles métier, sans HTTP."""

from datetime import datetime, time

import pytest

from app.domain.models import DaySchedule, PresenceReport, PresenceStatus, Student, Weekday, WeeklySchedule

MONDAY = datetime(2026, 12, 14)


def week(arrival: time | None = time(8), departure: time | None = time(17)) -> WeeklySchedule:
    return WeeklySchedule(tuple(DaySchedule(day, arrival, departure) for day in Weekday))


def student(student_id: int, schedule: WeeklySchedule) -> Student:
    return Student(id=student_id, school_id=1, first_name=f"Étudiant {student_id}", last_name="Test", schedule=schedule)


class TestDaySchedule:
    @pytest.mark.parametrize(
        ("moment", "expected"),
        [
            (time(7, 59), PresenceStatus.NOT_ARRIVED),
            (time(8, 0), PresenceStatus.PRESENT),  # l'heure d'arrivée est incluse
            (time(16, 59), PresenceStatus.PRESENT),
            (time(17, 0), PresenceStatus.LEFT),  # l'heure de départ est exclue
        ],
    )
    def test_status_at(self, moment: time, expected: PresenceStatus) -> None:
        assert DaySchedule(Weekday.MONDAY, time(8), time(17)).status_at(moment) is expected

    def test_day_off(self) -> None:
        assert DaySchedule(Weekday.SUNDAY, None, None).status_at(time(10)) is PresenceStatus.DAY_OFF

    @pytest.mark.parametrize(
        ("arrival", "departure"),
        [(time(17), time(8)), (time(8), time(8)), (time(8), None), (None, time(17))],
    )
    def test_rejects_inconsistent_hours(self, arrival: time | None, departure: time | None) -> None:
        with pytest.raises(ValueError):
            DaySchedule(Weekday.MONDAY, arrival, departure)


class TestWeeklySchedule:
    def test_rejects_missing_day(self) -> None:
        with pytest.raises(ValueError):
            WeeklySchedule(week().days[:6])

    def test_rejects_duplicated_day(self) -> None:
        with pytest.raises(ValueError):
            WeeklySchedule(week().days[:6] + (DaySchedule(Weekday.MONDAY, time(8), time(17)),))


def test_weekday_of() -> None:
    assert Weekday.of(MONDAY) is Weekday.MONDAY


def test_presence_report_splits_students() -> None:
    present = student(1, week(time(8), time(17)))
    gone = student(2, week(time(7), time(9)))

    report = PresenceReport.compute([present, gone], MONDAY.replace(hour=10))

    assert [a.student for a in report.inside] == [present]
    assert [(a.student, a.status) for a in report.outside] == [(gone, PresenceStatus.LEFT)]
