"""Modelos de escenarios y estaciones Jetson (RF-19..RF-25, RF-43)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import Index
from sqlmodel import Field, SQLModel

from app.models.enums import EstadoEjecucion, EstadoEstacion
from app.models.types import (
    bool_col,
    int_col,
    jsonb_col,
    str_col,
    ts_col,
    ts_now,
    uuid_col,
    uuid_pk,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Escenario(SQLModel, table=True):
    """Escenario de estación física con instrucciones multimodales (RF-19)."""

    __tablename__ = "escenario"
    __table_args__ = (
        Index("ix_escenario_activo", "activo"),
        Index(
            "ix_escenario_instrucciones_gin",
            "instrucciones",
            postgresql_using="gin",
        ),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    nombre: str = Field(sa_column=str_col(100))
    instrucciones: dict[str, Any] = Field(sa_column=jsonb_col())
    duracion_seg: int = Field(sa_column=int_col())
    mediciones: dict[str, Any] = Field(sa_column=jsonb_col())
    reglas_seguridad: Optional[dict[str, Any]] = Field(
        default=None, sa_column=jsonb_col(nullable=True)
    )
    version: int = Field(default=1, sa_column=int_col(default=1))
    activo: bool = Field(default=True, sa_column=bool_col(default=True))


class EstacionJetson(SQLModel, table=True):
    """Registro de estaciones Jetson con heartbeat (RF-20, RF-43)."""

    __tablename__ = "estacion_jetson"
    __table_args__ = (
        Index("ix_estacion_jetson_estado", "estado"),
        Index("ix_estacion_jetson_ultimo_heartbeat", "ultimo_heartbeat"),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    nombre: str = Field(sa_column=str_col(100))
    ip: str = Field(sa_column=str_col(45))
    estado: EstadoEstacion = Field(
        default=EstadoEstacion.OFFLINE,
        sa_column=str_col(20),
    )
    ultimo_heartbeat: Optional[datetime] = Field(
        default=None, sa_column=ts_col(nullable=True)
    )
    version_agente: Optional[str] = Field(
        default=None, sa_column=str_col(30, nullable=True)
    )


class EstacionEjecucion(SQLModel, table=True):
    """Ejecución de escenario en estación (RF-21, RF-24, RF-25)."""

    __tablename__ = "estacion_ejecucion"
    __table_args__ = (
        Index("ix_estacion_ejecucion_caso_id", "caso_id"),
        Index("ix_estacion_ejecucion_estado", "estado"),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    caso_id: UUID = Field(sa_column=uuid_col(foreign_key="caso.id"))
    escenario_id: UUID = Field(sa_column=uuid_col(foreign_key="escenario.id"))
    estacion_id: UUID = Field(sa_column=uuid_col(foreign_key="estacion_jetson.id"))
    estado: EstadoEjecucion = Field(
        default=EstadoEjecucion.INICIADA,
        sa_column=str_col(20),
    )
    consentimiento_video: bool = Field(
        default=False, sa_column=bool_col(default=False)
    )
    video_path: Optional[str] = Field(
        default=None, sa_column=str_col(500, nullable=True)
    )
    mediciones: Optional[dict[str, Any]] = Field(
        default=None, sa_column=jsonb_col(nullable=True)
    )
    iniciada_en: datetime = Field(default_factory=_utcnow, sa_column=ts_now())
    terminada_en: Optional[datetime] = Field(
        default=None, sa_column=ts_col(nullable=True)
    )
