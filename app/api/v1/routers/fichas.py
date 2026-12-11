"""Router de ficha funcional CIF, versionado y búsqueda en español (RF-06..RF-11)."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.deps import get_db, require_role
from app.schemas.ficha import (
    CifBuscarItem,
    CifCodigoCreateRequest,
    FichaResponse,
    FichaUpdateRequest,
    FichaVersionItem,
)
from app.services import ficha_service

router = APIRouter(tags=["fichas"])


@router.get(
    "/fichas/{caso_id}",
    response_model=FichaResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener ficha funcional CIF",
)
def obtener_ficha(
    caso_id: UUID,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Retorna la versión vigente de la ficha funcional CIF de un caso."""
    return ficha_service.obtener_ficha(db=db, caso_id=caso_id, usuario=current_user)


@router.put(
    "/fichas/{caso_id}",
    response_model=FichaResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar ficha funcional CIF",
)
def actualizar_ficha(
    caso_id: UUID,
    payload: FichaUpdateRequest,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Guarda una nueva versión de la ficha CIF con factores de entorno e intereses."""
    return ficha_service.actualizar_ficha(
        db=db, caso_id=caso_id, payload=payload, usuario=current_user
    )


@router.get(
    "/fichas/{caso_id}/versiones",
    response_model=list[FichaVersionItem],
    status_code=status.HTTP_200_OK,
    summary="Listar historial de versiones de la ficha",
)
def listar_versiones(
    caso_id: UUID,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Lista las versiones históricas de la ficha indicando autor y fecha."""
    return ficha_service.listar_versiones(
        db=db, caso_id=caso_id, usuario=current_user
    )


@router.get(
    "/cif/buscar",
    response_model=list[CifBuscarItem],
    status_code=status.HTTP_200_OK,
    summary="Buscar códigos CIF en español",
)
def buscar_cif(
    q: str = Query(..., min_length=1, description="Término de búsqueda en español"),
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Busca códigos CIF por descripción en español (full-text search)."""
    return ficha_service.buscar_cif(db=db, query=q)


@router.get(
    "/cif/esquema",
    response_model=list[CifBuscarItem],
    status_code=status.HTTP_200_OK,
    summary="Obtener esquema dinámico de códigos CIF",
)
def obtener_esquema_cif(
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Retorna catálogo CIF activo combinando catálogo base y códigos dinámicos (RF-11)."""
    return ficha_service.obtener_esquema_cif(db=db)


@router.post(
    "/cif/codigos",
    response_model=CifBuscarItem,
    status_code=status.HTTP_201_CREATED,
    summary="Agregar código CIF al esquema dinámico",
)
def agregar_codigo_cif(
    payload: CifCodigoCreateRequest,
    current_user=Depends(require_role("coordinador", "admin")),
    db=Depends(get_db),
):
    """Agrega un nuevo código CIF al esquema dinámico versionado (RF-11)."""
    return ficha_service.agregar_codigo_cif(
        db=db, payload=payload, usuario=current_user
    )
