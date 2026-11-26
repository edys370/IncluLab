"""Schemas Pydantic de entrevista simulada adaptativa (RF-12..RF-18)."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class EntrevistaIniciarRequest(BaseModel):
    modalidad: str


class PreguntaItem(BaseModel):
    pregunta_id: UUID
    texto: str
    fase: str


class EntrevistaIniciarResponse(BaseModel):
    entrevista_id: UUID
    modalidad: str
    primera_pregunta: Optional[PreguntaItem] = None
    iniciada_en: datetime


class TurnoCreateRequest(BaseModel):
    pregunta_id: UUID
    respuesta_texto: Optional[str] = None
    respuesta_audio_path: Optional[str] = None
    timestamp_inicio: datetime
    timestamp_fin: Optional[datetime] = None


class TurnoCreateResponse(BaseModel):
    turno_id: UUID
    transcript: Optional[str] = None
    resumen: Optional[str] = None
    cita: Optional[str] = None
    siguiente_pregunta: Optional[PreguntaItem] = None


class EntrevistaEstadoResponse(BaseModel):
    entrevista_id: UUID
    estado: str
    timestamp: datetime


class AyudaRequest(BaseModel):
    mensaje: str


class AyudaResponse(BaseModel):
    enviado: bool
    timestamp: datetime


class TranscripcionTurnoItem(BaseModel):
    turno_id: UUID
    pregunta_id: UUID
    transcript: Optional[str] = None
    timestamp_inicio: datetime
    timestamp_fin: Optional[datetime] = None
    cita: Optional[str] = None
    resumen: Optional[str] = None
