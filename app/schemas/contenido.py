"""Schemas Pydantic para editor de contenido versionado (RF-42)."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel

from app.models.enums import TipoContenidoVersion


class ContenidoVersionCreateRequest(BaseModel):
    """Solicitud para crear una nueva versión de contenido."""

    tipo: TipoContenidoVersion
    datos: dict[str, Any]
    activo: bool = False


class ContenidoVersionItem(BaseModel):
    """Representación de una versión de contenido en respuestas API."""

    id: UUID
    tipo: str
    version: int
    datos: dict[str, Any]
    created_at: datetime
    activo: bool
