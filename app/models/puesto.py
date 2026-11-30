"""Modelos de puestos, ajustes razonables y compatibilidad (RF-29..RF-35)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, Index
from sqlmodel import Field, SQLModel

from app.models.enums import EstadoPuesto
from app.models.types import (
    bool_col,
    int_col,
    jsonb_col,
    str_col,
    text_col,
    ts_now,
    uuid_col,
    uuid_pk,
)


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Puesto(SQLModel, table=True):
    """Catálogo de puestos con demandas laborales (RF-29, RF-30)."""

    __tablename__ = "puesto"
    __table_args__ = (
        Index("ix_puesto_codigo", "codigo", unique=True),
        Index("ix_puesto_estado", "estado"),
        Index("ix_puesto_demandas_gin", "demandas", postgresql_using="gin"),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    codigo: str = Field(sa_column=str_col(50, unique=True))
    nombre: str = Field(sa_column=str_col(200))
    demandas: dict[str, Any] = Field(sa_column=jsonb_col())
    condiciones_entorno: dict[str, Any] | None = Field(
        default=None, sa_column=jsonb_col(nullable=True)
    )
    fuente: str | None = Field(default=None, sa_column=str_col(100, nullable=True))
    estado: EstadoPuesto = Field(
        default=EstadoPuesto.BORRADOR,
        sa_column=str_col(20),
    )
    version: int = Field(default=1, sa_column=int_col(default=1))


class AjusteRazonable(SQLModel, table=True):
    """Biblioteca de ajustes razonables JAN (RF-31)."""

    __tablename__ = "ajuste_razonable"
    __table_args__ = (
        Index("ix_ajuste_razonable_dimension", "dimension"),
        Index("ix_ajuste_razonable_activo", "activo"),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    dimension: str = Field(sa_column=str_col(50))
    limitacion: str = Field(sa_column=str_col(100))
    descripcion: str = Field(sa_column=text_col())
    costo_estimado: str | None = Field(
        default=None, sa_column=str_col(50, nullable=True)
    )
    referencia: str | None = Field(
        default=None, sa_column=str_col(200, nullable=True)
    )
    activo: bool = Field(default=True, sa_column=bool_col(default=True))


class Compatibilidad(SQLModel, table=True):
    """Resultado de compatibilidad perfil-puesto 0-100 (RF-32..RF-35)."""

    __tablename__ = "compatibilidad"
    __table_args__ = (
        Index("ix_compatibilidad_perfil_id", "perfil_id"),
        Index("ix_compatibilidad_puntaje", "puntaje"),
        CheckConstraint(
            "puntaje >= 0 AND puntaje <= 100",
            name="ck_compatibilidad_puntaje_rango",
        ),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    perfil_id: UUID = Field(sa_column=uuid_col(foreign_key="perfil_funcional.id"))
    puesto_id: UUID = Field(sa_column=uuid_col(foreign_key="puesto.id"))
    puntaje: int = Field(sa_column=int_col())
    con_ajustes: bool = Field(default=False, sa_column=bool_col(default=False))
    desglose: dict[str, Any] = Field(sa_column=jsonb_col())
    brechas: dict[str, Any] | list[Any] = Field(sa_column=jsonb_col())
    ajustes_sugeridos: dict[str, Any] | list[Any] | None = Field(
        default=None, sa_column=jsonb_col(nullable=True)
    )
    motivo_descarte: str | None = Field(
        default=None, sa_column=text_col(nullable=True)
    )
    creado_en: datetime = Field(default_factory=_utcnow, sa_column=ts_now())
