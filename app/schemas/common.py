"""Schemas Pydantic comunes de respuesta de error y paginación."""

from typing import Any, Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ErrorResponse(BaseModel):
    """Esquema estándar de respuesta de error de la API."""

    error: str
    message: str
    detail: Any | None = None


class PaginatedResponse(BaseModel, Generic[T]):
    """Esquema genérico de respuesta paginada."""

    items: list[T]
    total: int
    page: int
    size: int
