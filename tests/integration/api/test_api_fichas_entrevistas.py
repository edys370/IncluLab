"""Tests de integración API para Fichas CIF y Entrevistas adaptativas (RF-06..RF-18)."""

from datetime import UTC, datetime


def test_fichas_cif_y_versionado(client, seeded_db, auth_headers) -> None:
    headers_esp = auth_headers("especialista")
    caso_id = str(seeded_db["caso"].id)

    # Búsqueda CIF en español -> encuentra d450 ("Caminar")
    r_cif = client.get("/api/v1/cif/buscar?q=caminar", headers=headers_esp)
    assert r_cif.status_code == 200
    items = r_cif.json()
    assert any(item["codigo"] == "d450" for item in items)

    # PUT /api/v1/fichas/{caso_id} crea versión 1
    r_put1 = client.put(
        f"/api/v1/fichas/{caso_id}",
        json={
            "datos": {"cif_codes": {"d450": 1, "b140": 1}},
            "factores_entorno": [
                {"codigo": "e115", "tipo": "facilitador", "descripcion": "Ayuda técnica"}
            ],
            "intereses": [{"tipo": "texto", "contenido": "Trabajo administrativo"}],
        },
        headers=headers_esp,
    )
    assert r_put1.status_code == 200
    assert r_put1.json()["version"] == 1

    # GET /api/v1/fichas/{caso_id} retorna la versión vigente
    r_get = client.get(f"/api/v1/fichas/{caso_id}", headers=headers_esp)
    assert r_get.status_code == 200
    data_get = r_get.json()
    assert data_get["caso_id"] == caso_id
    assert data_get["version"] == 1
    assert data_get["datos"]["cif_codes"]["d450"] == 1
    assert len(data_get["factores_entorno"]) == 1
    assert len(data_get["intereses"]) == 1

    # Segundo PUT genera versión 2
    r_put2 = client.put(
        f"/api/v1/fichas/{caso_id}",
        json={
            "datos": {"cif_codes": {"d450": 2, "b140": 1}},
            "factores_entorno": [],
            "intereses": [{"tipo": "texto", "contenido": "Archivo digital"}],
        },
        headers=headers_esp,
    )
    assert r_put2.status_code == 200
    assert r_put2.json()["version"] == 2

    # GET /api/v1/fichas/{caso_id}/versiones lista ambas versiones
    r_vers = client.get(f"/api/v1/fichas/{caso_id}/versiones", headers=headers_esp)
    assert r_vers.status_code == 200
    versiones = r_vers.json()
    assert len(versiones) == 2
    assert {v["version"] for v in versiones} == {1, 2}


def test_entrevistas_ciclo_completo_y_transcripcion(client, seeded_db, auth_headers) -> None:
    headers_esp = auth_headers("especialista")
    caso_id = str(seeded_db["caso"].id)

    # Iniciar entrevista
    r_init = client.post(
        f"/api/v1/entrevistas/{caso_id}/iniciar",
        json={"modalidad": "texto"},
        headers=headers_esp,
    )
    assert r_init.status_code == 201
    init_data = r_init.json()
    ent_id = init_data["entrevista_id"]
    primera_q_id = init_data["primera_pregunta"]["pregunta_id"]

    # Registrar turno
    r_turno = client.post(
        f"/api/v1/entrevistas/{ent_id}/turnos",
        json={
            "pregunta_id": primera_q_id,
            "respuesta_texto": "Me gusta clasificar documentos y usar la computadora.",
            "timestamp_inicio": datetime.now(UTC).isoformat(),
        },
        headers=headers_esp,
    )
    assert r_turno.status_code == 201
    turno_data = r_turno.json()
    assert turno_data["cita"]

    # Pausar y retomar
    r_pausar = client.post(f"/api/v1/entrevistas/{ent_id}/pausar", headers=headers_esp)
    assert r_pausar.status_code == 200
    assert r_pausar.json()["estado"] == "en_pausa"

    r_retomar = client.post(f"/api/v1/entrevistas/{ent_id}/retomar", headers=headers_esp)
    assert r_retomar.status_code == 200
    assert r_retomar.json()["estado"] == "en_curso"

    # Solicitar ayuda
    r_ayuda = client.post(
        f"/api/v1/entrevistas/{ent_id}/ayuda",
        json={"mensaje": "Necesito apoyo del especialista"},
        headers=headers_esp,
    )
    assert r_ayuda.status_code == 200
    assert r_ayuda.json()["enviado"] is True

    # Terminar entrevista
    r_term = client.post(f"/api/v1/entrevistas/{ent_id}/terminar", headers=headers_esp)
    assert r_term.status_code == 200
    assert r_term.json()["estado"] == "completada"

    # Obtener transcripción
    r_trans = client.get(f"/api/v1/entrevistas/{ent_id}/transcripcion", headers=headers_esp)
    assert r_trans.status_code == 200
    turnos = r_trans.json()
    assert len(turnos) >= 1
    assert turnos[0]["pregunta_id"] == primera_q_id
    assert "clasificar documentos" in turnos[0]["transcript"]
