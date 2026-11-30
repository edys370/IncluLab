"""Tests unitarios para Escenario, EstacionJetson y EstacionEjecucion (RF-19..RF-25)."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models.caso import Caso
from app.models.enums import EstadoEjecucion, EstadoEstacion
from app.models.estacion import Escenario, EstacionEjecucion, EstacionJetson


def test_crear_estacion_jetson_y_actualizar_heartbeat(session: Session) -> None:
    """Crea estación Jetson offline por defecto y registra heartbeat online (RF-20, RF-43)."""
    estacion = EstacionJetson(
        nombre="Jetson-Orin-01",
        ip="192.168.10.50",
        version_agente="1.2.0",
    )
    session.add(estacion)
    session.flush()
    session.refresh(estacion)

    assert estacion.id is not None
    assert estacion.estado == EstadoEstacion.OFFLINE
    assert estacion.ultimo_heartbeat is None

    ahora = datetime.now(UTC)
    estacion.estado = EstadoEstacion.ONLINE
    estacion.ultimo_heartbeat = ahora
    session.add(estacion)
    session.flush()
    session.refresh(estacion)

    assert estacion.estado == EstadoEstacion.ONLINE
    assert estacion.ultimo_heartbeat is not None


def test_crear_escenario_con_instrucciones_y_mediciones(session: Session) -> None:
    """Crea escenario multimodal con duración, mediciones y reglas de seguridad (RF-19)."""
    escenario = Escenario(
        nombre="Clasificación de insumos",
        instrucciones={
            "texto": "Ordene los paquetes por color y etiqueta.",
            "lectura_facil": "Separe las cajas según su color.",
            "audio_url": "/media/escenarios/clasificacion.mp3",
        },
        duracion_seg=180,
        mediciones={"metricas": ["tiempo_total_seg", "precision_pct", "pausas"]},
        reglas_seguridad={"peso_max_kg": 2, "parada_emergencia": True},
    )
    session.add(escenario)
    session.flush()
    session.refresh(escenario)

    assert escenario.id is not None
    assert escenario.duracion_seg == 180
    assert escenario.version == 1
    assert escenario.activo is True
    assert escenario.reglas_seguridad["parada_emergencia"] is True


def test_estacion_ejecucion_consentimiento_video_condicional(
    session: Session,
    caso_registrado: Caso,
) -> None:
    """Valida ejecución sin video por defecto y con video solo si hay consentimiento (RF-24)."""
    escenario = Escenario(
        nombre="Ensamblaje básico",
        instrucciones={"texto": "Unir piezas A y B."},
        duracion_seg=120,
        mediciones={"metricas": ["tiempo_total_seg"]},
    )
    estacion = EstacionJetson(
        nombre="Jetson-Orin-02",
        ip="192.168.10.51",
        estado=EstadoEstacion.ONLINE,
    )
    session.add_all([escenario, estacion])
    session.flush()

    ejecucion_sin_video = EstacionEjecucion(
        caso_id=caso_registrado.id,
        escenario_id=escenario.id,
        estacion_id=estacion.id,
    )
    session.add(ejecucion_sin_video)
    session.flush()
    session.refresh(ejecucion_sin_video)

    assert ejecucion_sin_video.estado == EstadoEjecucion.INICIADA
    assert ejecucion_sin_video.consentimiento_video is False
    assert ejecucion_sin_video.video_path is None
    assert ejecucion_sin_video.iniciada_en is not None

    ejecucion_con_video = EstacionEjecucion(
        caso_id=caso_registrado.id,
        escenario_id=escenario.id,
        estacion_id=estacion.id,
        estado=EstadoEjecucion.COMPLETADA,
        consentimiento_video=True,
        video_path="/media/videos/ejecucion_02.mp4",
        mediciones={"tiempo_total_seg": 95, "precision_pct": 94.0},
        terminada_en=datetime.now(UTC),
    )
    session.add(ejecucion_con_video)
    session.flush()
    session.refresh(ejecucion_con_video)

    assert ejecucion_con_video.consentimiento_video is True
    assert ejecucion_con_video.video_path == "/media/videos/ejecucion_02.mp4"
    assert ejecucion_con_video.estado == EstadoEjecucion.COMPLETADA
