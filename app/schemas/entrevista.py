"""Schemas Pydantic de entrevista simulada adaptativa (RF-12..RF-18)."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class AudioUploadResponse(BaseModel):
    audio_path: str
    filename: str
    size_bytes: int


class EntrevistaIniciarRequest(BaseModel):
    modalidad: str


class PreguntaItem(BaseModel):
    pregunta_id: UUID
    texto: str
    fase: str
    audio_url: str | None = None


class EntrevistaIniciarResponse(BaseModel):
    entrevista_id: UUID
    modalidad: str
    primera_pregunta: PreguntaItem | None = None
    iniciada_en: datetime


class TurnoCreateRequest(BaseModel):
    pregunta_id: UUID
    respuesta_texto: str | None = None
    respuesta_audio_path: str | None = None
    timestamp_inicio: datetime
    timestamp_fin: datetime | None = None


class TurnoCreateResponse(BaseModel):
    turno_id: UUID
    transcript: str | None = None
    resumen: str | None = None
    cita: str | None = None
    siguiente_pregunta: PreguntaItem | None = None


class EntrevistaEstadoResponse(BaseModel):
    entrevista_id: UUID
    estado: str
    timestamp: datetime


class AyudaRequest(BaseModel):
    mensaje: str


class AyudaResponse(BaseModel):
    enviado: bool
    timestamp: datetime
    alerta_id: UUID | None = None


class AyudaAlertaItem(BaseModel):
    alerta_id: UUID
    entrevista_id: UUID
    caso_id: UUID
    mensaje: str
    usuario_id: UUID
    creado_en: datetime
    atendida: bool = False
    atendida_en: datetime | None = None


class TranscripcionTurnoItem(BaseModel):
    turno_id: UUID
    pregunta_id: UUID
    transcript: str | None = None
    timestamp_inicio: datetime
    timestamp_fin: datetime | None = None
    cita: str | None = None
    resumen: str | None = None
