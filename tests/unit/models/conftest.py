"""Fixtures locales para tests unitarios de modelos SQLModel."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.models.caso import Caso
from app.models.enums import RolUsuario
from app.models.ficha import FichaFuncional
from app.models.perfil import PerfilFuncional
from app.models.usuario import Usuario


@pytest.fixture
def usuario_especialista(session: Session) -> Usuario:
    """Crea un usuario con rol especialista en la sesión transaccional."""
    usuario = Usuario(
        email=f"especialista-{uuid4().hex[:8]}@inclulab.test",
        password_hash=get_password_hash("ClaveSegura123!"),
        rol=RolUsuario.ESPECIALISTA,
    )
    session.add(usuario)
    session.flush()
    return usuario


@pytest.fixture
def usuario_coordinador(session: Session) -> Usuario:
    """Crea un usuario con rol coordinador en la sesión transaccional."""
    usuario = Usuario(
        email=f"coordinador-{uuid4().hex[:8]}@inclulab.test",
        password_hash=get_password_hash("CoordClave123!"),
        rol=RolUsuario.COORDINADOR,
    )
    session.add(usuario)
    session.flush()
    return usuario


@pytest.fixture
def caso_registrado(session: Session, usuario_especialista: Usuario) -> Caso:
    """Crea un caso en estado inicial Registrado."""
    caso = Caso(
        codigo_seudonimo=f"CASO-{uuid4().hex[:8].upper()}",
        especialista_id=usuario_especialista.id,
    )
    session.add(caso)
    session.flush()
    return caso


@pytest.fixture
def ficha_base(
    session: Session,
    caso_registrado: Caso,
    usuario_especialista: Usuario,
) -> FichaFuncional:
    """Crea una ficha funcional CIF v1 asociada al caso base."""
    ficha = FichaFuncional(
        caso_id=caso_registrado.id,
        version=1,
        datos={
            "codigos_cif": [
                {"codigo": "d450", "calificador": 2, "descripcion": "Andar"},
                {"codigo": "b730", "calificador": 1, "descripcion": "Fuerza muscular"},
            ]
        },
        created_by=usuario_especialista.id,
    )
    session.add(ficha)
    session.flush()
    return ficha


@pytest.fixture
def perfil_aprobado(
    session: Session,
    caso_registrado: Caso,
    usuario_coordinador: Usuario,
) -> PerfilFuncional:
    """Crea un perfil funcional aprobado listo para compatibilidad e informe."""
    perfil = PerfilFuncional(
        caso_id=caso_registrado.id,
        version=1,
        dimensiones={
            "movilidad": {"nivel": 3, "fuente": "ficha:d450"},
            "comunicacion": {"nivel": 4, "fuente": "entrevista:turno_1"},
        },
        texto_borrador="Perfil funcional integrado y validado.",
        aprobado=True,
        aprobado_por=usuario_coordinador.id,
        aprobado_en=datetime.now(UTC),
    )
    session.add(perfil)
    session.flush()
    return perfil
