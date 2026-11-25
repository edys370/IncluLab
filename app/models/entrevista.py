"""Modelos de entrevista simulada adaptativa (RF-12..RF-16)."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy import Index
from sqlmodel import Field, SQLModel

from app.models.enums import EstadoEntrevista, FasePregunta, ModalidadEntrevista
from app.models.types import (
    bool_col,
    int_col,
    str_col,
    text_col,
    ts_col,
    uuid_col,
    uuid_pk,
)


class PreguntaBanco(SQLModel, table=True):
    """Banco de preguntas de entrevista por fase."""

    __tablename__ = "pregunta_banco"
    __table_args__ = (
        Index("ix_pregunta_banco_fase", "fase"),
        Index("ix_pregunta_banco_activo", "activo"),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    fase: FasePregunta = Field(sa_column=str_col(20))
    texto_original: str = Field(sa_column=text_col())
    dimension: Optional[str] = Field(default=None, sa_column=str_col(50, nullable=True))
    version: int = Field(default=1, sa_column=int_col(default=1))
    activo: bool = Field(default=True, sa_column=bool_col(default=True))


class Entrevista(SQLModel, table=True):
    """Entrevista simulada asociada a un caso (RF-12)."""

    __tablename__ = "entrevista"
    __table_args__ = (
        Index("ix_entrevista_caso_id", "caso_id"),
        Index("ix_entrevista_estado", "estado"),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    caso_id: UUID = Field(sa_column=uuid_col(foreign_key="caso.id"))
    estado: EstadoEntrevista = Field(
        default=EstadoEntrevista.PENDIENTE,
        sa_column=str_col(20),
    )
    modalidad: ModalidadEntrevista = Field(sa_column=str_col(20))
    iniciada_en: Optional[datetime] = Field(
        default=None, sa_column=ts_col(nullable=True)
    )
    terminada_en: Optional[datetime] = Field(
        default=None, sa_column=ts_col(nullable=True)
    )


class EntrevistaTurno(SQLModel, table=True):
    """Turno pregunta/respuesta con transcript y marcas de tiempo (RF-15, RF-16)."""

    __tablename__ = "entrevista_turno"
    __table_args__ = (
        Index("ix_entrevista_turno_entrevista_id", "entrevista_id"),
        Index("ix_entrevista_turno_timestamp_inicio", "timestamp_inicio"),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    entrevista_id: UUID = Field(sa_column=uuid_col(foreign_key="entrevista.id"))
    pregunta_id: UUID = Field(sa_column=uuid_col(foreign_key="pregunta_banco.id"))
    respuesta_texto: Optional[str] = Field(
        default=None, sa_column=text_col(nullable=True)
    )
    respuesta_audio_path: Optional[str] = Field(
        default=None, sa_column=str_col(500, nullable=True)
    )
    transcript: Optional[str] = Field(default=None, sa_column=text_col(nullable=True))
    timestamp_inicio: datetime = Field(sa_column=ts_col(nullable=False))
    timestamp_fin: Optional[datetime] = Field(
        default=None, sa_column=ts_col(nullable=True)
    )
    cita: Optional[str] = Field(default=None, sa_column=text_col(nullable=True))
    resumen: Optional[str] = Field(default=None, sa_column=text_col(nullable=True))
    correccion_usuario: bool = Field(
        default=False, sa_column=bool_col(default=False)
    )
