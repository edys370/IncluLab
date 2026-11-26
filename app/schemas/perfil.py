"""Schemas Pydantic de perfil funcional-laboral (RF-26..RF-28)."""

from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel


class PerfilResponse(BaseModel):
    perfil_id: UUID
    caso_id: UUID
    version: int
    dimensiones: Dict[str, Any]
    texto_borrador: Optional[str] = None
    aprobado: bool


class PerfilAprobarRequest(BaseModel):
    texto_editado: Optional[str] = None
    aprobado_por: Optional[UUID] = None


class PerfilAprobarResponse(BaseModel):
    perfil_id: UUID
    aprobado: bool
    aprobado_en: datetime
