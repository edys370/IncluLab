"""Schemas Pydantic de consentimiento informado (RF-03, RF-04)."""

from datetime import datetime
from typing import Dict, Optional
from uuid import UUID

from pydantic import BaseModel


class ConsentimientoCreate(BaseModel):
    version: str
    alcance: Dict[str, bool]
    aceptado_por: str
    tipo_documento: Optional[str] = None


class ConsentimientoCreateResponse(BaseModel):
    consentimiento_id: UUID
    aceptado_en: datetime


class ConsentimientoRevocarResponse(BaseModel):
    caso_id: UUID
    estado: str
    revocado_en: datetime
