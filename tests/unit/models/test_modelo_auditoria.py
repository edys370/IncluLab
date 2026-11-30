"""Tests unitarios para Auditoria, EstadisticaAgregada y ExportacionCsv (RF-39, RF-41, RF-44)."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy.orm import Session

from app.models.informe import Auditoria, EstadisticaAgregada, ExportacionCsv
from app.models.usuario import Usuario


def test_insert_auditoria(
    session: Session,
    usuario_especialista: Usuario,
) -> None:
    """Inserta un registro de auditoría con timestamp automático (RF-41)."""
    entidad_id = uuid4()
    registro = Auditoria(
        usuario_id=usuario_especialista.id,
        accion="CREAR_CASO",
        entidad="caso",
        entidad_id=entidad_id,
        detalle={"codigo_seudonimo": "INL-2026-099"},
    )
    session.add(registro)
    session.flush()
    session.refresh(registro)

    assert registro.id is not None
    assert registro.usuario_id == usuario_especialista.id
    assert registro.accion == "CREAR_CASO"
    assert registro.entidad == "caso"
    assert registro.entidad_id == entidad_id
    assert registro.timestamp is not None


def test_crear_estadistica_agregada_grupo_minimo_cinco(session: Session) -> None:
    """Persiste estadísticas agregadas anonimizadas con grupos >= 5 (RF-39)."""
    estadistica = EstadisticaAgregada(
        tipo="compatibilidad_promedio",
        periodo="2026-Q1",
        datos={"total_casos": 12, "puntaje_promedio": 84.5, "suprimido": False},
    )
    session.add(estadistica)
    session.flush()
    session.refresh(estadistica)

    assert estadistica.id is not None
    assert estadistica.tipo == "compatibilidad_promedio"
    assert estadistica.periodo == "2026-Q1"
    assert estadistica.datos["total_casos"] >= 5


def test_crear_exportacion_csv(
    session: Session,
    usuario_coordinador: Usuario,
) -> None:
    """Registra una exportación CSV anonimizada con filas y ruta (RF-44)."""
    exportacion = ExportacionCsv(
        usuario_id=usuario_coordinador.id,
        periodo="2026-03",
        ruta_archivo="/exports/anon_2026_03.csv",
        filas_exportadas=25,
    )
    session.add(exportacion)
    session.flush()
    session.refresh(exportacion)

    assert exportacion.id is not None
    assert exportacion.usuario_id == usuario_coordinador.id
    assert exportacion.filas_exportadas == 25
    assert exportacion.created_at is not None
