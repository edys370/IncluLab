"""Schemas Pydantic de auditoría inmutable y estadísticas anonimizadas (RF-39, RF-41)."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel


class AuditoriaItem(BaseModel):
    id: UUID
    usuario_id: UUID
    accion: str
    entidad: str
    entidad_id: UUID
    detalle: Optional[Dict[str, Any]] = None
    timestamp: datetime


class EstadisticasResponse(BaseModel):
    tipo: str
    periodo: str
    grupos: List[Dict[str, Any]]
    total_registros: int
