"""Tests unitarios para PerfilFuncional (RF-26..RF-28)."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models.caso import Caso
from app.models.perfil import PerfilFuncional
from app.models.usuario import Usuario


def test_crear_perfil_funcional_con_dimensiones_trazables_y_aprobado_false(
    session: Session,
    caso_registrado: Caso,
) -> None:
    """Crea perfil funcional con dimensiones trazables y aprobado=False por defecto (RF-26, RF-28)."""
    perfil = PerfilFuncional(
        caso_id=caso_registrado.id,
        dimensiones={
            "movilidad": {"nivel": 3, "evidencia": ["ficha:d450", "estacion:ej_01"]},
            "atencion": {"nivel": 4, "evidencia": ["entrevista:turno_02"]},
        },
        texto_borrador="Borrador de perfil funcional.",
    )
    session.add(perfil)
    session.flush()
    session.refresh(perfil)

    assert perfil.id is not None
    assert perfil.version == 1
    assert perfil.aprobado is False
    assert perfil.aprobado_por is None
    assert perfil.aprobado_en is None
    assert "evidencia" in perfil.dimensiones["movilidad"]


def test_aprobar_perfil_funcional_registra_aprobador_y_fecha(
    session: Session,
    caso_registrado: Caso,
    usuario_coordinador: Usuario,
) -> None:
    """Al aprobar un perfil se registra aprobado=True, aprobado_por y aprobado_en (RF-28)."""
    perfil = PerfilFuncional(
        caso_id=caso_registrado.id,
        dimensiones={"motricidad_fina": {"nivel": 4, "evidencia": ["estacion:ej_02"]}},
    )
    session.add(perfil)
    session.flush()

    perfil.aprobado = True
    perfil.aprobado_por = usuario_coordinador.id
    perfil.aprobado_en = datetime.now(UTC)
    session.add(perfil)
    session.flush()
    session.refresh(perfil)

    assert perfil.aprobado is True
    assert perfil.aprobado_por == usuario_coordinador.id
    assert perfil.aprobado_en is not None
