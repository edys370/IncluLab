"""Servicio de administración: usuarios, auditoría inmutable, estadísticas y CSV anonimizado (RF-39..RF-44)."""

from __future__ import annotations

import base64
import csv
import io
import secrets
from collections import Counter
from datetime import datetime
from urllib.parse import quote
from uuid import UUID

from sqlmodel import Session, select

from app.core.errors import InclulabError
from app.core.security import get_password_hash
from app.models.caso import Caso
from app.models.enums import RolUsuario
from app.models.informe import Auditoria, ExportacionCsv
from app.models.usuario import Sesion, Usuario
from app.schemas.auditoria import AuditoriaItem, EstadisticasResponse
from app.schemas.usuario import (
    UsuarioAdminItem,
    UsuarioCreateRequest,
    UsuarioPatchRequest,
    UsuarioPatchResponse,
)
from app.services.auditoria_helper import registrar_auditoria


def _enum_str(val) -> str:
    return val.value if hasattr(val, "value") else str(val)


def _generar_secreto_totp() -> str:
    """Genera un secreto Base32 aleatorio de 160 bits para TOTP (RF-01)."""
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii")


def _construir_otpauth_uri(email: str, secret: str) -> str:
    """Construye el URI otpauth://totp/ estándar para registro 2FA."""
    label = quote(f"IncluLab:{email}", safe=":")
    return f"otpauth://totp/{label}?secret={secret}&issuer=IncluLab"


def listar_usuarios(db: Session) -> list[UsuarioAdminItem]:
    """Lista usuarios del sistema con su rol y estado activo."""
    usuarios = db.scalars(select(Usuario).order_by(Usuario.created_at.desc())).all()
    return [
        UsuarioAdminItem(
            id=u.id,
            email=u.email,
            rol=_enum_str(u.rol),
            activo=u.activo,
            created_at=u.created_at,
        )
        for u in usuarios
    ]


def crear_usuario(
    db: Session, payload: UsuarioCreateRequest, admin_user: Usuario
) -> UsuarioAdminItem:
    """Crea un usuario con hash Argon2 y secreto 2FA opcional."""
    existente = db.scalars(select(Usuario).where(Usuario.email == payload.email)).first()
    if existente is not None:
        raise InclulabError("usuario_duplicado", "El email ya está registrado", 409)

    secret = _generar_secreto_totp() if payload.two_factor else None
    usuario = Usuario(
        email=payload.email,
        password_hash=get_password_hash(payload.password),
        rol=RolUsuario(payload.rol),
        activo=True,
        two_factor_secret=secret,
    )
    db.add(usuario)
    db.flush()

    registrar_auditoria(
        db,
        usuario_id=admin_user.id,
        accion="crear_usuario",
        entidad="usuario",
        entidad_id=usuario.id,
        detalle={"rol": payload.rol, "two_factor": payload.two_factor},
    )
    db.commit()
    db.refresh(usuario)

    two_factor_uri = _construir_otpauth_uri(usuario.email, secret) if secret else None
    return UsuarioAdminItem(
        id=usuario.id,
        email=usuario.email,
        rol=_enum_str(usuario.rol),
        activo=usuario.activo,
        created_at=usuario.created_at,
        two_factor_uri=two_factor_uri,
    )


def actualizar_usuario(
    db: Session,
    usuario_id: UUID,
    payload: UsuarioPatchRequest,
    admin_user: Usuario,
) -> UsuarioPatchResponse:
    """Actualiza usuario y revoca sesiones abiertas si activo=False (RF-40)."""
    usuario = db.get(Usuario, usuario_id)
    if usuario is None:
        raise InclulabError("usuario_no_encontrado", "Usuario no encontrado", 404)

    sesiones_cerradas = 0
    if payload.rol is not None:
        usuario.rol = RolUsuario(payload.rol)
    if payload.activo is not None:
        usuario.activo = payload.activo
        if not payload.activo:
            sesiones = db.scalars(
                select(Sesion).where(
                    Sesion.usuario_id == usuario_id, Sesion.activo.is_(True)
                )
            ).all()
            for s in sesiones:
                s.activo = False
                db.add(s)
                sesiones_cerradas += 1

    db.add(usuario)
    registrar_auditoria(
        db,
        usuario_id=admin_user.id,
        accion="actualizar_usuario",
        entidad="usuario",
        entidad_id=usuario.id,
        detalle={"activo": usuario.activo, "sesiones_cerradas": sesiones_cerradas},
    )
    db.commit()

    return UsuarioPatchResponse(
        usuario_id=usuario.id,
        activo=usuario.activo,
        sesiones_cerradas=sesiones_cerradas,
    )


def consultar_auditoria(
    db: Session,
    usuario_id: UUID | None = None,
    entidad: str | None = None,
    desde: datetime | None = None,
    hasta: datetime | None = None,
) -> list[AuditoriaItem]:
    """Consulta de solo lectura sobre la bitácora de auditoría inmutable (RF-41)."""
    stmt = select(Auditoria)
    if usuario_id:
        stmt = stmt.where(Auditoria.usuario_id == usuario_id)
    if entidad:
        stmt = stmt.where(Auditoria.entidad == entidad)
    if desde:
        stmt = stmt.where(Auditoria.timestamp >= desde)
    if hasta:
        stmt = stmt.where(Auditoria.timestamp <= hasta)

    registros = db.scalars(stmt.order_by(Auditoria.timestamp.desc())).all()
    return [
        AuditoriaItem(
            id=r.id,
            usuario_id=r.usuario_id,
            accion=r.accion,
            entidad=r.entidad,
            entidad_id=r.entidad_id,
            detalle=r.detalle,
            timestamp=r.timestamp,
        )
        for r in registros
    ]


def exportar_csv_anonimizado(db: Session, admin_user: Usuario) -> io.StringIO:
    """Genera CSV anonimizado sin PII ni rutas multimedia (RF-44)."""
    casos = db.scalars(select(Caso).order_by(Caso.created_at.asc())).all()
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["codigo_seudonimo", "estado", "actualizado_en"])
    for c in casos:
        writer.writerow(
            [c.codigo_seudonimo, _enum_str(c.estado), c.updated_at.isoformat()]
        )
    buffer.seek(0)

    export_log = ExportacionCsv(
        usuario_id=admin_user.id,
        periodo="completo",
        ruta_archivo="inclulab_export.csv",
        filas_exportadas=len(casos),
    )
    db.add(export_log)
    db.flush()
    registrar_auditoria(
        db,
        usuario_id=admin_user.id,
        accion="exportar_csv",
        entidad="exportacion_csv",
        entidad_id=export_log.id,
        detalle={"filas": len(casos)},
    )
    db.commit()
    return buffer


def obtener_estadisticas(
    db: Session, tipo: str = "evaluaciones", periodo: str = "mensual"
) -> EstadisticasResponse:
    """Retorna estadísticas agregadas anonimizadas garantizando grupos >= 5 (RF-39)."""
    casos = db.scalars(select(Caso)).all()
    conteo = Counter(_enum_str(c.estado) for c in casos)
    grupos = [
        {"grupo": estado, "total": cantidad}
        for estado, cantidad in conteo.items()
        if cantidad >= 5
    ]
    return EstadisticasResponse(
        tipo=tipo,
        periodo=periodo,
        grupos=grupos,
        total_registros=len(casos),
    )
