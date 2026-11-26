"""Router de perfil funcional-laboral integrado y aprobación (RF-26..RF-28)."""

from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.core.deps import get_db, require_role
from app.schemas.perfil import (
    PerfilAprobarRequest,
    PerfilAprobarResponse,
    PerfilResponse,
)
from app.services import perfil_service

router = APIRouter(prefix="/perfiles", tags=["perfiles"])


@router.get(
    "/{caso_id}",
    response_model=PerfilResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener perfil funcional-laboral",
)
def obtener_perfil(
    caso_id: UUID,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Obtiene o integra el perfil funcional-laboral con trazabilidad a sus fuentes."""
    return perfil_service.obtener_perfil(db=db, caso_id=caso_id, usuario=current_user)


@router.post(
    "/{caso_id}/aprobar",
    response_model=PerfilAprobarResponse,
    status_code=status.HTTP_200_OK,
    summary="Aprobar perfil funcional-laboral",
)
def aprobar_perfil(
    caso_id: UUID,
    payload: PerfilAprobarRequest,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Aprueba el perfil tras validar completitud de fuentes (403 si no es aprobable)."""
    return perfil_service.aprobar_perfil(
        db=db, caso_id=caso_id, payload=payload, usuario=current_user
    )
