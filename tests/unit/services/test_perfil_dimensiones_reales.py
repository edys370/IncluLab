"""Tests TDD de cálculo real de dimensiones en perfil_service sin valores fijos (RF-26)."""

from __future__ import annotations

from datetime import UTC, datetime

from app.models.entrevista import Entrevista, EntrevistaTurno
from app.models.estacion import EstacionEjecucion
from app.services import ia_service, perfil_service


def test_perfil_dimensiones_calculadas_sin_hardcode(session, seeded_db, monkeypatch) -> None:
    """Verifica que comunicacion_entrevista y desempeno_estacion varíen según datos reales."""
    caso = seeded_db["caso"]
    usuario = seeded_db["especialista"]
    escenario = seeded_db["escenario"]
    estacion = seeded_db["estacion"]
    preguntas = seeded_db["preguntas"]

    entrevista = Entrevista(caso_id=caso.id, modalidad="texto", estado="completada")
    session.add(entrevista)
    session.flush()

    # 1 turno con respuesta y resumen (100) + 1 turno vacío (0) => promedio 50
    t1 = EntrevistaTurno(
        entrevista_id=entrevista.id,
        pregunta_id=preguntas[0].id,
        respuesta_texto="Organizo mis tareas por prioridad.",
        resumen="Planifica tareas por prioridad.",
        timestamp_inicio=datetime.now(UTC),
    )
    t2 = EntrevistaTurno(
        entrevista_id=entrevista.id,
        pregunta_id=preguntas[1].id,
        respuesta_texto="",
        timestamp_inicio=datetime.now(UTC),
    )

    # 1 ejecución con 7 aciertos y 3 errores (70) + 1 ejecución detenida sin frames (50) => promedio 60
    e1 = EstacionEjecucion(
        caso_id=caso.id,
        escenario_id=escenario.id,
        estacion_id=estacion.id,
        mediciones={"aciertos": 7, "errores": 3},
        estado="completada",
    )
    e2 = EstacionEjecucion(
        caso_id=caso.id,
        escenario_id=escenario.id,
        estacion_id=estacion.id,
        mediciones={"fps_promedio": 0.0, "frames_procesados": 0},
        estado="detenida",
    )
    session.add_all([t1, t2, e1, e2])
    session.commit()

    monkeypatch.setattr(
        ia_service,
        "generar_borrador_perfil",
        lambda codigo_seudonimo, dimensiones: "Borrador real",
    )

    perfil = perfil_service.obtener_perfil(db=session, caso_id=caso.id, usuario=usuario)
    assert perfil.dimensiones["comunicacion_entrevista"]["valor"] == 50
    assert perfil.dimensiones["comunicacion_entrevista"]["turnos_count"] == 2
    assert perfil.dimensiones["desempeno_estacion"]["valor"] == 60
    assert perfil.dimensiones["desempeno_estacion"]["ejecuciones_count"] == 2
