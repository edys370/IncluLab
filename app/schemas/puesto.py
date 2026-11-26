"""Schemas Pydantic de puestos, ajustes razonables y compatibilidad (RF-29..RF-35)."""

from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel


class PuestoItem(BaseModel):
    id: UUID
    codigo: str
    nombre: str
    demandas: Dict[str, Any]
    condiciones_entorno: Optional[Dict[str, Any]] = None
    fuente: Optional[str] = None
    estado: str
    version: int


class PuestoCreateRequest(BaseModel):
    codigo: str
    nombre: str
    demandas: Dict[str, Any]
    condiciones_entorno: Optional[Dict[str, Any]] = None
    fuente: Optional[str] = None


class AjusteRazonableItem(BaseModel):
    id: UUID
    dimension: str
    limitacion: str
    descripcion: str
    costo_estimado: Optional[str] = None
    referencia: Optional[str] = None
    activo: bool


class CompatibilidadCalcularRequest(BaseModel):
    perfil_id: UUID
    puesto_id: UUID
    con_ajustes: bool = False


class CompatibilidadCalcularResponse(BaseModel):
    compatibilidad_id: UUID
    puntaje: int
    desglose: Dict[str, Any]
    brechas: List[Dict[str, Any]]
    ajustes_sugeridos: List[Dict[str, Any]]
    variables_excluidas: List[str]


class CompatibilidadRankingItem(BaseModel):
    compatibilidad_id: UUID
    puesto_id: UUID
    puesto_nombre: str
    puntaje: int
    con_ajustes: bool
    desglose: Dict[str, Any]
    brechas: List[Dict[str, Any]]
    ajustes_sugeridos: List[Dict[str, Any]]
    motivo_descarte: Optional[str] = None


class CompatibilidadDescartarRequest(BaseModel):
    motivo: str


class CompatibilidadDescartarResponse(BaseModel):
    guardado: bool
    motivo: str
