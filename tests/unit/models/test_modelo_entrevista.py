"""Tests unitarios para PreguntaBanco, Entrevista y EntrevistaTurno (RF-12..RF-16)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.models.caso import Caso
from app.models.entrevista import Entrevista, EntrevistaTurno, PreguntaBanco
from app.models.enums import EstadoEntrevista, FasePregunta, ModalidadEntrevista


def test_crear_pregunta_banco_por_fase(session: Session) -> None:
    """Crea preguntas del banco con fase, versión y estado activo."""
    pregunta = PreguntaBanco(
        fase=FasePregunta.APERTURA,
        texto_original="¿Qué actividades laborales te resultan más cómodas?",
        dimension="autonomia",
        version=1,
    )
    session.add(pregunta)
    session.flush()
    session.refresh(pregunta)

    assert pregunta.id is not None
    assert pregunta.fase == FasePregunta.APERTURA
    assert pregunta.activo is True
    assert pregunta.version == 1


@pytest.mark.parametrize(
    "modalidad",
    [
        ModalidadEntrevista.VOZ,
        ModalidadEntrevista.TEXTO,
        ModalidadEntrevista.LECTURA_FACIL,
    ],
)
def test_crear_entrevista_con_modalidad_y_estado_pendiente(
    session: Session,
    caso_registrado: Caso,
    modalidad: ModalidadEntrevista,
) -> None:
    """Crea una entrevista con modalidad válida y estado inicial pendiente (RF-12)."""
    entrevista = Entrevista(
        caso_id=caso_registrado.id,
        modalidad=modalidad,
    )
    session.add(entrevista)
    session.flush()
    session.refresh(entrevista)

    assert entrevista.id is not None
    assert entrevista.caso_id == caso_registrado.id
    assert entrevista.modalidad == modalidad
    assert entrevista.estado == EstadoEntrevista.PENDIENTE
    assert entrevista.iniciada_en is None
    assert entrevista.terminada_en is None


def test_entrevista_turno_con_transcript_marcas_tiempo_y_resumen_con_cita(
    session: Session,
    caso_registrado: Caso,
) -> None:
    """Persiste turno con transcript, timestamps, resumen y cita trazable (RF-15, RF-16)."""
    pregunta = PreguntaBanco(
        fase=FasePregunta.EXPERIENCIA,
        texto_original="Cuéntame sobre tu experiencia usando herramientas digitales.",
        dimension="competencia_digital",
    )
    entrevista = Entrevista(
        caso_id=caso_registrado.id,
        estado=EstadoEntrevista.EN_CURSO,
        modalidad=ModalidadEntrevista.VOZ,
        iniciada_en=datetime.now(UTC),
    )
    session.add_all([pregunta, entrevista])
    session.flush()

    inicio = datetime.now(UTC)
    fin = inicio + timedelta(seconds=38)
    turno = EntrevistaTurno(
        entrevista_id=entrevista.id,
        pregunta_id=pregunta.id,
        respuesta_audio_path="/media/entrevistas/turno_01.wav",
        transcript="He trabajado organizando inventario con hoja de cálculo.",
        timestamp_inicio=inicio,
        timestamp_fin=fin,
        cita="He trabajado organizando inventario con hoja de cálculo.",
        resumen="Experiencia previa en registro de inventario digital.",
        correccion_usuario=False,
    )
    session.add(turno)
    session.flush()
    session.refresh(turno)

    assert turno.id is not None
    assert turno.entrevista_id == entrevista.id
    assert turno.pregunta_id == pregunta.id
    assert turno.timestamp_inicio is not None
    assert turno.timestamp_fin is not None
    assert turno.transcript is not None
    assert turno.cita in turno.transcript
    assert turno.resumen is not None
    assert turno.correccion_usuario is False
