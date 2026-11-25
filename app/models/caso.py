"""Modelos de caso, historial y consentimiento (RF-01..RF-05)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import Index, text
from sqlmodel import Field, SQLModel

from app.models.enums import AceptadoPor, EstadoCaso, TipoDocumentoConsentimiento
from app.models.types import jsonb_col, str_col, ts_col, ts_now, uuid_col, uuid_pk


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Caso(SQLModel, table=True):
    """Caso de persona evaluada con código seudónimo (RF-02)."""

    __tablename__ = "caso"
    __table_args__ = (
        Index("ix_caso_codigo_seudonimo", "codigo_seudonimo", unique=True),
        Index("ix_caso_estado", "estado"),
        Index("ix_caso_especialista_id", "especialista_id"),
        Index("ix_caso_updated_at", "updated_at"),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    codigo_seudonimo: str = Field(sa_column=str_col(50, unique=True))
    estado: EstadoCaso = Field(
        default=EstadoCaso.REGISTRADO,
        sa_column=str_col(30),
    )
    especialista_id: Optional[UUID] = Field(
        default=None,
        sa_column=uuid_col(nullable=True, foreign_key="usuario.id"),
    )
    created_at: datetime = Field(default_factory=_utcnow, sa_column=ts_now())
    updated_at: datetime = Field(default_factory=_utcnow, sa_column=ts_now())


class CasoHistorial(SQLModel, table=True):
    """Transiciones de estado de caso (auditoría de máquina de estados)."""

    __tablename__ = "caso_historial"
    __table_args__ = (
        Index("ix_caso_historial_caso_id", "caso_id"),
        Index("ix_caso_historial_timestamp", "timestamp"),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    caso_id: UUID = Field(sa_column=uuid_col(foreign_key="caso.id"))
    estado_origen: Optional[EstadoCaso] = Field(
        default=None, sa_column=str_col(30, nullable=True)
    )
    estado_destino: EstadoCaso = Field(sa_column=str_col(30))
    usuario_id: UUID = Field(sa_column=uuid_col(foreign_key="usuario.id"))
    timestamp: datetime = Field(default_factory=_utcnow, sa_column=ts_now())
    detalle: Optional[dict[str, Any]] = Field(
        default=None, sa_column=jsonb_col(nullable=True)
    )


class Consentimiento(SQLModel, table=True):
    """Consentimiento informado registrado o revocado (RF-03, RF-04)."""

    __tablename__ = "consentimiento"
    __table_args__ = (
        Index("ix_consentimiento_caso_id", "caso_id", unique=True),
        Index(
            "ix_consentimiento_revocado_en",
            "revocado_en",
            postgresql_where=text("revocado_en IS NOT NULL"),
        ),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    caso_id: UUID = Field(
        sa_column=uuid_col(foreign_key="caso.id", unique=True)
    )
    version: str = Field(sa_column=str_col(20))
    alcance: dict[str, Any] = Field(sa_column=jsonb_col())
    aceptado_por: AceptadoPor = Field(sa_column=str_col(20))
    aceptado_en: datetime = Field(default_factory=_utcnow, sa_column=ts_now())
    revocado_en: Optional[datetime] = Field(
        default=None, sa_column=ts_col(nullable=True)
    )
    tipo_documento: Optional[TipoDocumentoConsentimiento] = Field(
        default=None, sa_column=str_col(30, nullable=True)
    )
