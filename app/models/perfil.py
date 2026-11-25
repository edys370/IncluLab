"""Modelo de perfil funcional-laboral (RF-26..RF-28)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import Index
from sqlmodel import Field, SQLModel

from app.models.types import (
    bool_col,
    int_col,
    jsonb_col,
    text_col,
    ts_col,
    ts_now,
    uuid_col,
    uuid_pk,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class PerfilFuncional(SQLModel, table=True):
    """Perfil funcional-laboral integrado con trazabilidad (RF-26..RF-28)."""

    __tablename__ = "perfil_funcional"
    __table_args__ = (
        Index("ix_perfil_funcional_caso_id", "caso_id"),
        Index("ix_perfil_funcional_aprobado", "aprobado"),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    caso_id: UUID = Field(sa_column=uuid_col(foreign_key="caso.id"))
    version: int = Field(default=1, sa_column=int_col(default=1))
    dimensiones: dict[str, Any] = Field(sa_column=jsonb_col())
    texto_borrador: Optional[str] = Field(
        default=None, sa_column=text_col(nullable=True)
    )
    aprobado: bool = Field(default=False, sa_column=bool_col(default=False))
    aprobado_por: Optional[UUID] = Field(
        default=None,
        sa_column=uuid_col(nullable=True, foreign_key="usuario.id"),
    )
    aprobado_en: Optional[datetime] = Field(
        default=None, sa_column=ts_col(nullable=True)
    )
