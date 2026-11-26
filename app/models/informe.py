"""Modelos de informe, auditoría, estadísticas y exportación (RF-37..RF-44)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import Index
from sqlmodel import Field, SQLModel

from app.models.enums import EstadoInforme
from app.models.types import (
    int_col,
    jsonb_col,
    str_col,
    text_col,
    ts_col,
    ts_now,
    uuid_col,
    uuid_pk,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Informe(SQLModel, table=True):
    """Informe final PDF accesible (RF-37, RF-38)."""

    __tablename__ = "informe"
    __table_args__ = (
        Index("ix_informe_caso_id", "caso_id"),
        Index("ix_informe_estado", "estado"),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    caso_id: UUID = Field(sa_column=uuid_col(foreign_key="caso.id"))
    perfil_id: UUID = Field(sa_column=uuid_col(foreign_key="perfil_funcional.id"))
    estado: EstadoInforme = Field(
        default=EstadoInforme.BORRADOR,
        sa_column=str_col(20),
    )
    contenido_html: Optional[str] = Field(
        default=None, sa_column=text_col(nullable=True)
    )
    pdf_path: Optional[str] = Field(
        default=None, sa_column=str_col(500, nullable=True)
    )
    aprobado_por: Optional[UUID] = Field(
        default=None,
        sa_column=uuid_col(nullable=True, foreign_key="usuario.id"),
    )
    aprobado_en: Optional[datetime] = Field(
        default=None, sa_column=ts_col(nullable=True)
    )


class Auditoria(SQLModel, table=True):
    """Bitácora de auditoría inmutable (RF-41). Solo INSERT desde la aplicación."""

    __tablename__ = "auditoria"
    __table_args__ = (
        Index("ix_auditoria_timestamp", "timestamp"),
        Index("ix_auditoria_usuario_id", "usuario_id"),
        Index("ix_auditoria_entidad_entidad_id", "entidad", "entidad_id"),
        Index("ix_auditoria_detalle_gin", "detalle", postgresql_using="gin"),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    usuario_id: UUID = Field(sa_column=uuid_col(foreign_key="usuario.id"))
    accion: str = Field(sa_column=str_col(50))
    entidad: str = Field(sa_column=str_col(50))
    entidad_id: UUID = Field(sa_column=uuid_col())
    detalle: Optional[dict[str, Any]] = Field(
        default=None, sa_column=jsonb_col(nullable=True)
    )
    timestamp: datetime = Field(default_factory=_utcnow, sa_column=ts_now())


class EstadisticaAgregada(SQLModel, table=True):
    """Estadísticas anonimizadas con grupos ≥5 (RF-39)."""

    __tablename__ = "estadistica_agregada"
    __table_args__ = (
        Index("ix_estadistica_agregada_tipo_periodo", "tipo", "periodo"),
        Index("ix_estadistica_agregada_datos_gin", "datos", postgresql_using="gin"),
    )

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    tipo: str = Field(sa_column=str_col(50))
    periodo: str = Field(sa_column=str_col(20))
    datos: dict[str, Any] = Field(sa_column=jsonb_col())


class ExportacionCsv(SQLModel, table=True):
    """Registro de exportaciones CSV anonimizadas (RF-44)."""

    __tablename__ = "exportacion_csv"

    id: UUID = Field(default_factory=uuid4, sa_column=uuid_pk())
    usuario_id: UUID = Field(sa_column=uuid_col(foreign_key="usuario.id"))
    periodo: str = Field(sa_column=str_col(20))
    ruta_archivo: str = Field(sa_column=str_col(500))
    filas_exportadas: int = Field(sa_column=int_col())
    created_at: datetime = Field(default_factory=_utcnow, sa_column=ts_now())


ExportacionCSV = ExportacionCsv
