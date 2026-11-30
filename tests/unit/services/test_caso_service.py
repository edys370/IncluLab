"""Tests unitarios de caso_service (RF-01..RF-05)."""

import pytest
from sqlmodel import select

from app.core.errors import InclulabError
from app.models.caso import Caso, CasoHistorial, Consentimiento
from app.models.informe import Auditoria
from app.schemas.caso import (
    CasoCreate,
    CasoEstadoPatch,
    CasoReasignarRequest,
)
from app.schemas.consentimiento import ConsentimientoCreate
from app.services import caso_service


def test_crear_caso_seudonimizado(session, seeded_db) -> None:
    esp = seeded_db["especialista"]

    creado = caso_service.crear_caso(
        session,
        CasoCreate(nombre_completo="Juan Pérez", documento="0102030405"),
        esp,
    )

    assert creado.codigo_seudonimo.startswith("CASO-")
    assert creado.estado == "Registrado"

    caso_db = session.get(Caso, creado.id)
    assert caso_db is not None
    assert "Juan" not in caso_db.codigo_seudonimo
    assert "0102030405" not in caso_db.codigo_seudonimo

    detalle = caso_service.obtener_caso(session, creado.id, esp)
    assert detalle.ultimo_historial is not None
    assert detalle.ultimo_historial.estado_destino == "Registrado"

    aud = session.scalars(
        select(Auditoria).where(
            Auditoria.entidad == "caso",
            Auditoria.entidad_id == creado.id,
            Auditoria.accion == "crear_caso",
        )
    ).first()
    assert aud is not None


def test_transiciones_validas_e_invalida_409(session, seeded_db) -> None:
    esp = seeded_db["especialista"]
    creado = caso_service.crear_caso(
        session,
        CasoCreate(nombre_completo="Ana Gómez", documento="0987654321"),
        esp,
    )

    # Transición inválida directa Registrado -> Entrega (409)
    with pytest.raises(InclulabError) as exc_info:
        caso_service.cambiar_estado(
            session,
            creado.id,
            CasoEstadoPatch(estado_destino="Entrega"),
            esp,
        )
    assert exc_info.value.status_code == 409
    assert exc_info.value.code == "transicion_no_valida"

    # Secuencia válida completa
    estados = [
        "Con consentimiento",
        "En evaluación",
        "Perfil aprobado",
        "Informe aprobado",
        "Entrega",
    ]
    esperado_origen = "Registrado"
    for destino in estados:
        res = caso_service.cambiar_estado(
            session,
            creado.id,
            CasoEstadoPatch(estado_destino=destino, motivo=f"Paso a {destino}"),
            esp,
        )
        assert res.estado_origen == esperado_origen
        assert res.estado_destino == destino
        esperado_origen = destino

    historial = session.scalars(
        select(CasoHistorial).where(CasoHistorial.caso_id == creado.id)
    ).all()
    assert len(historial) == 6  # creación + 5 transiciones


def test_consentimiento_duplicado_409_y_revocar_bloquea_caso(session, seeded_db) -> None:
    esp = seeded_db["especialista"]
    creado = caso_service.crear_caso(
        session,
        CasoCreate(nombre_completo="Luis Torres", documento="1712345678"),
        esp,
    )

    consentimiento = caso_service.registrar_consentimiento(
        session,
        creado.id,
        ConsentimientoCreate(
            version="1.0",
            alcance={"texto": True, "audio": True},
            aceptado_por="persona",
            tipo_documento="lectura_facil",
        ),
        esp,
    )
    assert consentimiento.consentimiento_id is not None

    caso_actual = session.get(Caso, creado.id)
    assert (
        caso_actual.estado.value
        if hasattr(caso_actual.estado, "value")
        else caso_actual.estado
    ) == "Con consentimiento"

    # Segundo consentimiento para el mismo caso -> 409
    with pytest.raises(InclulabError) as exc_dup:
        caso_service.registrar_consentimiento(
            session,
            creado.id,
            ConsentimientoCreate(
                version="1.1",
                alcance={"texto": True},
                aceptado_por="persona",
            ),
            esp,
        )
    assert exc_dup.value.status_code == 409
    assert exc_dup.value.code == "consentimiento_ya_existe"

    # Revocar consentimiento bloquea el caso en estado Revocado
    rev = caso_service.revocar_consentimiento(session, creado.id, esp)
    assert rev.estado == "Revocado"
    assert rev.revocado_en is not None

    cons_db = session.get(Consentimiento, consentimiento.consentimiento_id)
    assert cons_db.revocado_en is not None

    with pytest.raises(InclulabError) as exc_bloqueado:
        caso_service.cambiar_estado(
            session,
            creado.id,
            CasoEstadoPatch(estado_destino="En evaluación"),
            esp,
        )
    assert exc_bloqueado.value.status_code == 409


def test_reasignar_caso_con_auditoria(session, seeded_db) -> None:
    esp = seeded_db["especialista"]
    coord = seeded_db["coordinador"]
    caso = seeded_db["caso"]

    resp = caso_service.reasignar_caso(
        session,
        caso.id,
        CasoReasignarRequest(
            nuevo_especialista_id=coord.id,
            motivo="Balanceo de carga",
        ),
        coord,
    )
    assert resp.caso_id == caso.id
    assert resp.especialista_id == coord.id

    caso_db = session.get(Caso, caso.id)
    assert caso_db.especialista_id == coord.id

    aud = session.scalars(
        select(Auditoria).where(
            Auditoria.entidad == "caso",
            Auditoria.entidad_id == caso.id,
            Auditoria.accion == "reasignar_caso",
        )
    ).first()
    assert aud is not None
    assert aud.detalle["anterior_especialista_id"] == str(esp.id)
    assert aud.detalle["nuevo_especialista_id"] == str(coord.id)
    assert aud.detalle["motivo"] == "Balanceo de carga"
