"""Router de gestión de casos, máquina de estados y consentimiento (RF-01..RF-05)."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.deps import get_db, require_role
from app.schemas.caso import (
    CasoCreate,
    CasoCreateResponse,
    CasoDetalleResponse,
    CasoEstadoPatch,
    CasoEstadoResponse,
    CasoListResponse,
    CasoReasignarRequest,
    CasoReasignarResponse,
    EspecialistaDisponibleItem,
)
from app.schemas.consentimiento import (
    ConsentimientoCreate,
    ConsentimientoCreateResponse,
    ConsentimientoRevocarResponse,
)
from app.services import caso_service

router = APIRouter(prefix="/casos", tags=["casos"])


@router.get(
    "",
    response_model=CasoListResponse,
    status_code=status.HTTP_200_OK,
    summary="Listar casos",
)
def listar_casos(
    estado: str | None = Query(default=None),
    especialista_id: UUID | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Lista casos paginados con filtros opcionales por estado y especialista."""
    return caso_service.listar_casos(
        db=db,
        usuario=current_user,
        estado=estado,
        especialista_id=especialista_id,
        page=page,
        size=size,
    )


@router.post(
    "",
    response_model=CasoCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear caso seudonimizado",
)
def crear_caso(
    payload: CasoCreate,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Crea un nuevo caso asignando código seudónimo en estado Registrado."""
    return caso_service.crear_caso(db=db, payload=payload, usuario=current_user)


@router.get(
    "/especialistas",
    response_model=list[EspecialistaDisponibleItem],
    status_code=status.HTTP_200_OK,
    summary="Listar especialistas activos disponibles",
)
def listar_especialistas(
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Lista especialistas activos para asignación y reasignación de casos (RF-05)."""
    return caso_service.listar_especialistas_activos(db=db)


@router.get(
    "/{caso_id}",
    response_model=CasoDetalleResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener detalle de caso",
)
def obtener_caso(
    caso_id: UUID,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Obtiene el detalle del caso, su estado actual y último historial."""
    return caso_service.obtener_caso(db=db, caso_id=caso_id, usuario=current_user)


@router.patch(
    "/{caso_id}/estado",
    response_model=CasoEstadoResponse,
    status_code=status.HTTP_200_OK,
    summary="Cambiar estado del caso",
)
def cambiar_estado(
    caso_id: UUID,
    payload: CasoEstadoPatch,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Ejecuta una transición válida en la máquina de estados del caso (409 si es inválida)."""
    return caso_service.cambiar_estado(
        db=db, caso_id=caso_id, payload=payload, usuario=current_user
    )


@router.post(
    "/{caso_id}/consentimiento",
    response_model=ConsentimientoCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar consentimiento informado",
)
def registrar_consentimiento(
    caso_id: UUID,
    payload: ConsentimientoCreate,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Registra el consentimiento informado del caso (409 si ya existe)."""
    return caso_service.registrar_consentimiento(
        db=db, caso_id=caso_id, payload=payload, usuario=current_user
    )


@router.post(
    "/{caso_id}/consentimiento/revocar",
    response_model=ConsentimientoRevocarResponse,
    status_code=status.HTTP_200_OK,
    summary="Revocar consentimiento informado",
)
def revocar_consentimiento(
    caso_id: UUID,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Revoca el consentimiento informado y pasa el caso a estado Revocado."""
    return caso_service.revocar_consentimiento(
        db=db, caso_id=caso_id, usuario=current_user
    )


@router.post(
    "/{caso_id}/reasignar",
    response_model=CasoReasignarResponse,
    status_code=status.HTTP_200_OK,
    summary="Reasignar caso a otro especialista",
)
def reasignar_caso(
    caso_id: UUID,
    payload: CasoReasignarRequest,
    current_user=Depends(require_role("coordinador", "admin")),
    db=Depends(get_db),
):
    """Reasigna el caso a un nuevo especialista dejando registro de auditoría."""
    return caso_service.reasignar_caso(
        db=db, caso_id=caso_id, payload=payload, usuario=current_user
    )
