"""Schemas Pydantic de informes accesibles y PDF (RF-36..RF-39)."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class InformeResponse(BaseModel):
    informe_id: UUID
    caso_id: UUID
    perfil_id: UUID
    estado: str
    contenido_html: Optional[str] = None
    pdf_path: Optional[str] = None


class InformeGenerarPdfResponse(BaseModel):
    pdf_path: str
    generado_en: datetime


class InformeAprobarRequest(BaseModel):
    aprobado_por: Optional[UUID] = None


class InformeAprobarResponse(BaseModel):
    estado: str
