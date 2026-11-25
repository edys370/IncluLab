"""Modelos de ficha funcional CIF, factores e intereses (RF-06..RF-11)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import Index
from sqlmodel import Field, SQLModel

from app.models.enums import TipoFactorEntorno, TipoInteresLaboral
from app.models.types import (
    int_col,
    jsonb_col,
    str_col,
    text_col,
    ts_now,
    uuid_col,
    uuid_pk,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class FichaFuncional(SQLModel, table=True):
    """Ficha CIF con códigos y calificadores 0-4 (RF-06, RF-10, RF-11)."""

    __tablename__ = "ficha_funcional"
    __table_args__ = (
        Index("ix_ficha_funcional_caso_id", "caso_id"),
        Index("ix_ficha_funcional_version", "version"),
        Index("ix_ficha_funcional_datos_gin", "datos", postgresql_using="gin"),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    caso_id: UUID = Field(sa_column=uuid_col(foreign_key="caso.id"))
    version: int = Field(default=1, sa_column=int_col(default=1))
    datos: dict[str, Any] = Field(sa_column=jsonb_col())
    created_by: UUID = Field(sa_column=uuid_col(foreign_key="usuario.id"))
    created_at: datetime = Field(default_factory=_utcnow, sa_column=ts_now())
    updated_at: datetime = Field(default_factory=_utcnow, sa_column=ts_now())


class FactorEntorno(SQLModel, table=True):
    """Facilitadores y barreras del entorno (RF-08)."""

    __tablename__ = "factor_entorno"
    __table_args__ = (Index("ix_factor_entorno_ficha_id", "ficha_id"),)

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    ficha_id: UUID = Field(sa_column=uuid_col(foreign_key="ficha_funcional.id"))
    codigo: str = Field(sa_column=str_col(50))
    tipo: TipoFactorEntorno = Field(sa_column=str_col(20))
    descripcion: Optional[str] = Field(default=None, sa_column=text_col(nullable=True))


class InteresLaboral(SQLModel, table=True):
    """Intereses y preferencias laborales (RF-09)."""

    __tablename__ = "interes_laboral"
    __table_args__ = (Index("ix_interes_laboral_ficha_id", "ficha_id"),)

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    ficha_id: UUID = Field(sa_column=uuid_col(foreign_key="ficha_funcional.id"))
    tipo: TipoInteresLaboral = Field(sa_column=str_col(20))
    contenido: str = Field(sa_column=text_col())
    transcript: Optional[str] = Field(default=None, sa_column=text_col(nullable=True))
    timestamp: datetime = Field(default_factory=_utcnow, sa_column=ts_now())
