"""Servicio de autenticación, bloqueo por 5 intentos, 2FA admin y sesiones (RF-01, RNF-07)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlmodel import Session, select

from app.core.errors import InclulabError
from app.core.security import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    hash_token,
    verify_password,
    verify_totp,
)
from app.models.usuario import Sesion, Usuario
from app.schemas.usuario import (
    LoginRequest,
    LoginResponse,
    TwoFactorVerifyResponse,
    UsuarioBrief,
)
from app.services.auditoria_helper import registrar_auditoria

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def login(db: Session, payload: LoginRequest) -> LoginResponse:
    """Autentica usuario con Argon2, aplica bloqueo tras 5 intentos fallidos y crea sesión JWT."""
    usuario = db.scalars(select(Usuario).where(Usuario.email == payload.email)).first()
    if usuario is None or not usuario.activo:
        raise InclulabError("credenciales_invalidas", "Credenciales inválidas", 401)

    now = _utcnow()
    if usuario.bloqueado_hasta is not None and _as_utc(usuario.bloqueado_hasta) > now:
        raise InclulabError(
            "cuenta_bloqueada",
            "Cuenta bloqueada temporalmente por múltiples intentos fallidos",
            429,
            detail={"bloqueado_hasta": _as_utc(usuario.bloqueado_hasta).isoformat()},
        )

    rol_actual = usuario.rol.value if hasattr(usuario.rol, "value") else str(usuario.rol)
    if payload.rol and payload.rol != rol_actual:
        raise InclulabError("credenciales_invalidas", "Credenciales inválidas", 401)

    if not verify_password(payload.password, usuario.password_hash):
        usuario.intentos_fallidos += 1
        if usuario.intentos_fallidos >= MAX_FAILED_ATTEMPTS:
            usuario.bloqueado_hasta = now + timedelta(minutes=LOCKOUT_MINUTES)
            db.add(usuario)
            db.commit()
            raise InclulabError(
                "cuenta_bloqueada",
                "Cuenta bloqueada por exceder 5 intentos fallidos",
                429,
                detail={"bloqueado_hasta": usuario.bloqueado_hasta.isoformat()},
            )
        db.add(usuario)
        db.commit()
        raise InclulabError("credenciales_invalidas", "Credenciales inválidas", 401)

    usuario.intentos_fallidos = 0
    usuario.bloqueado_hasta = None
    db.add(usuario)

    expires_delta = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    token = create_access_token(
        {"sub": str(usuario.id), "email": usuario.email, "rol": rol_actual},
        expires_delta=expires_delta,
    )
    sesion = Sesion(
        usuario_id=usuario.id,
        token_hash=hash_token(token),
        activo=True,
        expira_en=now + expires_delta,
    )
    db.add(sesion)
    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="login",
        entidad="usuario",
        entidad_id=usuario.id,
        detalle={"rol": rol_actual},
    )
    db.commit()

    return LoginResponse(
        access_token=token,
        token_type="bearer",
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        usuario=UsuarioBrief(id=usuario.id, email=usuario.email, rol=rol_actual),
    )


def verify_2fa(db: Session, usuario: Usuario, token: str) -> TwoFactorVerifyResponse:
    """Verifica el código TOTP de segundo factor para usuarios admin."""
    if not verify_totp(usuario.two_factor_secret, token):
        raise InclulabError("2fa_invalido", "Código 2FA inválido", 403)
    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="verify_2fa",
        entidad="usuario",
        entidad_id=usuario.id,
    )
    db.commit()
    return TwoFactorVerifyResponse(valido=True)


def logout(db: Session, usuario: Usuario) -> None:
    """Revoca todas las sesiones activas del usuario."""
    sesiones = db.scalars(
        select(Sesion).where(Sesion.usuario_id == usuario.id, Sesion.activo.is_(True))
    ).all()
    for sesion in sesiones:
        sesion.activo = False
        db.add(sesion)
    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="logout",
        entidad="usuario",
        entidad_id=usuario.id,
    )
    db.commit()
