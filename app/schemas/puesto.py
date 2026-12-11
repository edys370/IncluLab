"""Schemas Pydantic de puestos, ajustes razonables y compatibilidad (RF-29..RF-35)."""

from typing import Any
from uuid import UUID

from pydantic import BaseModel


class PuestoItem(BaseModel):
    id: UUID
    codigo: str
    nombre: str
    demandas: dict[str, Any]
    condiciones_entorno: dict[str, Any] | None = None
    fuente: str | None = None
    estado: str
    version: int


class PuestoCreateRequest(BaseModel):
    codigo: str
    nombre: str
    demandas: dict[str, Any]
    condiciones_entorno: dict[str, Any] | None = None
    fuente: str | None = None


class PuestoPatchRequest(BaseModel):
    nombre: str | None = None
    demandas: dict[str, Any] | None = None
    condiciones_entorno: dict[str, Any] | None = None
    fuente: str | None = None
    estado: str | None = None


class AjusteRazonableItem(BaseModel):
    id: UUID
    dimension: str
    limitacion: str
    descripcion: str
    costo_estimado: str | None = None
    referencia: str | None = None
    activo: bool


class AjusteCreateRequest(BaseModel):
    dimension: str
    limitacion: str
    descripcion: str
    costo_estimado: str | None = None
    referencia: str | None = None
    activo: bool = True


class OnetImportItem(BaseModel):
    onet_code: str
    title: str
    skills: dict[str, Any] = {}
    abilities: dict[str, Any] = {}
    work_context: dict[str, Any] = {}


class OnetImportRequest(BaseModel):
    items: list[OnetImportItem]


class OnetImportResponse(BaseModel):
    importados: int
    puestos: list[PuestoItem]


class CompatibilidadCalcularRequest(BaseModel):
    perfil_id: UUID
    puesto_id: UUID
    con_ajustes: bool = False


class CompatibilidadCalcularResponse(BaseModel):
    compatibilidad_id: UUID
    puntaje: int
    desglose: dict[str, Any]
    brechas: list[dict[str, Any]]
    ajustes_sugeridos: list[dict[str, Any]]
    variables_excluidas: list[str]


class CompatibilidadRankingItem(BaseModel):
    compatibilidad_id: UUID
    puesto_id: UUID
    puesto_nombre: str
    puntaje: int
    con_ajustes: bool
    desglose: dict[str, Any]
    brechas: list[dict[str, Any]]
    ajustes_sugeridos: list[dict[str, Any]]
    motivo_descarte: str | None = None


class CompatibilidadDescartarRequest(BaseModel):
    motivo: str


class CompatibilidadDescartarResponse(BaseModel):
    guardado: bool
    motivo: str
