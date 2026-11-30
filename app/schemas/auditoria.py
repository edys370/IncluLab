"""Schemas Pydantic de auditoría inmutable y estadísticas anonimizadas (RF-39, RF-41)."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class AuditoriaItem(BaseModel):
    id: UUID
    usuario_id: UUID
    accion: str
    entidad: str
    entidad_id: UUID
    detalle: dict[str, Any] | None = None
    timestamp: datetime


class EstadisticasResponse(BaseModel):
    tipo: str
    periodo: str
    grupos: list[dict[str, Any]]
    total_registros: int
