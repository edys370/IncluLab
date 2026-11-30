"""Tests unitarios de schemas comunes y auth_service (RF-01, RNF-07)."""

import pytest
from sqlmodel import select

from app.core.errors import InclulabError
from app.core.security import generate_totp
from app.models.informe import Auditoria
from app.models.usuario import Sesion, Usuario
from app.schemas.common import ErrorResponse, PaginatedResponse
from app.schemas.usuario import LoginRequest, UsuarioBrief
from app.services import auth_service


def test_common_schemas_error_and_paginated_response() -> None:
    err = ErrorResponse(
        error="validacion_error",
        message="Datos inválidos",
        detail={"campo": "email"},
    )
    assert err.error == "validacion_error"
    assert err.message == "Datos inválidos"
    assert err.detail == {"campo": "email"}

    err_sin_detail = ErrorResponse(error="no_encontrado", message="No existe")
    assert err_sin_detail.detail is None

    item = UsuarioBrief(
        id="11111111-1111-1111-1111-111111111111",
        email="esp@inclulab.local",
        rol="especialista",
    )
    paginated = PaginatedResponse[UsuarioBrief](
        items=[item],
        total=10,
        page=1,
        size=1,
    )
    assert len(paginated.items) == 1
    assert paginated.items[0].email == "esp@inclulab.local"
    assert paginated.total == 10
    assert paginated.page == 1
    assert paginated.size == 1


def test_login_exitoso_crea_sesion_y_auditoria(session, seeded_db) -> None:
    esp = seeded_db["especialista"]

    resp = auth_service.login(
        session,
        LoginRequest(
            email="especialista@inclulab.local",
            password="testpass123",
            rol="especialista",
        ),
    )

    assert resp.access_token
    assert resp.token_type == "bearer"
    assert resp.expires_in > 0
    assert resp.usuario.id == esp.id
    assert resp.usuario.email == esp.email
    assert resp.usuario.rol == "especialista"

    sesiones = session.scalars(
        select(Sesion).where(Sesion.usuario_id == esp.id, Sesion.activo.is_(True))
    ).all()
    assert len(sesiones) == 1

    auditorias = session.scalars(
        select(Auditoria).where(Auditoria.usuario_id == esp.id, Auditoria.accion == "login")
    ).all()
    assert len(auditorias) == 1


def test_login_rol_incorrecto_lanza_401(session, seeded_db) -> None:
    with pytest.raises(InclulabError) as exc_info:
        auth_service.login(
            session,
            LoginRequest(
                email="especialista@inclulab.local",
                password="testpass123",
                rol="admin",
            ),
        )
    assert exc_info.value.status_code == 401
    assert exc_info.value.code == "credenciales_invalidas"


def test_login_bloqueo_cinco_intentos_fallidos_429(session, seeded_db) -> None:
    esp = seeded_db["especialista"]

    for _ in range(4):
        with pytest.raises(InclulabError) as exc_info:
            auth_service.login(
                session,
                LoginRequest(email=esp.email, password="wrong-password"),
            )
        assert exc_info.value.status_code == 401

    # Quinto intento fallido bloquea la cuenta con 429
    with pytest.raises(InclulabError) as exc_lock:
        auth_service.login(
            session,
            LoginRequest(email=esp.email, password="wrong-password"),
        )
    assert exc_lock.value.status_code == 429
    assert exc_lock.value.code == "cuenta_bloqueada"
    assert "bloqueado_hasta" in (exc_lock.value.detail or {})

    # Intento posterior incluso con contraseña correcta sigue bloqueado (429)
    with pytest.raises(InclulabError) as exc_still_locked:
        auth_service.login(
            session,
            LoginRequest(email=esp.email, password="testpass123"),
        )
    assert exc_still_locked.value.status_code == 429

    usuario_db = session.get(Usuario, esp.id)
    assert usuario_db.intentos_fallidos == 5
    assert usuario_db.bloqueado_hasta is not None


def test_verify_2fa_admin_200_y_403(session, seeded_db) -> None:
    admin = seeded_db["admin"]
    codigo_valido = generate_totp(admin.two_factor_secret)

    ok = auth_service.verify_2fa(session, admin, codigo_valido)
    assert ok.valido is True

    codigo_invalido = "000000" if codigo_valido != "000000" else "999999"
    with pytest.raises(InclulabError) as exc_info:
        auth_service.verify_2fa(session, admin, codigo_invalido)
    assert exc_info.value.status_code == 403
    assert exc_info.value.code == "2fa_invalido"


def test_logout_revoca_todas_las_sesiones_activas(session, seeded_db) -> None:
    from datetime import UTC, datetime, timedelta

    coord = seeded_db["coordinador"]

    auth_service.login(
        session,
        LoginRequest(email=coord.email, password="testpass123"),
    )
    session.add(
        Sesion(
            usuario_id=coord.id,
            token_hash="hash-sesion-secundaria-002",
            activo=True,
            expira_en=datetime.now(UTC) + timedelta(hours=1),
        )
    )
    session.commit()

    activas_antes = session.scalars(
        select(Sesion).where(Sesion.usuario_id == coord.id, Sesion.activo.is_(True))
    ).all()
    assert len(activas_antes) == 2

    auth_service.logout(session, coord)

    activas_despues = session.scalars(
        select(Sesion).where(Sesion.usuario_id == coord.id, Sesion.activo.is_(True))
    ).all()
    assert len(activas_despues) == 0

    auditoria_logout = session.scalars(
        select(Auditoria).where(Auditoria.usuario_id == coord.id, Auditoria.accion == "logout")
    ).first()
    assert auditoria_logout is not None
