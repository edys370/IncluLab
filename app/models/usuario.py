"""Modelos de usuario y sesión (RF-01, RF-40)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy import Index, text
from sqlmodel import Field, SQLModel

from app.models.enums import RolUsuario
from app.models.types import bool_col, int_col, str_col, ts_col, ts_now, uuid_col, uuid_pk


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Usuario(SQLModel, table=True):
    """Usuario del sistema: especialista, coordinación o admin."""

    __tablename__ = "usuario"
    __table_args__ = (
        Index("ix_usuario_email", "email", unique=True),
        Index("ix_usuario_rol", "rol"),
        Index("ix_usuario_activo", "activo"),
        Index(
            "ix_usuario_bloqueado_hasta",
            "bloqueado_hasta",
            postgresql_where=text("bloqueado_hasta IS NOT NULL"),
        ),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    email: str = Field(sa_column=str_col(255, unique=True))
    password_hash: str = Field(sa_column=str_col(255))
    rol: RolUsuario = Field(sa_column=str_col(20))
    activo: bool = Field(default=True, sa_column=bool_col(default=True))
    two_factor_secret: Optional[str] = Field(
        default=None, sa_column=str_col(255, nullable=True)
    )
    intentos_fallidos: int = Field(default=0, sa_column=int_col(default=0))
    bloqueado_hasta: Optional[datetime] = Field(
        default=None, sa_column=ts_col(nullable=True)
    )
    created_at: datetime = Field(default_factory=_utcnow, sa_column=ts_now())
    updated_at: datetime = Field(default_factory=_utcnow, sa_column=ts_now())


class Sesion(SQLModel, table=True):
    """Sesión activa con token hasheado y revocación."""

    __tablename__ = "sesion"
    __table_args__ = (
        Index("ix_sesion_usuario_id", "usuario_id"),
        Index("ix_sesion_token_hash", "token_hash", unique=True),
        Index(
            "ix_sesion_expira_en_activo",
            "expira_en",
            postgresql_where=text("activo = true"),
        ),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    usuario_id: UUID = Field(sa_column=uuid_col(foreign_key="usuario.id"))
    token_hash: str = Field(sa_column=str_col(255, unique=True))
    activo: bool = Field(default=True, sa_column=bool_col(default=True))
    expira_en: datetime = Field(sa_column=ts_col(nullable=False))
    created_at: datetime = Field(default_factory=_utcnow, sa_column=ts_now())
