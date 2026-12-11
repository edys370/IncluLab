"""Router de administración: usuarios, auditoría inmutable y exportación CSV (RF-40..RF-44)."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse

from app.core.deps import get_db, require_role
from app.models.enums import TipoContenidoVersion
from app.schemas.auditoria import AuditoriaItem
from app.schemas.contenido import ContenidoVersionCreateRequest, ContenidoVersionItem
from app.schemas.usuario import (
    UsuarioAdminItem,
    UsuarioCreateRequest,
    UsuarioPatchRequest,
    UsuarioPatchResponse,
)
from app.services import admin_service, contenido_service

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get(
    "/usuarios",
    response_model=list[UsuarioAdminItem],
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
    response_model=list[AuditoriaItem],
    status_code=status.HTTP_200_OK,
    summary="Consultar bitácora de auditoría inmutable",
)
def consultar_auditoria(
    usuario_id: UUID | None = Query(default=None),
    entidad: str | None = Query(default=None),
    desde: datetime | None = Query(default=None),
    hasta: datetime | None = Query(default=None),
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


@router.get(
    "/contenido",
    response_model=list[ContenidoVersionItem],
    status_code=status.HTTP_200_OK,
    summary="Listar versiones de contenido",
)
def listar_contenido(
    tipo: TipoContenidoVersion | None = Query(default=None),
    current_user=Depends(require_role("admin", "coordinador")),
    db=Depends(get_db),
):
    """Lista versiones de contenido con filtro opcional por tipo (RF-42)."""
    return contenido_service.listar_contenido(db=db, tipo=tipo)


@router.post(
    "/contenido",
    response_model=ContenidoVersionItem,
    status_code=status.HTTP_201_CREATED,
    summary="Crear nueva versión de contenido",
)
def crear_contenido(
    payload: ContenidoVersionCreateRequest,
    current_user=Depends(require_role("admin")),
    db=Depends(get_db),
):
    """Crea una nueva versión incremental de contenido (RF-42)."""
    return contenido_service.crear_contenido(
        db=db, payload=payload, usuario=current_user
    )


@router.post(
    "/contenido/{contenido_id}/activar",
    response_model=ContenidoVersionItem,
    status_code=status.HTTP_200_OK,
    summary="Activar versión de contenido",
)
def activar_contenido(
    contenido_id: UUID,
    current_user=Depends(require_role("admin")),
    db=Depends(get_db),
):
    """Activa una versión de contenido y desactiva las anteriores del mismo tipo."""
    return contenido_service.activar_contenido(
        db=db, contenido_id=contenido_id, usuario=current_user
    )
