"""Schemas Pydantic de ficha funcional CIF y búsqueda (RF-06..RF-11)."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class FactorEntornoSchema(BaseModel):
    codigo: str
    tipo: str
    descripcion: str | None = None


class InteresLaboralSchema(BaseModel):
    tipo: str
    contenido: str
    transcript: str | None = None


class FichaResponse(BaseModel):
    ficha_id: UUID
    caso_id: UUID
    version: int
    datos: dict[str, Any]
    factores_entorno: list[FactorEntornoSchema] = []
    intereses: list[InteresLaboralSchema] = []
    created_by: UUID
    created_at: datetime


class FichaUpdateRequest(BaseModel):
    datos: dict[str, Any]
    factores_entorno: list[FactorEntornoSchema] = []
    intereses: list[InteresLaboralSchema] = []


class FichaVersionItem(BaseModel):
    ficha_id: UUID
    version: int
    created_by: UUID
    created_at: datetime
    datos: dict[str, Any]


class CifBuscarItem(BaseModel):
    codigo: str
    descripcion: str
    dominio: str


class CifCodigoCreateRequest(BaseModel):
    codigo: str
    descripcion: str
    dominio: str
