"""Router de estaciones Jetson, escenarios, parada de emergencia y mediciones (RF-19..RF-25, RF-43)."""

from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.core.deps import get_current_user, get_db, require_role
from app.schemas.estacion import (
    EscenarioAsignarRequest,
    EscenarioAsignarResponse,
    EscenarioCreateRequest,
    EscenarioItem,
    EscenarioUpdateRequest,
    EstacionHeartbeatResponse,
    EstacionItem,
    EstacionRegistroRequest,
    EstacionRegistroResponse,
    MedicionesRequest,
    MedicionesResponse,
    ParadaResponse,
)
from app.services import estacion_service

router = APIRouter(prefix="/estaciones", tags=["estaciones"])


@router.post(
    "/registro",
    response_model=EstacionRegistroResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar estación Jetson",
)
def registrar_estacion(
    payload: EstacionRegistroRequest,
    current_user=Depends(get_current_user),
    db=Depends(get_db),
):
    """Registra o actualiza una estación Jetson vía HTTPS."""
    return estacion_service.registrar_estacion(db=db, payload=payload)


@router.post(
    "/{estacion_id}/heartbeat",
    response_model=EstacionHeartbeatResponse,
    status_code=status.HTTP_200_OK,
    summary="Recibir heartbeat de estación",
)
def heartbeat_estacion(
    estacion_id: UUID,
    current_user=Depends(get_current_user),
    db=Depends(get_db),
):
    """Actualiza el último heartbeat de la estación y la mantiene online."""
    return estacion_service.registrar_heartbeat(db=db, estacion_id=estacion_id)


@router.get(
    "/escenarios",
    response_model=list[EscenarioItem],
    status_code=status.HTTP_200_OK,
    summary="Listar escenarios disponibles",
)
def listar_escenarios(
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Lista el catálogo de escenarios activos para asignar a estaciones Jetson."""
    return estacion_service.listar_escenarios(db=db)


@router.post(
    "/escenarios",
    response_model=EscenarioItem,
    status_code=status.HTTP_201_CREATED,
    summary="Crear escenario de estación",
)
def crear_escenario(
    payload: EscenarioCreateRequest,
    current_user=Depends(require_role("coordinador", "admin")),
    db=Depends(get_db),
):
    """Crea un nuevo escenario de evaluación física en consola (RF-19)."""
    return estacion_service.crear_escenario(
        db=db, payload=payload, usuario=current_user
    )


@router.patch(
    "/escenarios/{escenario_id}",
    response_model=EscenarioItem,
    status_code=status.HTTP_200_OK,
    summary="Actualizar escenario de estación",
)
def actualizar_escenario(
    escenario_id: UUID,
    payload: EscenarioUpdateRequest,
    current_user=Depends(require_role("coordinador", "admin")),
    db=Depends(get_db),
):
    """Actualiza parámetros o estado activo de un escenario (RF-19)."""
    return estacion_service.actualizar_escenario(
        db=db, escenario_id=escenario_id, payload=payload, usuario=current_user
    )


@router.get(
    "",
    response_model=list[EstacionItem],
    status_code=status.HTTP_200_OK,
    summary="Listar estaciones Jetson",
)
def listar_estaciones(
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Lista todas las estaciones registradas con su estado online/offline."""
    return estacion_service.listar_estaciones(db=db)


@router.post(
    "/{estacion_id}/escenario/asignar",
    response_model=EscenarioAsignarResponse,
    status_code=status.HTTP_200_OK,
    summary="Asignar escenario a estación",
)
def asignar_escenario(
    estacion_id: UUID,
    payload: EscenarioAsignarRequest,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Asigna un escenario a la estación Jetson e inicia su ejecución (<5s RF-20)."""
    return estacion_service.asignar_escenario(
        db=db, estacion_id=estacion_id, payload=payload, usuario=current_user
    )


@router.post(
    "/{estacion_id}/parada",
    response_model=ParadaResponse,
    status_code=status.HTTP_200_OK,
    summary="Parada de emergencia de estación",
)
def parada_emergencia(
    estacion_id: UUID,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Detiene inmediatamente la ejecución activa en la estación (<1s RF-25)."""
    return estacion_service.parada_emergencia(
        db=db, estacion_id=estacion_id, usuario=current_user
    )


@router.post(
    "/{estacion_id}/mediciones",
    response_model=MedicionesResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Guardar mediciones de estación o modo manual",
)
def guardar_mediciones(
    estacion_id: UUID,
    payload: MedicionesRequest,
    current_user=Depends(get_current_user),
    db=Depends(get_db),
):
    """Guarda mediciones de MediaPipe+OpenCV o registro manual de contingencia (RNF-15)."""
    return estacion_service.guardar_mediciones(
        db=db, estacion_id=estacion_id, payload=payload, usuario=current_user
    )
