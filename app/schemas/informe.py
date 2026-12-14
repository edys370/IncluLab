"""Schemas Pydantic de informes accesibles y PDF (RF-36..RF-39)."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class InformeResponse(BaseModel):
    informe_id: UUID
    caso_id: UUID
    perfil_id: UUID
    estado: str
    contenido_html: str | None = None
    contenido_lectura_facil_html: str | None = None
    pdf_path: str | None = None


class InformeGenerarPdfResponse(BaseModel):
    pdf_path: str
    generado_en: datetime


class InformeAprobarRequest(BaseModel):
    aprobado_por: UUID | None = None


class InformeAprobarResponse(BaseModel):
    estado: str
