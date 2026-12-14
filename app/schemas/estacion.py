"""Schemas Pydantic de estaciones Jetson, escenarios y mediciones (RF-19..RF-25)."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class EstacionRegistroRequest(BaseModel):
    nombre: str
    ip: str
    version_agente: str | None = None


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
    ultimo_heartbeat: datetime | None = None
    version_agente: str | None = None


class EscenarioAsignarRequest(BaseModel):
    caso_id: UUID
    escenario_id: UUID
    consentimiento_video: bool = False


class EscenarioAsignarResponse(BaseModel):
    ejecucion_id: UUID
    estado: str


class ParadaResponse(BaseModel):
    ejecucion_id: UUID | None = None
    estado: str
    timestamp: datetime


class MedicionesRequest(BaseModel):
    ejecucion_id: UUID
    mediciones: dict[str, Any]
    video_path: str | None = None


class MedicionesResponse(BaseModel):
    guardado: bool


class EscenarioItem(BaseModel):
    escenario_id: UUID
    nombre: str
    duracion_seg: int
    instrucciones: dict[str, Any]
    activo: bool


class EscenarioCreateRequest(BaseModel):
    nombre: str
    instrucciones: dict[str, Any]
    duracion_seg: int
    mediciones: dict[str, Any] = {}
    reglas_seguridad: dict[str, Any] | None = None
    activo: bool = True


class EscenarioUpdateRequest(BaseModel):
    nombre: str | None = None
    instrucciones: dict[str, Any] | None = None
    duracion_seg: int | None = None
    mediciones: dict[str, Any] | None = None
    reglas_seguridad: dict[str, Any] | None = None
    activo: bool | None = None
