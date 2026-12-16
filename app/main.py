"""Point d'entrée : assemble les couches et expose l'application ASGI `app`."""

import os
from zoneinfo import ZoneInfo

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse, RedirectResponse

from app.api.routes import router
from app.clock import Clock, SystemClock
from app.domain.errors import NotFoundError
from app.repositories.memory import InMemorySchoolRepository, InMemoryStudentRepository
from app.services.school_service import SchoolService

DEFAULT_TIMEZONE = "Europe/Paris"


def create_app(clock: Clock | None = None) -> FastAPI:
    """Construit l'application. Les tests passent leur propre horloge pour figer l'heure."""
    if clock is None:
        clock = SystemClock(ZoneInfo(os.getenv("SCHOOL_API_TIMEZONE", DEFAULT_TIMEZONE)))

    app = FastAPI(
        title="School API",
        version="1.0.0",
        description="Gestion d'écoles et d'étudiants, et présence à l'école en fonction de l'heure de la requête.",
    )
    app.state.school_service = SchoolService(
        schools=InMemorySchoolRepository(),
        students=InMemoryStudentRepository(),
        clock=clock,
    )
    app.include_router(router)
    app.add_exception_handler(NotFoundError, not_found_handler)

    @app.get("/", include_in_schema=False)
    def home() -> RedirectResponse:
        """La racine redirige vers la documentation interactive (Swagger)."""
        return RedirectResponse(url="/docs")

    return app


async def not_found_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})


app = create_app()
