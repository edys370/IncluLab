"""Schemas Pydantic de perfil funcional-laboral (RF-26..RF-28)."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class PerfilResponse(BaseModel):
    perfil_id: UUID
    caso_id: UUID
    version: int
    dimensiones: dict[str, Any]
    texto_borrador: str | None = None
    aprobado: bool


class PerfilAprobarRequest(BaseModel):
    texto_editado: str | None = None
    aprobado_por: UUID | None = None


class PerfilAprobarResponse(BaseModel):
    perfil_id: UUID
    aprobado: bool
    aprobado_en: datetime
