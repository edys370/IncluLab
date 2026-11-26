"""Schemas Pydantic de estaciones Jetson, escenarios y mediciones (RF-19..RF-25)."""

from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel


class EstacionRegistroRequest(BaseModel):
    nombre: str
    ip: str
    version_agente: Optional[str] = None


class EstacionRegistroResponse(BaseModel):
    estacion_id: UUID
    estado: str
    registrado_en: datetime


class EstacionHeartbeatResponse(BaseModel):
    estacion_id: UUID
    estado: str
    ultimo_heartbeat: datetime


class EstacionItem(BaseModel):
    id: UUID
    nombre: str
    ip: str
    estado: str
    ultimo_heartbeat: Optional[datetime] = None
    version_agente: Optional[str] = None


class EscenarioAsignarRequest(BaseModel):
    caso_id: UUID
    escenario_id: UUID
    consentimiento_video: bool = False


class EscenarioAsignarResponse(BaseModel):
    ejecucion_id: UUID
    estado: str


class ParadaResponse(BaseModel):
    ejecucion_id: Optional[UUID] = None
    estado: str
    timestamp: datetime


class MedicionesRequest(BaseModel):
    ejecucion_id: UUID
    mediciones: Dict[str, Any]
    video_path: Optional[str] = None


class MedicionesResponse(BaseModel):
    guardado: bool
