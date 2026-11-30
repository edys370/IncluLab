"""Schemas Pydantic comunes de respuesta de error y paginación."""

from typing import Any

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """Esquema estándar de respuesta de error de la API."""

    error: str
    message: str
    detail: Any | None = None


class PaginatedResponse[T](BaseModel):
    """Esquema genérico de respuesta paginada."""

    items: list[T]
    total: int
    page: int
    size: int
