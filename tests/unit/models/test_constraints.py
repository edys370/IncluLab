"""Tests unitarios de constraints UNIQUE, CHECK, FK y enums del esquema."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.models.caso import Caso, Consentimiento
from app.models.enums import (
    VARIABLES_PROTEGIDAS,
    AceptadoPor,
    EstadoCaso,
    EstadoPuesto,
    RolUsuario,
)
from app.models.ficha import FichaFuncional
from app.models.perfil import PerfilFuncional
from app.models.puesto import Compatibilidad, Puesto
from app.models.usuario import Sesion, Usuario


def test_constraint_unique_codigo_seudonimo(
    session: Session,
    usuario_especialista: Usuario,
) -> None:
    """No permite dos casos con el mismo codigo_seudonimo (RF-02)."""
    codigo = f"SEUDO-{uuid4().hex[:8]}"
    c1 = Caso(codigo_seudonimo=codigo, especialista_id=usuario_especialista.id)
    c2 = Caso(codigo_seudonimo=codigo, especialista_id=usuario_especialista.id)
    session.add(c1)
    session.flush()

    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(c2)
        session.flush()


def test_constraint_unique_usuario_email(session: Session) -> None:
    """No permite dos usuarios con el mismo email."""
    email = f"unico-{uuid4().hex[:8]}@inclulab.test"
    u1 = Usuario(
        email=email,
        password_hash=get_password_hash("Pass1234!"),
        rol=RolUsuario.ESPECIALISTA,
    )
    u2 = Usuario(
        email=email,
        password_hash=get_password_hash("Pass1234!"),
        rol=RolUsuario.ADMIN,
    )
    session.add(u1)
    session.flush()

    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(u2)
        session.flush()


def test_constraint_unique_puesto_codigo(session: Session) -> None:
    """No permite dos puestos con el mismo código único."""
    codigo = f"COD-{uuid4().hex[:6]}"
    p1 = Puesto(
        codigo=codigo,
        nombre="Puesto A",
        demandas={"movilidad": 2},
        estado=EstadoPuesto.ACTIVO,
    )
    p2 = Puesto(
        codigo=codigo,
        nombre="Puesto B",
        demandas={"movilidad": 3},
        estado=EstadoPuesto.BORRADOR,
    )
    session.add(p1)
    session.flush()

    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(p2)
        session.flush()


def test_constraint_unique_consentimiento_por_caso_y_sesion_token_hash(
    session: Session,
    caso_registrado: Caso,
    usuario_especialista: Usuario,
) -> None:
    """Valida unicidad de consentimiento.caso_id y sesion.token_hash."""
    cons1 = Consentimiento(
        caso_id=caso_registrado.id,
        version="v1",
        alcance={"texto": True},
        aceptado_por=AceptadoPor.PERSONA,
    )
    cons2 = Consentimiento(
        caso_id=caso_registrado.id,
        version="v2",
        alcance={"texto": True},
        aceptado_por=AceptadoPor.REPRESENTANTE,
    )
    session.add(cons1)
    session.flush()

    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(cons2)
        session.flush()

    token = f"hash-{uuid4().hex}"
    s1 = Sesion(
        usuario_id=usuario_especialista.id,
        token_hash=token,
        expira_en=datetime.now(UTC) + timedelta(hours=1),
    )
    s2 = Sesion(
        usuario_id=usuario_especialista.id,
        token_hash=token,
        expira_en=datetime.now(UTC) + timedelta(hours=1),
    )
    session.add(s1)
    session.flush()

    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(s2)
        session.flush()


def test_constraint_fk_ficha_requiere_caso_existente(
    session: Session,
    usuario_especialista: Usuario,
) -> None:
    """La FK de ficha_funcional.caso_id rechaza un caso inexistente."""
    ficha_huerfana = FichaFuncional(
        caso_id=uuid4(),
        datos={"codigos_cif": []},
        created_by=usuario_especialista.id,
    )
    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(ficha_huerfana)
        session.flush()


@pytest.mark.parametrize("puntaje_invalido", [-1, 101])
def test_constraint_check_compatibilidad_puntaje_fuera_de_rango(
    session: Session,
    perfil_aprobado: PerfilFuncional,
    puntaje_invalido: int,
) -> None:
    """El CHECK constraint de compatibilidad.puntaje rechaza valores fuera de 0..100."""
    puesto = Puesto(
        codigo=f"PUE-{uuid4().hex[:6]}",
        nombre="Puesto Check",
        demandas={"atencion": 3},
    )
    session.add(puesto)
    session.flush()

    compat = Compatibilidad(
        perfil_id=perfil_aprobado.id,
        puesto_id=puesto.id,
        puntaje=puntaje_invalido,
        con_ajustes=False,
        desglose={"atencion": 100},
        brechas=[],
    )
    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(compat)
        session.flush()


def test_enums_rol_estado_y_variables_protegidas() -> None:
    """Verifica valores exactos de enums RolUsuario, EstadoCaso y VARIABLES_PROTEGIDAS."""
    assert {r.value for r in RolUsuario} == {"especialista", "coordinador", "admin"}
    assert {e.value for e in EstadoCaso} == {
        "Registrado",
        "Con consentimiento",
        "En evaluación",
        "Perfil aprobado",
        "Informe aprobado",
        "Entrega",
        "Revocado",
    }
    assert set(VARIABLES_PROTEGIDAS) == {
        "edad",
        "sexo",
        "tipo_discapacidad",
        "etnia",
    }
