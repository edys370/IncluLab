"""Tests unitarios para los modelos Usuario y Sesion (RF-01, RF-40)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import get_password_hash, hash_token, verify_password
from app.models.enums import RolUsuario
from app.models.usuario import Sesion, Usuario


def test_crear_usuario_con_hash_argon2_y_defaults(session: Session) -> None:
    """Crea un usuario con hash Argon2 verificable y valores por defecto."""
    password_plana = "AccesoSeguro2026!"
    password_hash = get_password_hash(password_plana)

    usuario = Usuario(
        email="ana.especialista@inclulab.test",
        password_hash=password_hash,
        rol=RolUsuario.ESPECIALISTA,
    )
    session.add(usuario)
    session.flush()
    session.refresh(usuario)

    assert usuario.id is not None
    assert usuario.email == "ana.especialista@inclulab.test"
    assert usuario.password_hash.startswith("$argon2")
    assert verify_password(password_plana, usuario.password_hash) is True
    assert verify_password("ClaveIncorrecta", usuario.password_hash) is False
    assert usuario.rol == RolUsuario.ESPECIALISTA
    assert usuario.activo is True
    assert usuario.intentos_fallidos == 0
    assert usuario.bloqueado_hasta is None
    assert usuario.two_factor_secret is None
    assert usuario.created_at is not None
    assert usuario.updated_at is not None


@pytest.mark.parametrize(
    "rol",
    [RolUsuario.ESPECIALISTA, RolUsuario.COORDINADOR, RolUsuario.ADMIN],
)
def test_usuario_acepta_todos_los_roles_del_dominio(
    session: Session,
    rol: RolUsuario,
) -> None:
    """Valida que los tres roles permitidos se persistan correctamente."""
    usuario = Usuario(
        email=f"{rol.value}-{uuid4().hex[:6]}@inclulab.test",
        password_hash=get_password_hash("Pass1234!"),
        rol=rol,
        two_factor_secret="JBSWY3DPEHPK3PXP" if rol == RolUsuario.ADMIN else None,
    )
    session.add(usuario)
    session.flush()

    assert usuario.rol == rol
    if rol == RolUsuario.ADMIN:
        assert usuario.two_factor_secret == "JBSWY3DPEHPK3PXP"


def test_usuario_bloqueo_tras_cinco_intentos_fallidos(session: Session) -> None:
    """Registra intentos fallidos hasta 5 y establece bloqueado_hasta (RF-01)."""
    usuario = Usuario(
        email="bloqueo@inclulab.test",
        password_hash=get_password_hash("Pass1234!"),
        rol=RolUsuario.ESPECIALISTA,
    )
    session.add(usuario)
    session.flush()

    for intento in range(1, 6):
        usuario.intentos_fallidos = intento
        if usuario.intentos_fallidos >= 5:
            usuario.bloqueado_hasta = datetime.now(UTC) + timedelta(minutes=15)

    session.add(usuario)
    session.flush()
    session.refresh(usuario)

    assert usuario.intentos_fallidos == 5
    assert usuario.bloqueado_hasta is not None


def test_usuario_email_unico(session: Session) -> None:
    """No permite dos usuarios con el mismo email."""
    email = "duplicado@inclulab.test"
    u1 = Usuario(
        email=email,
        password_hash=get_password_hash("Pass1234!"),
        rol=RolUsuario.ESPECIALISTA,
    )
    u2 = Usuario(
        email=email,
        password_hash=get_password_hash("Pass5678!"),
        rol=RolUsuario.COORDINADOR,
    )
    session.add(u1)
    session.flush()

    session.add(u2)
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


def test_crear_sesion_asociada_a_usuario(
    session: Session,
    usuario_especialista: Usuario,
) -> None:
    """Crea una sesión activa con token hasheado y fecha de expiración."""
    expira = datetime.now(UTC) + timedelta(hours=2)
    sesion = Sesion(
        usuario_id=usuario_especialista.id,
        token_hash=hash_token("jwt-token-de-prueba"),
        expira_en=expira,
    )
    session.add(sesion)
    session.flush()
    session.refresh(sesion)

    assert sesion.id is not None
    assert sesion.usuario_id == usuario_especialista.id
    assert sesion.activo is True
    assert sesion.created_at is not None
