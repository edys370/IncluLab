"""Router de administración: usuarios, auditoría inmutable y exportación CSV (RF-40..RF-44)."""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse

from app.core.deps import get_db, require_role
from app.schemas.auditoria import AuditoriaItem
from app.schemas.usuario import (
    UsuarioAdminItem,
    UsuarioCreateRequest,
    UsuarioPatchRequest,
    UsuarioPatchResponse,
)
from app.services import admin_service

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get(
    "/usuarios",
    response_model=List[UsuarioAdminItem],
    status_code=status.HTTP_200_OK,
    summary="Listar usuarios del sistema",
)
def listar_usuarios(
    current_user=Depends(require_role("admin")),
    db=Depends(get_db),
):
    """Lista usuarios con sus roles y estado activo."""
    return admin_service.listar_usuarios(db=db)


@router.post(
    "/usuarios",
    response_model=UsuarioAdminItem,
    status_code=status.HTTP_201_CREATED,
    summary="Crear usuario",
)
def crear_usuario(
    payload: UsuarioCreateRequest,
    current_user=Depends(require_role("admin")),
    db=Depends(get_db),
):
    """Crea un usuario nuevo con contraseña Argon2 y configuración 2FA."""
    return admin_service.crear_usuario(db=db, payload=payload, admin_user=current_user)


@router.patch(
    "/usuarios/{usuario_id}",
    response_model=UsuarioPatchResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar usuario y cerrar sesiones si se desactiva",
)
def actualizar_usuario(
    usuario_id: UUID,
    payload: UsuarioPatchRequest,
    current_user=Depends(require_role("admin")),
    db=Depends(get_db),
):
    """Actualiza estado del usuario y revoca sesiones abiertas al desactivarlo."""
    return admin_service.actualizar_usuario(
        db=db, usuario_id=usuario_id, payload=payload, admin_user=current_user
    )


@router.get(
    "/auditoria",
    response_model=List[AuditoriaItem],
    status_code=status.HTTP_200_OK,
    summary="Consultar bitácora de auditoría inmutable",
)
def consultar_auditoria(
    usuario_id: Optional[UUID] = Query(default=None),
    entidad: Optional[str] = Query(default=None),
    desde: Optional[datetime] = Query(default=None),
    hasta: Optional[datetime] = Query(default=None),
    current_user=Depends(require_role("admin")),
    db=Depends(get_db),
):
    """Consulta de solo lectura sobre la bitácora de auditoría inmutable."""
    return admin_service.consultar_auditoria(
        db=db, usuario_id=usuario_id, entidad=entidad, desde=desde, hasta=hasta
    )


@router.get(
    "/export.csv",
    status_code=status.HTTP_200_OK,
    summary="Exportar CSV anonimizado",
)
def exportar_csv(
    current_user=Depends(require_role("admin")),
    db=Depends(get_db),
):
    """Genera descarga CSV anonimizada sin nombres, cédulas ni archivos multimedia."""
    csv_stream = admin_service.exportar_csv_anonimizado(db=db, admin_user=current_user)
    return StreamingResponse(
        csv_stream,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="inclulab_export.csv"'},
    )
