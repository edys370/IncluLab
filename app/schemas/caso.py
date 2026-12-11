"""Schemas Pydantic de casos y máquina de estados (RF-01..RF-05)."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class CasoCreate(BaseModel):
    nombre_completo: str
    documento: str


class CasoCreateResponse(BaseModel):
    id: UUID
    codigo_seudonimo: str
    estado: str


class CasoItem(BaseModel):
    id: UUID
    codigo_seudonimo: str
    estado: str
    especialista_id: UUID | None = None
    actualizado_en: datetime


class CasoListResponse(BaseModel):
    items: list[CasoItem]
    total: int


class CasoHistorialItem(BaseModel):
    id: UUID
    estado_origen: str | None = None
    estado_destino: str
    usuario_id: UUID
    timestamp: datetime
    detalle: dict[str, Any] | None = None


class CasoDetalleResponse(BaseModel):
    id: UUID
    codigo_seudonimo: str
    estado: str
    especialista_id: UUID | None = None
    created_at: datetime
    updated_at: datetime
    ultimo_historial: CasoHistorialItem | None = None


class CasoEstadoPatch(BaseModel):
    estado_destino: str
    motivo: str | None = None


class CasoEstadoResponse(BaseModel):
    caso_id: UUID
    estado_origen: str | None = None
    estado_destino: str
    timestamp: datetime


class CasoReasignarRequest(BaseModel):
    nuevo_especialista_id: UUID
    motivo: str


class CasoReasignarResponse(BaseModel):
    caso_id: UUID
    especialista_id: UUID
    auditado_en: datetime


class EspecialistaDisponibleItem(BaseModel):
    id: UUID
    email: str
