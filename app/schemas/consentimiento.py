"""Schemas Pydantic de consentimiento informado (RF-03, RF-04)."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class ConsentimientoCreate(BaseModel):
    version: str
    alcance: dict[str, bool]
    aceptado_por: str
    tipo_documento: str | None = None


class ConsentimientoCreateResponse(BaseModel):
    consentimiento_id: UUID
    aceptado_en: datetime


class ConsentimientoRevocarResponse(BaseModel):
    caso_id: UUID
    estado: str
    revocado_en: datetime
