"""Erreurs métier, traduites en réponses HTTP par la couche API (voir app/main.py)."""


class NotFoundError(Exception):
    """Ressource introuvable (→ 404)."""


class SchoolNotFound(NotFoundError):
    def __init__(self, school_id: int) -> None:
        super().__init__(f"École {school_id} introuvable")


class StudentNotFound(NotFoundError):
    def __init__(self, school_id: int, student_id: int) -> None:
        super().__init__(f"Étudiant {student_id} introuvable dans l'école {school_id}")
