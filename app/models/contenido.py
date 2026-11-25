"""Modelo de versionado de contenido (RF-42, RNF-19)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import Index
from sqlmodel import Field, SQLModel

from app.models.enums import TipoContenidoVersion
from app.models.types import bool_col, int_col, jsonb_col, str_col, ts_now, uuid_pk


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ContenidoVersion(SQLModel, table=True):
    """Versionado de preguntas, rúbricas, escenarios, puestos, ajustes y pesos."""

    __tablename__ = "contenido_version"
    __table_args__ = (
        Index("ix_contenido_version_tipo_version", "tipo", "version"),
        Index("ix_contenido_version_activo", "activo"),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    tipo: TipoContenidoVersion = Field(sa_column=str_col(30))
    version: int = Field(sa_column=int_col())
    datos: dict[str, Any] = Field(sa_column=jsonb_col())
    created_at: datetime = Field(default_factory=_utcnow, sa_column=ts_now())
    activo: bool = Field(default=True, sa_column=bool_col(default=True))
