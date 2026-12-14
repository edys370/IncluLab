"""Tests unitarios para persistencia real de alertas de ayuda (RF-17) y worker de purga (RF-04)."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlmodel import select

from app.core.errors import InclulabError
from app.models.informe import Auditoria
from app.schemas.caso import CasoCreate
from app.schemas.consentimiento import ConsentimientoCreate
from app.schemas.entrevista import (
    AyudaRequest,
    EntrevistaIniciarRequest,
    TurnoCreateRequest,
)
from app.services import caso_service, entrevista_service
from app.workers import purga_worker


def test_solicitar_ayuda_persiste_en_auditoria(session, seeded_db) -> None:
    esp = seeded_db["especialista"]
    caso = seeded_db["caso"]
    ent = entrevista_service.iniciar_entrevista(
        session,
        caso.id,
        EntrevistaIniciarRequest(modalidad="texto"),
        esp,
    )

    resp = entrevista_service.solicitar_ayuda(
        session,
        ent.entrevista_id,
        AyudaRequest(mensaje="Necesito apoyo técnico"),
        esp,
    )
    assert resp.enviado is True
    assert resp.alerta_id is not None

    aud = session.scalars(
        select(Auditoria).where(
            Auditoria.accion == "solicitar_ayuda",
            Auditoria.entidad == "entrevista",
            Auditoria.entidad_id == ent.entrevista_id,
        )
    ).first()
    assert aud is not None
    assert aud.detalle is not None
    assert aud.detalle.get("mensaje") == "Necesito apoyo técnico"
    assert aud.detalle.get("alerta_id") == str(resp.alerta_id)


def test_listar_ayudas_pendientes_reconstruye_desde_bd_sin_cache(
    session, seeded_db
) -> None:
    esp = seeded_db["especialista"]
    caso = seeded_db["caso"]
    ent = entrevista_service.iniciar_entrevista(
        session,
        caso.id,
        EntrevistaIniciarRequest(modalidad="texto"),
        esp,
    )

    resp = entrevista_service.solicitar_ayuda(
        session,
        ent.entrevista_id,
        AyudaRequest(mensaje="Ayuda persistida tras reinicio"),
        esp,
    )

    # Simular reinicio del servidor vaciando la caché en memoria
    with entrevista_service._ALERTAS_LOCK:
        entrevista_service._ALERTAS_AYUDA.clear()

    pendientes = entrevista_service.listar_ayudas_pendientes(session)
    encontrada = next((a for a in pendientes if a.alerta_id == resp.alerta_id), None)
    assert encontrada is not None
    assert encontrada.entrevista_id == ent.entrevista_id
    assert encontrada.caso_id == caso.id
    assert encontrada.mensaje == "Ayuda persistida tras reinicio"
    assert encontrada.usuario_id == esp.id
    assert encontrada.atendida is False


def test_atender_ayuda_funciona_tras_reinicio_y_quita_de_pendientes(
    session, seeded_db
) -> None:
    esp = seeded_db["especialista"]
    caso = seeded_db["caso"]
    ent = entrevista_service.iniciar_entrevista(
        session,
        caso.id,
        EntrevistaIniciarRequest(modalidad="texto"),
        esp,
    )

    resp = entrevista_service.solicitar_ayuda(
        session,
        ent.entrevista_id,
        AyudaRequest(mensaje="Pausa urgente"),
        esp,
    )

    # Vaciar caché para simular reinicio entre solicitud y atención
    with entrevista_service._ALERTAS_LOCK:
        entrevista_service._ALERTAS_AYUDA.clear()

    atendida = entrevista_service.atender_ayuda(session, resp.alerta_id, esp)
    assert atendida.alerta_id == resp.alerta_id
    assert atendida.entrevista_id == ent.entrevista_id
    assert atendida.caso_id == caso.id
    assert atendida.mensaje == "Pausa urgente"
    assert atendida.atendida is True
    assert atendida.atendida_en is not None

    aud_at = session.scalars(
        select(Auditoria).where(
            Auditoria.accion == "atender_ayuda",
            Auditoria.entidad == "entrevista",
            Auditoria.entidad_id == ent.entrevista_id,
        )
    ).first()
    assert aud_at is not None
    assert aud_at.detalle is not None
    assert aud_at.detalle.get("alerta_id") == str(resp.alerta_id)

    # Tras vaciar caché nuevamente, tampoco debe figurar como pendiente
    with entrevista_service._ALERTAS_LOCK:
        entrevista_service._ALERTAS_AYUDA.clear()

    pendientes = entrevista_service.listar_ayudas_pendientes(session)
    assert all(a.alerta_id != resp.alerta_id for a in pendientes)


def test_atender_ayuda_inexistente_lanza_404(session, seeded_db) -> None:
    esp = seeded_db["especialista"]
    with pytest.raises(InclulabError) as exc_info:
        entrevista_service.atender_ayuda(session, uuid4(), esp)
    assert exc_info.value.code == "alerta_no_encontrada"
    assert exc_info.value.status_code == 404


def test_purga_worker_run_once_delega_y_retorna_resumen(session, seeded_db) -> None:
    esp = seeded_db["especialista"]

    creado = caso_service.crear_caso(
        session,
        CasoCreate(nombre_completo="Persona Purga Worker", documento="0102030488"),
        esp,
    )
    caso_service.registrar_consentimiento(
        session,
        creado.id,
        ConsentimientoCreate(
            version="1.0",
            alcance={"texto": True},
            aceptado_por="persona",
        ),
        esp,
    )
    ent = entrevista_service.iniciar_entrevista(
        session,
        creado.id,
        EntrevistaIniciarRequest(modalidad="texto"),
        esp,
    )
    entrevista_service.registrar_turno(
        session,
        ent.entrevista_id,
        TurnoCreateRequest(
            pregunta_id=ent.primera_pregunta.pregunta_id,
            respuesta_texto="Dato a purgar por worker",
            timestamp_inicio=datetime.now(UTC),
        ),
        esp,
    )
    caso_service.revocar_consentimiento(session, creado.id, esp)

    resumen = purga_worker.run_once(session=session, dias_gracia=0)
    assert isinstance(resumen, dict)
    assert resumen["purgados"] >= 1
    assert resumen["dias_gracia"] == 0
    assert "ejecutado_en" in resumen
