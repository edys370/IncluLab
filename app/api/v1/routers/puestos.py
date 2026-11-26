"""Router de catálogo de puestos, demandas y biblioteca de ajustes razonables (RF-29..RF-31)."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status

from app.core.deps import get_db, require_role
from app.schemas.puesto import (
    AjusteRazonableItem,
    PuestoCreateRequest,
    PuestoItem,
)
from app.services import puesto_service

router = APIRouter(tags=["puestos"])


@router.get(
    "/puestos",
    response_model=List[PuestoItem],
    status_code=status.HTTP_200_OK,
    summary="Listar catálogo de puestos",
)
def listar_puestos(
    estado: Optional[str] = Query(default=None),
    dimension: Optional[str] = Query(default=None),
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Lista puestos con sus demandas funcionales en formato JSONB."""
    return puesto_service.listar_puestos(db=db, estado=estado, dimension=dimension)


@router.post(
    "/puestos",
    response_model=PuestoItem,
    status_code=status.HTTP_201_CREATED,
    summary="Crear puesto en catálogo",
)
def crear_puesto(
    payload: PuestoCreateRequest,
    current_user=Depends(require_role("coordinador", "admin")),
    db=Depends(get_db),
):
    """Crea un puesto nuevo en estado borrador por defecto."""
    return puesto_service.crear_puesto(db=db, payload=payload, usuario=current_user)


@router.get(
    "/ajustes",
    response_model=List[AjusteRazonableItem],
    status_code=status.HTTP_200_OK,
    summary="Listar ajustes razonables",
)
def listar_ajustes(
    dimension: Optional[str] = Query(default=None),
    limitacion: Optional[str] = Query(default=None),
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Lista ajustes razonables JAN filtrables por dimensión y limitación."""
    return puesto_service.listar_ajustes(
        db=db, dimension=dimension, limitacion=limitacion
    )
