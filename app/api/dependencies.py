"""Injection de dépendances : fournit aux routes le service créé dans app/main.py."""

from typing import Annotated

from fastapi import Depends, Request

from app.services.school_service import SchoolService


def get_school_service(request: Request) -> SchoolService:
    return request.app.state.school_service


SchoolServiceDep = Annotated[SchoolService, Depends(get_school_service)]
