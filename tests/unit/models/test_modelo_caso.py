"""Tests unitarios para Caso, CasoHistorial y Consentimiento (RF-01..RF-05)."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.orm import Session

from app.models.caso import Caso, CasoHistorial, Consentimiento
from app.models.enums import AceptadoPor, EstadoCaso, TipoDocumentoConsentimiento
from app.models.usuario import Usuario


def test_crear_caso_con_codigo_seudonimo_y_estado_inicial_registrado(
    session: Session,
    usuario_especialista: Usuario,
) -> None:
    """Un caso nuevo inicia en estado Registrado y usa código seudónimo (RF-02)."""
    caso = Caso(
        codigo_seudonimo="INL-2026-001",
        especialista_id=usuario_especialista.id,
    )
    session.add(caso)
    session.flush()
    session.refresh(caso)

    assert caso.id is not None
    assert caso.codigo_seudonimo == "INL-2026-001"
    assert caso.estado == EstadoCaso.REGISTRADO
    assert caso.especialista_id == usuario_especialista.id
    assert caso.created_at is not None
    assert caso.updated_at is not None


def test_caso_historial_registra_transiciones_de_estado(
    session: Session,
    caso_registrado: Caso,
    usuario_especialista: Usuario,
) -> None:
    """Registra transiciones de máquina de estados en caso_historial."""
    h1 = CasoHistorial(
        caso_id=caso_registrado.id,
        estado_origen=None,
        estado_destino=EstadoCaso.REGISTRADO,
        usuario_id=usuario_especialista.id,
        detalle={"motivo": "Alta inicial de caso"},
    )
    caso_registrado.estado = EstadoCaso.CON_CONSENTIMIENTO
    h2 = CasoHistorial(
        caso_id=caso_registrado.id,
        estado_origen=EstadoCaso.REGISTRADO,
        estado_destino=EstadoCaso.CON_CONSENTIMIENTO,
        usuario_id=usuario_especialista.id,
        detalle={"motivo": "Consentimiento firmado", "version": "1.0"},
    )
    session.add_all([h1, caso_registrado, h2])
    session.flush()

    assert h1.id is not None
    assert h2.estado_origen == EstadoCaso.REGISTRADO
    assert h2.estado_destino == EstadoCaso.CON_CONSENTIMIENTO
    assert h2.detalle == {"motivo": "Consentimiento firmado", "version": "1.0"}
    assert h2.timestamp is not None


def test_consentimiento_aceptacion_y_revocacion(
    session: Session,
    usuario_especialista: Usuario,
) -> None:
    """Registra consentimiento informado y permite revocarlo (RF-03, RF-04)."""
    caso = Caso(
        codigo_seudonimo=f"CASO-{uuid4().hex[:8]}",
        especialista_id=usuario_especialista.id,
    )
    session.add(caso)
    session.flush()

    consentimiento = Consentimiento(
        caso_id=caso.id,
        version="v1.0",
        alcance={
            "texto": True,
            "audio": True,
            "video_lsec": False,
            "lectura_facil": True,
        },
        aceptado_por=AceptadoPor.PERSONA,
        tipo_documento=TipoDocumentoConsentimiento.LECTURA_FACIL,
    )
    session.add(consentimiento)
    session.flush()
    session.refresh(consentimiento)

    assert consentimiento.id is not None
    assert consentimiento.aceptado_en is not None
    assert consentimiento.revocado_en is None
    assert consentimiento.alcance["audio"] is True

    # Revocación del consentimiento (RF-04)
    momento_revocacion = datetime.now(UTC)
    consentimiento.revocado_en = momento_revocacion
    caso.estado = EstadoCaso.REVOCADO
    session.add_all([consentimiento, caso])
    session.flush()
    session.refresh(consentimiento)
    session.refresh(caso)

    assert consentimiento.revocado_en is not None
    assert caso.estado == EstadoCaso.REVOCADO
