"""Tests de l'interface REST : codes HTTP, en-têtes et corps JSON."""

import pytest
from fastapi.testclient import TestClient

from app.clock import FixedClock

DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def student_payload(
    first_name: str = "Ada",
    last_name: str = "Lovelace",
    arrival: str | None = "08:00",
    departure: str | None = "17:00",
) -> dict:
    """Étudiant avec le même horaire tous les jours (None/None = jamais de cours)."""
    return {
        "first_name": first_name,
        "last_name": last_name,
        "schedule": [{"day": day, "arrival": arrival, "departure": departure} for day in DAYS],
    }


@pytest.fixture
def school_id(client: TestClient) -> int:
    return client.post("/school", json={"name": "EPSI"}).json()["id"]


def test_root_redirects_to_docs(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert str(response.url).endswith("/docs")


class TestSchool:
    def test_create_returns_201_with_location(self, client: TestClient) -> None:
        response = client.post("/school", json={"name": "EPSI"})

        assert response.status_code == 201
        body = response.json()
        assert (body["id"], body["name"]) == (1, "EPSI")
        assert response.headers["location"] == body["links"]["self"]
        assert response.headers["location"].endswith("/school/1")

    @pytest.mark.parametrize("body", [{"name": "   "}, {}, {"name": "EPSI", "unknown": 1}])
    def test_create_rejects_invalid_body(self, client: TestClient, body: dict) -> None:
        assert client.post("/school", json=body).status_code == 422

    def test_get_and_list(self, client: TestClient, school_id: int) -> None:
        assert client.get(f"/school/{school_id}").json()["name"] == "EPSI"
        assert [s["id"] for s in client.get("/school").json()] == [school_id]

    def test_links_lead_to_related_resources(self, client: TestClient, school_id: int) -> None:
        links = client.get(f"/school/{school_id}").json()["links"]

        assert set(links) == {"self", "students", "in", "out"}
        for url in links.values():
            assert client.get(url).status_code == 200

    def test_get_unknown_returns_404(self, client: TestClient) -> None:
        response = client.get("/school/999")

        assert response.status_code == 404
        assert "999" in response.json()["detail"]


class TestStudent:
    def test_create_returns_201_with_location(self, client: TestClient, school_id: int) -> None:
        response = client.post(f"/school/{school_id}/student", json=student_payload())

        assert response.status_code == 201
        body = response.json()
        assert body["first_name"] == "Ada"
        assert body["school_id"] == school_id
        assert len(body["schedule"]) == 7
        assert response.headers["location"] == body["links"]["self"]
        assert response.headers["location"].endswith(f"/school/{school_id}/student/{body['id']}")

    def test_links_lead_to_student_and_school(self, client: TestClient, school_id: int) -> None:
        links = client.post(f"/school/{school_id}/student", json=student_payload()).json()["links"]

        assert client.get(links["self"]).json()["first_name"] == "Ada"
        assert client.get(links["school"]).json()["id"] == school_id

    def test_get_and_list(self, client: TestClient, school_id: int) -> None:
        student_id = client.post(f"/school/{school_id}/student", json=student_payload()).json()["id"]

        assert client.get(f"/school/{school_id}/student/{student_id}").status_code == 200
        assert [s["id"] for s in client.get(f"/school/{school_id}/student").json()] == [student_id]

    def test_unknown_school_returns_404(self, client: TestClient) -> None:
        assert client.post("/school/999/student", json=student_payload()).status_code == 404

    def test_student_belongs_to_its_school(self, client: TestClient, school_id: int) -> None:
        other_school_id = client.post("/school", json={"name": "Autre"}).json()["id"]
        student_id = client.post(f"/school/{school_id}/student", json=student_payload()).json()["id"]

        assert client.get(f"/school/{other_school_id}/student/{student_id}").status_code == 404

    def test_rejects_incomplete_week(self, client: TestClient, school_id: int) -> None:
        payload = student_payload()
        payload["schedule"] = payload["schedule"][:6]

        assert client.post(f"/school/{school_id}/student", json=payload).status_code == 422

    def test_rejects_duplicated_day(self, client: TestClient, school_id: int) -> None:
        payload = student_payload()
        payload["schedule"][6]["day"] = "monday"

        assert client.post(f"/school/{school_id}/student", json=payload).status_code == 422

    @pytest.mark.parametrize(("arrival", "departure"), [("17:00", "08:00"), ("08:00", None), ("8h", "17:00")])
    def test_rejects_invalid_hours(
        self, client: TestClient, school_id: int, arrival: str | None, departure: str | None
    ) -> None:
        payload = student_payload(arrival=arrival, departure=departure)

        assert client.post(f"/school/{school_id}/student", json=payload).status_code == 422


class TestPresence:
    """L'horloge est figée au lundi 14 décembre 2026 à 10h00 (voir conftest.py)."""

    @pytest.fixture
    def populated_school(self, client: TestClient, school_id: int) -> int:
        for first_name, arrival, departure in [
            ("Ada", "08:00", "17:00"),  # présente
            ("Bob", "11:00", "17:00"),  # pas encore arrivé
            ("Chloé", "07:00", "09:00"),  # déjà partie
            ("David", None, None),  # pas de cours
        ]:
            payload = student_payload(first_name, "Test", arrival, departure)
            client.post(f"/school/{school_id}/student", json=payload)
        return school_id

    def test_in_lists_students_at_school(self, client: TestClient, populated_school: int) -> None:
        body = client.get(f"/school/{populated_school}/in").json()

        assert body["at"] == "2026-12-14T10:00:00+01:00"
        assert body["count"] == 1
        assert [s["first_name"] for s in body["students"]] == ["Ada"]

    def test_out_lists_absent_students_with_reason(self, client: TestClient, populated_school: int) -> None:
        body = client.get(f"/school/{populated_school}/out").json()

        assert body["count"] == 3
        assert {s["first_name"]: s["status"] for s in body["students"]} == {
            "Bob": "not_arrived",
            "Chloé": "left",
            "David": "day_off",
        }

    def test_each_student_links_to_its_details(self, client: TestClient, populated_school: int) -> None:
        for student in client.get(f"/school/{populated_school}/out").json()["students"]:
            assert client.get(student["links"]["self"]).json()["id"] == student["id"]

    def test_result_follows_the_clock(self, client: TestClient, clock: FixedClock, populated_school: int) -> None:
        clock.moment = clock.moment.replace(hour=18)

        assert client.get(f"/school/{populated_school}/in").json()["count"] == 0
        assert client.get(f"/school/{populated_school}/out").json()["count"] == 4

    def test_empty_school(self, client: TestClient, school_id: int) -> None:
        assert client.get(f"/school/{school_id}/in").json()["students"] == []
        assert client.get(f"/school/{school_id}/out").json()["count"] == 0

    @pytest.mark.parametrize("endpoint", ["in", "out"])
    def test_unknown_school_returns_404(self, client: TestClient, endpoint: str) -> None:
        assert client.get(f"/school/999/{endpoint}").status_code == 404
