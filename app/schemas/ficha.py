"""Schemas Pydantic de ficha funcional CIF y búsqueda (RF-06..RF-11)."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel


class FactorEntornoSchema(BaseModel):
    codigo: str
    tipo: str
    descripcion: Optional[str] = None


class InteresLaboralSchema(BaseModel):
    tipo: str
    contenido: str
    transcript: Optional[str] = None


class FichaResponse(BaseModel):
    ficha_id: UUID
    caso_id: UUID
    version: int
    datos: Dict[str, Any]
    factores_entorno: List[FactorEntornoSchema] = []
    intereses: List[InteresLaboralSchema] = []
    created_by: UUID
    created_at: datetime


class FichaUpdateRequest(BaseModel):
    datos: Dict[str, Any]
    factores_entorno: List[FactorEntornoSchema] = []
    intereses: List[InteresLaboralSchema] = []


class FichaVersionItem(BaseModel):
    ficha_id: UUID
    version: int
    created_by: UUID
    created_at: datetime
    datos: Dict[str, Any]


class CifBuscarItem(BaseModel):
    codigo: str
    descripcion: str
    dominio: str
