"""Router de entrevista simulada adaptativa (RF-12..RF-18)."""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.core.deps import get_db, require_role
from app.schemas.entrevista import (
    AyudaRequest,
    AyudaResponse,
    EntrevistaEstadoResponse,
    EntrevistaIniciarRequest,
    EntrevistaIniciarResponse,
    TranscripcionTurnoItem,
    TurnoCreateRequest,
    TurnoCreateResponse,
)
from app.services import entrevista_service

router = APIRouter(prefix="/entrevistas", tags=["entrevistas"])


@router.post(
    "/{caso_id}/iniciar",
    response_model=EntrevistaIniciarResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Iniciar entrevista simulada",
)
def iniciar_entrevista(
    caso_id: UUID,
    payload: EntrevistaIniciarRequest,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Inicia la entrevista tras verificar consentimiento vigente y devuelve la primera pregunta."""
    return entrevista_service.iniciar_entrevista(
        db=db, caso_id=caso_id, payload=payload, usuario=current_user
    )


@router.post(
    "/{entrevista_id}/turnos",
    response_model=TurnoCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar turno de entrevista",
)
def registrar_turno(
    entrevista_id: UUID,
    payload: TurnoCreateRequest,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Procesa respuesta (texto o audio), ejecuta STT/resumen con cita y selecciona siguiente pregunta."""
    return entrevista_service.registrar_turno(
        db=db, entrevista_id=entrevista_id, payload=payload, usuario=current_user
    )


@router.post(
    "/{entrevista_id}/pausar",
    response_model=EntrevistaEstadoResponse,
    status_code=status.HTTP_200_OK,
    summary="Pausar entrevista",
)
def pausar_entrevista(
    entrevista_id: UUID,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Pausa una entrevista en curso."""
    return entrevista_service.cambiar_estado(
        db=db, entrevista_id=entrevista_id, estado="en_pausa", usuario=current_user
    )


@router.post(
    "/{entrevista_id}/retomar",
    response_model=EntrevistaEstadoResponse,
    status_code=status.HTTP_200_OK,
    summary="Retomar entrevista",
)
def retomar_entrevista(
    entrevista_id: UUID,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Retoma una entrevista pausada."""
    return entrevista_service.cambiar_estado(
        db=db, entrevista_id=entrevista_id, estado="en_curso", usuario=current_user
    )


@router.post(
    "/{entrevista_id}/terminar",
    response_model=EntrevistaEstadoResponse,
    status_code=status.HTTP_200_OK,
    summary="Terminar entrevista",
)
def terminar_entrevista(
    entrevista_id: UUID,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Finaliza la entrevista marcándola como completada."""
    return entrevista_service.cambiar_estado(
        db=db, entrevista_id=entrevista_id, estado="completada", usuario=current_user
    )


@router.post(
    "/{entrevista_id}/ayuda",
    response_model=AyudaResponse,
    status_code=status.HTTP_200_OK,
    summary="Enviar alerta de ayuda al especialista",
)
def solicitar_ayuda(
    entrevista_id: UUID,
    payload: AyudaRequest,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Emite evento de ayuda al panel del especialista (<2s RF-17)."""
    return entrevista_service.solicitar_ayuda(
        db=db, entrevista_id=entrevista_id, payload=payload, usuario=current_user
    )


@router.get(
    "/{entrevista_id}/transcripcion",
    response_model=List[TranscripcionTurnoItem],
    status_code=status.HTTP_200_OK,
    summary="Obtener transcripción con marcas de tiempo",
)
def obtener_transcripcion(
    entrevista_id: UUID,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Retorna la lista de turnos con transcripción y marcas de tiempo."""
    return entrevista_service.obtener_transcripcion(
        db=db, entrevista_id=entrevista_id, usuario=current_user
    )
