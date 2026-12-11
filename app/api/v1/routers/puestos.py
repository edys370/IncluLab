"""Router de catálogo de puestos, demandas y biblioteca de ajustes razonables (RF-29..RF-31)."""


from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.deps import get_db, require_role
from app.schemas.puesto import (
    AjusteCreateRequest,
    AjusteRazonableItem,
    OnetImportRequest,
    OnetImportResponse,
    PuestoCreateRequest,
    PuestoItem,
    PuestoPatchRequest,
)
from app.services import puesto_service

router = APIRouter(tags=["puestos"])


@router.get(
    "/puestos",
    response_model=list[PuestoItem],
    status_code=status.HTTP_200_OK,
    summary="Listar catálogo de puestos",
)
def listar_puestos(
    estado: str | None = Query(default=None),
    dimension: str | None = Query(default=None),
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


@router.patch(
    "/puestos/{puesto_id}",
    response_model=PuestoItem,
    status_code=status.HTTP_200_OK,
    summary="Actualizar o aprobar puesto",
)
def actualizar_puesto(
    puesto_id: UUID,
    payload: PuestoPatchRequest,
    current_user=Depends(require_role("coordinador", "admin")),
    db=Depends(get_db),
):
    """Actualiza estado (activo/borrador) o demandas de un puesto (RF-29, RF-30)."""
    return puesto_service.actualizar_puesto(
        db=db, puesto_id=puesto_id, payload=payload, usuario=current_user
    )


@router.post(
    "/puestos/importar-onet",
    response_model=OnetImportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Importar ocupaciones O*NET",
)
def importar_onet(
    payload: OnetImportRequest,
    current_user=Depends(require_role("coordinador", "admin")),
    db=Depends(get_db),
):
    """Importa ocupaciones O*NET como puestos en estado borrador (RF-30)."""
    return puesto_service.importar_onet(db=db, payload=payload, usuario=current_user)


@router.get(
    "/ajustes",
    response_model=list[AjusteRazonableItem],
    status_code=status.HTTP_200_OK,
    summary="Listar ajustes razonables",
)
def listar_ajustes(
    dimension: str | None = Query(default=None),
    limitacion: str | None = Query(default=None),
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Lista ajustes razonables JAN filtrables por dimensión y limitación."""
    return puesto_service.listar_ajustes(
        db=db, dimension=dimension, limitacion=limitacion
    )


@router.post(
    "/ajustes",
    response_model=AjusteRazonableItem,
    status_code=status.HTTP_201_CREATED,
    summary="Crear ajuste razonable",
)
def crear_ajuste(
    payload: AjusteCreateRequest,
    current_user=Depends(require_role("coordinador", "admin")),
    db=Depends(get_db),
):
    """Crea un nuevo ajuste razonable en la biblioteca JAN (RF-31)."""
    return puesto_service.crear_ajuste(db=db, payload=payload, usuario=current_user)
