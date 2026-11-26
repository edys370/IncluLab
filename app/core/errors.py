"""Excepciones personalizadas y mapeo a códigos HTTP."""

from typing import Any, Optional

from fastapi import Request
from fastapi.responses import JSONResponse


class InclulabError(Exception):
    """Excepción de dominio mapeada a respuesta JSON estandarizada."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        detail: Optional[Any] = None,
    ):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.detail = detail
        super().__init__(message)


async def inclulab_error_handler(_request: Request, exc: InclulabError) -> JSONResponse:
    """Convierte InclulabError al esquema de error estándar de la API."""
    content: dict[str, Any] = {
        "error": exc.code,
        "message": exc.message,
        "detail": exc.detail,
    }
    if isinstance(exc.detail, dict):
        for k, v in exc.detail.items():
            if k not in content:
                content[k] = v
    return JSONResponse(status_code=exc.status_code, content=content)
