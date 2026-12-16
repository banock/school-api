"""Couche HTTP : traduit les requêtes REST en appels au service, et ses résultats en réponses JSON."""

from fastapi import APIRouter, Request, Response, status

from app.api.dependencies import SchoolServiceDep
from app.api.schemas import ErrorOut, PresenceOut, SchoolCreate, SchoolOut, StudentCreate, StudentOut

router = APIRouter(prefix="/school")

NOT_FOUND = {status.HTTP_404_NOT_FOUND: {"model": ErrorOut, "description": "École ou étudiant introuvable"}}


# --- Écoles ----------------------------------------------------------------


@router.post("", status_code=status.HTTP_201_CREATED, tags=["Écoles"], summary="Créer une école")
def create_school(payload: SchoolCreate, request: Request, response: Response, service: SchoolServiceDep) -> SchoolOut:
    school = SchoolOut.from_domain(service.create_school(payload.name), request)
    response.headers["Location"] = school.links["self"]
    return school


@router.get("", tags=["Écoles"], summary="Lister les écoles")
def list_schools(request: Request, service: SchoolServiceDep) -> list[SchoolOut]:
    return [SchoolOut.from_domain(school, request) for school in service.list_schools()]


@router.get("/{school_id}", tags=["Écoles"], summary="Consulter une école", responses=NOT_FOUND)
def get_school(school_id: int, request: Request, service: SchoolServiceDep) -> SchoolOut:
    return SchoolOut.from_domain(service.get_school(school_id), request)


# --- Étudiants -------------------------------------------------------------


@router.post(
    "/{school_id}/student",
    status_code=status.HTTP_201_CREATED,
    tags=["Étudiants"],
    summary="Inscrire un étudiant avec son emploi du temps de la semaine",
    responses=NOT_FOUND,
)
def create_student(
    school_id: int, payload: StudentCreate, request: Request, response: Response, service: SchoolServiceDep
) -> StudentOut:
    created = service.create_student(school_id, payload.first_name, payload.last_name, payload.to_weekly_schedule())
    student = StudentOut.from_domain(created, request)
    response.headers["Location"] = student.links["self"]
    return student


@router.get("/{school_id}/student", tags=["Étudiants"], summary="Lister les étudiants d'une école", responses=NOT_FOUND)
def list_students(school_id: int, request: Request, service: SchoolServiceDep) -> list[StudentOut]:
    return [StudentOut.from_domain(student, request) for student in service.list_students(school_id)]


@router.get(
    "/{school_id}/student/{student_id}", tags=["Étudiants"], summary="Consulter un étudiant", responses=NOT_FOUND
)
def get_student(school_id: int, student_id: int, request: Request, service: SchoolServiceDep) -> StudentOut:
    return StudentOut.from_domain(service.get_student(school_id, student_id), request)


# --- Présence --------------------------------------------------------------


@router.get(
    "/{school_id}/in",
    tags=["Présence"],
    summary="Étudiants à l'école à l'heure de la requête",
    responses=NOT_FOUND,
)
def students_in(school_id: int, request: Request, service: SchoolServiceDep) -> PresenceOut:
    report = service.presence(school_id)
    return PresenceOut.from_domain(report.at, report.inside, request)


@router.get(
    "/{school_id}/out",
    tags=["Présence"],
    summary="Étudiants hors de l'école (pas encore arrivés ou déjà partis) à l'heure de la requête",
    responses=NOT_FOUND,
)
def students_out(school_id: int, request: Request, service: SchoolServiceDep) -> PresenceOut:
    report = service.presence(school_id)
    return PresenceOut.from_domain(report.at, report.outside, request)
