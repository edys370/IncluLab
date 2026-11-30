"""Tests unitarios de admin_service y estacion_service (RF-19..RF-25, RF-39..RF-44)."""

import csv
from datetime import UTC, datetime, timedelta

import pytest

from app.core.errors import InclulabError
from app.models.caso import Caso
from app.models.usuario import Sesion
from app.schemas.estacion import (
    EscenarioAsignarRequest,
    EstacionRegistroRequest,
    MedicionesRequest,
)
from app.schemas.usuario import UsuarioCreateRequest, UsuarioPatchRequest
from app.services import admin_service, estacion_service


def test_admin_estadisticas_grupos_minimo_5_y_csv_anonimizado(session, seeded_db) -> None:
    admin = seeded_db["admin"]
    esp = seeded_db["especialista"]

    # Con 4 casos en estado Registrado (<5) no debe exponerse ese grupo
    for idx in range(4):
        session.add(
            Caso(
                codigo_seudonimo=f"CASO-STAT-{idx}",
                estado="Registrado",
                especialista_id=esp.id,
            )
        )
    session.commit()

    stats_menor_5 = admin_service.obtener_estadisticas(session)
    assert stats_menor_5.total_registros >= 5
    assert all(g["total"] >= 5 for g in stats_menor_5.grupos)
    assert not any(g["grupo"] == "Registrado" for g in stats_menor_5.grupos)

    # Al llegar a 5 en Registrado sí debe aparecer el grupo
    session.add(
        Caso(
            codigo_seudonimo="CASO-STAT-4",
            estado="Registrado",
            especialista_id=esp.id,
        )
    )
    session.commit()

    stats_mayor_igual_5 = admin_service.obtener_estadisticas(session)
    grupos_map = {g["grupo"]: g["total"] for g in stats_mayor_igual_5.grupos}
    assert grupos_map["Registrado"] >= 5
    assert all(g["total"] >= 5 for g in stats_mayor_igual_5.grupos)

    # Exportación CSV anonimizado sin PII
    csv_buffer = admin_service.exportar_csv_anonimizado(session, admin)
    rows = list(csv.reader(csv_buffer))
    assert rows[0] == ["codigo_seudonimo", "estado", "actualizado_en"]
    assert len(rows) == stats_mayor_igual_5.total_registros + 1
    header_joined = ",".join(rows[0]).lower()
    assert "nombre" not in header_joined
    assert "cedula" not in header_joined
    assert "documento" not in header_joined


def test_admin_crear_usuario_y_desactivar_cierra_sesiones(session, seeded_db) -> None:
    admin = seeded_db["admin"]

    nuevo = admin_service.crear_usuario(
        session,
        UsuarioCreateRequest(
            email="nuevo.esp@inclulab.local",
            password="Password123!",
            rol="especialista",
            two_factor=False,
        ),
        admin,
    )
    assert nuevo.email == "nuevo.esp@inclulab.local"
    assert nuevo.rol == "especialista"
    assert nuevo.activo is True

    with pytest.raises(InclulabError) as exc_info:
        admin_service.crear_usuario(
            session,
            UsuarioCreateRequest(
                email="nuevo.esp@inclulab.local",
                password="Password123!",
                rol="especialista",
            ),
            admin,
        )
    assert exc_info.value.status_code == 409

    # Crear sesión activa con expira_en
    sesion_activa = Sesion(
        usuario_id=nuevo.id,
        token_hash="hash-sesion-test-001",
        activo=True,
        expira_en=datetime.now(UTC) + timedelta(hours=2),
    )
    session.add(sesion_activa)
    session.commit()

    res_patch = admin_service.actualizar_usuario(
        session,
        nuevo.id,
        UsuarioPatchRequest(activo=False),
        admin,
    )
    assert res_patch.usuario_id == nuevo.id
    assert res_patch.activo is False
    assert res_patch.sesiones_cerradas == 1

    session.refresh(sesion_activa)
    assert sesion_activa.activo is False


def test_estacion_registro_heartbeat_escenario_mediciones_y_parada(session, seeded_db) -> None:
    esp = seeded_db["especialista"]
    caso = seeded_db["caso"]
    escenario = seeded_db["escenario"]

    req = EstacionRegistroRequest(
        nombre="Jetson-Estacion-Unit-01",
        ip="192.168.10.50",
        version_agente="1.1.0",
    )
    reg = estacion_service.registrar_estacion(session, req)
    assert reg.estado == "online"
    est_id = reg.estacion_id

    hb = estacion_service.registrar_heartbeat(session, est_id)
    assert hb.estacion_id == est_id
    assert hb.estado == "online"
    assert hb.ultimo_heartbeat is not None

    estaciones = estacion_service.listar_estaciones(session)
    assert any(item.id == est_id for item in estaciones)

    asig = estacion_service.asignar_escenario(
        session,
        est_id,
        EscenarioAsignarRequest(
            caso_id=caso.id,
            escenario_id=escenario.id,
            consentimiento_video=True,
        ),
        esp,
    )
    assert asig.estado == "iniciada"

    med_res = estacion_service.guardar_mediciones(
        session,
        est_id,
        MedicionesRequest(
            ejecucion_id=asig.ejecucion_id,
            mediciones={"fps_promedio": 30.0, "frames_procesados": 120},
            video_path="/data/videos/test.mp4",
        ),
        esp,
    )
    assert med_res.guardado is True

    # Asignar una nueva ejecución para verificar parada de emergencia activa
    asig_2 = estacion_service.asignar_escenario(
        session,
        est_id,
        EscenarioAsignarRequest(
            caso_id=caso.id,
            escenario_id=escenario.id,
            consentimiento_video=False,
        ),
        esp,
    )
    parada = estacion_service.parada_emergencia(session, est_id, esp)
    assert parada.estado == "detenida"
    assert parada.ejecucion_id == asig_2.ejecucion_id
