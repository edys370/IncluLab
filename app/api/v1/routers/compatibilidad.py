"""Router de compatibilidad laboral determinista 0-100 y descartes (RF-32..RF-35)."""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.core.deps import get_db, require_role
from app.schemas.puesto import (
    CompatibilidadCalcularRequest,
    CompatibilidadCalcularResponse,
    CompatibilidadDescartarRequest,
    CompatibilidadDescartarResponse,
    CompatibilidadRankingItem,
)
from app.services import compatibilidad_service

router = APIRouter(prefix="/compatibilidad", tags=["compatibilidad"])


@router.post(
    "/calcular",
    response_model=CompatibilidadCalcularResponse,
    status_code=status.HTTP_200_OK,
    summary="Calcular compatibilidad perfil-puesto",
)
def calcular_compatibilidad(
    payload: CompatibilidadCalcularRequest,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Calcula compatibilidad determinista 0-100 excluyendo variables protegidas."""
    return compatibilidad_service.calcular(
        db=db, payload=payload, usuario=current_user
    )


@router.get(
    "/{caso_id}",
    response_model=List[CompatibilidadRankingItem],
    status_code=status.HTTP_200_OK,
    summary="Obtener ranking de puestos compatibles",
)
def obtener_ranking(
    caso_id: UUID,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Retorna el ranking de puestos compatibles con desglose y explicación."""
    return compatibilidad_service.obtener_ranking(
        db=db, caso_id=caso_id, usuario=current_user
    )


@router.post(
    "/{compatibilidad_id}/descartar",
    response_model=CompatibilidadDescartarResponse,
    status_code=status.HTTP_200_OK,
    summary="Descartar recomendación de puesto",
)
def descartar_compatibilidad(
    compatibilidad_id: UUID,
    payload: CompatibilidadDescartarRequest,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Registra el descarte de una recomendación de compatibilidad con motivo."""
    return compatibilidad_service.descartar(
        db=db,
        compatibilidad_id=compatibilidad_id,
        motivo=payload.motivo,
        usuario=current_user,
    )
