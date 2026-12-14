"""Tests de integración API para persistencia real de alertas de ayuda tras reinicio (RF-17)."""

from uuid import uuid4

from app.services import entrevista_service


def test_api_ayudas_persisten_tras_vaciar_cache_en_memoria(
    client, seeded_db, auth_headers
) -> None:
    headers_esp = auth_headers("especialista")
    caso = seeded_db["caso"]

    r_ini = client.post(
        f"/api/v1/entrevistas/{caso.id}/iniciar",
        json={"modalidad": "texto"},
        headers=headers_esp,
    )
    assert r_ini.status_code == 201
    entrevista_id = r_ini.json()["entrevista_id"]

    r_ayuda = client.post(
        f"/api/v1/entrevistas/{entrevista_id}/ayuda",
        json={"mensaje": "Necesito ayuda tras reinicio"},
        headers=headers_esp,
    )
    assert r_ayuda.status_code == 200
    alerta_id = r_ayuda.json()["alerta_id"]

    # Simular reinicio del servidor
    with entrevista_service._ALERTAS_LOCK:
        entrevista_service._ALERTAS_AYUDA.clear()

    r_pend = client.get("/api/v1/entrevistas/ayudas-pendientes", headers=headers_esp)
    assert r_pend.status_code == 200
    pendientes = r_pend.json()
    assert any(a["alerta_id"] == alerta_id for a in pendientes)

    # Vaciar caché de nuevo y atender directamente desde BD
    with entrevista_service._ALERTAS_LOCK:
        entrevista_service._ALERTAS_AYUDA.clear()

    r_atender = client.post(
        f"/api/v1/entrevistas/ayudas/{alerta_id}/atender",
        headers=headers_esp,
    )
    assert r_atender.status_code == 200
    assert r_atender.json()["atendida"] is True
    assert r_atender.json()["mensaje"] == "Necesito ayuda tras reinicio"

    r_pend2 = client.get("/api/v1/entrevistas/ayudas-pendientes", headers=headers_esp)
    assert r_pend2.status_code == 200
    assert all(a["alerta_id"] != alerta_id for a in r_pend2.json())


def test_api_atender_ayuda_inexistente_retorna_404(
    client, seeded_db, auth_headers
) -> None:
    headers_esp = auth_headers("especialista")
    r = client.post(
        f"/api/v1/entrevistas/ayudas/{uuid4()}/atender",
        headers=headers_esp,
    )
    assert r.status_code == 404
    assert r.json()["error"] == "alerta_no_encontrada"
