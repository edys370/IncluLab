"""Tests unitarios de entrevista_service (RF-12..RF-17)."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlmodel import select

from app.core.errors import InclulabError
from app.models.entrevista import Entrevista
from app.models.informe import Auditoria
from app.schemas.caso import CasoCreate
from app.schemas.entrevista import (
    AyudaRequest,
    EntrevistaIniciarRequest,
    TurnoCreateRequest,
)
from app.services import caso_service, entrevista_service


def test_iniciar_entrevista_sin_consentimiento_lanza_403(session, seeded_db) -> None:
    esp = seeded_db["especialista"]
    sin_consentimiento = caso_service.crear_caso(
        session,
        CasoCreate(nombre_completo="Sin Consentimiento", documento="1100220033"),
        esp,
    )

    with pytest.raises(InclulabError) as exc_info:
        entrevista_service.iniciar_entrevista(
            session,
            sin_consentimiento.id,
            EntrevistaIniciarRequest(modalidad="texto"),
            esp,
        )
    assert exc_info.value.status_code == 403
    assert exc_info.value.code == "consentimiento_requerido"


def test_flujo_entrevista_por_fases_turnos_pausa_ayuda_y_transcripcion(
    session, seeded_db
) -> None:
    esp = seeded_db["especialista"]
    caso = seeded_db["caso"]

    # Iniciar entrevista: primera pregunta debe ser fase apertura
    inicio = entrevista_service.iniciar_entrevista(
        session,
        caso.id,
        EntrevistaIniciarRequest(modalidad="texto"),
        esp,
    )
    assert inicio.modalidad == "texto"
    assert inicio.primera_pregunta is not None
    assert inicio.primera_pregunta.fase == "apertura"

    # Registrar turno 1 (apertura -> experiencia)
    t0 = datetime.now(UTC)
    turno1 = entrevista_service.registrar_turno(
        session,
        inicio.entrevista_id,
        TurnoCreateRequest(
            pregunta_id=inicio.primera_pregunta.pregunta_id,
            respuesta_texto="En las mañanas organizo mis materiales y salgo puntual.",
            timestamp_inicio=t0,
            timestamp_fin=t0 + timedelta(seconds=15),
        ),
        esp,
    )
    assert turno1.transcript == "En las mañanas organizo mis materiales y salgo puntual."
    assert turno1.resumen is not None
    assert turno1.cita is not None
    assert turno1.siguiente_pregunta is not None
    assert turno1.siguiente_pregunta.fase == "experiencia"

    # Registrar turno 2 (experiencia -> situaciones)
    t1 = t0 + timedelta(seconds=20)
    turno2 = entrevista_service.registrar_turno(
        session,
        inicio.entrevista_id,
        TurnoCreateRequest(
            pregunta_id=turno1.siguiente_pregunta.pregunta_id,
            respuesta_texto="Trabajé dos años clasificando carpetas en una oficina.",
            timestamp_inicio=t1,
            timestamp_fin=t1 + timedelta(seconds=18),
        ),
        esp,
    )
    assert turno2.siguiente_pregunta is not None
    assert turno2.siguiente_pregunta.fase == "situaciones"

    # Pausar, retomar y solicitar ayuda
    pausa = entrevista_service.cambiar_estado(
        session, inicio.entrevista_id, "en_pausa", esp
    )
    assert pausa.estado == "en_pausa"

    ayuda = entrevista_service.solicitar_ayuda(
        session,
        inicio.entrevista_id,
        AyudaRequest(mensaje="Necesito repetir la pregunta en lectura fácil"),
        esp,
    )
    assert ayuda.enviado is True

    aud_ayuda = session.scalars(
        select(Auditoria).where(
            Auditoria.entidad == "entrevista",
            Auditoria.entidad_id == inicio.entrevista_id,
            Auditoria.accion == "solicitar_ayuda",
        )
    ).first()
    assert aud_ayuda is not None
    assert "lectura fácil" in aud_ayuda.detalle["mensaje"]

    retoma = entrevista_service.cambiar_estado(
        session, inicio.entrevista_id, "en_curso", esp
    )
    assert retoma.estado == "en_curso"

    # Terminar entrevista
    cierre = entrevista_service.cambiar_estado(
        session, inicio.entrevista_id, "completada", esp
    )
    assert cierre.estado == "completada"

    entrevista_db = session.get(Entrevista, inicio.entrevista_id)
    assert entrevista_db.terminada_en is not None

    # Obtener transcripción ordenada
    transcripcion = entrevista_service.obtener_transcripcion(
        session, inicio.entrevista_id, esp
    )
    assert len(transcripcion) == 2
    assert transcripcion[0].turno_id == turno1.turno_id
    assert transcripcion[1].turno_id == turno2.turno_id
    assert transcripcion[0].timestamp_inicio <= transcripcion[1].timestamp_inicio
    assert transcripcion[0].cita is not None
    assert transcripcion[1].resumen is not None
