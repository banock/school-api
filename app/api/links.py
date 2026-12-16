"""Liens hypermédia (HATEOAS) : chaque réponse donne les URLs des ressources liées,
pour naviguer dans l'API sans connaître les routes à l'avance.

Les URLs sont construites à partir du nom des fonctions de routes (voir routes.py) :
si un chemin change, les liens suivent automatiquement.
"""

from fastapi import Request


def school_links(request: Request, school_id: int) -> dict[str, str]:
    return {
        "self": str(request.url_for("get_school", school_id=school_id)),
        "students": str(request.url_for("list_students", school_id=school_id)),
        "in": str(request.url_for("students_in", school_id=school_id)),
        "out": str(request.url_for("students_out", school_id=school_id)),
    }


def student_links(request: Request, school_id: int, student_id: int) -> dict[str, str]:
    return {
        "self": str(request.url_for("get_student", school_id=school_id, student_id=student_id)),
        "school": str(request.url_for("get_school", school_id=school_id)),
    }
