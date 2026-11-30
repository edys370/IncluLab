"""Tests de integración API para Estaciones Jetson y Perfiles funcionales (RF-19..RF-28)."""


def test_estaciones_jetson_ciclo_completo(client, seeded_db, auth_headers) -> None:
    headers_esp = auth_headers("especialista")
    caso_id = str(seeded_db["caso"].id)
    escenario_id = str(seeded_db["escenario"].id)

    # Registrar estación
    r_reg = client.post(
        "/api/v1/estaciones/registro",
        json={"nombre": "Jetson-Lab-Test", "ip": "192.168.1.77", "version_agente": "1.0.0"},
        headers=headers_esp,
    )
    assert r_reg.status_code == 201
    est_id = r_reg.json()["estacion_id"]

    # Heartbeat
    r_hb = client.post(f"/api/v1/estaciones/{est_id}/heartbeat", headers=headers_esp)
    assert r_hb.status_code == 200
    assert r_hb.json()["estado"] == "online"

    # Listar estaciones
    r_list = client.get("/api/v1/estaciones", headers=headers_esp)
    assert r_list.status_code == 200
    assert any(e["id"] == est_id for e in r_list.json())

    # Asignar escenario
    r_asig = client.post(
        f"/api/v1/estaciones/{est_id}/escenario/asignar",
        json={"caso_id": caso_id, "escenario_id": escenario_id},
        headers=headers_esp,
    )
    assert r_asig.status_code == 200
    ejec_id = r_asig.json()["ejecucion_id"]

    # Registrar mediciones
    r_med = client.post(
        f"/api/v1/estaciones/{est_id}/mediciones",
        json={"ejecucion_id": ejec_id, "mediciones": {"aciertos": 10, "tiempo_seg": 95}},
        headers=headers_esp,
    )
    assert r_med.status_code == 201
    assert r_med.json()["guardado"] is True

    # Parada de emergencia
    r_parada = client.post(f"/api/v1/estaciones/{est_id}/parada", headers=headers_esp)
    assert r_parada.status_code == 200
    assert r_parada.json()["estado"] == "detenida"


def test_perfiles_obtener_y_aprobar_403_luego_200(client, seeded_db, auth_headers) -> None:
    headers_esp = auth_headers("especialista")

    # Crear un caso nuevo sin fuentes (sin ficha, entrevista ni estación)
    r_caso = client.post(
        "/api/v1/casos",
        json={"nombre_completo": "María Gómez", "documento": "0912345678"},
        headers=headers_esp,
    )
    assert r_caso.status_code == 201
    nuevo_caso_id = r_caso.json()["id"]

    # Obtener perfil sin fuentes -> dimensiones vacías
    r_perf_empty = client.get(f"/api/v1/perfiles/{nuevo_caso_id}", headers=headers_esp)
    assert r_perf_empty.status_code == 200
    assert r_perf_empty.json()["dimensiones"] == {}
    assert r_perf_empty.json()["aprobado"] is False

    # Intentar aprobar sin dimensiones -> 403
    r_aprob_fail = client.post(
        f"/api/v1/perfiles/{nuevo_caso_id}/aprobar",
        json={"texto_editado": "Intento sin fuentes"},
        headers=headers_esp,
    )
    assert r_aprob_fail.status_code == 403

    # Ahora con el caso seeded_db: cargar ficha CIF para que tenga dimensiones completas
    caso_id = str(seeded_db["caso"].id)
    r_ficha = client.put(
        f"/api/v1/fichas/{caso_id}",
        json={
            "datos": {"cif_codes": {"d450": 1, "d160": 0}},
            "factores_entorno": [],
            "intereses": [],
        },
        headers=headers_esp,
    )
    assert r_ficha.status_code == 200

    r_perf_ok = client.get(f"/api/v1/perfiles/{caso_id}", headers=headers_esp)
    assert r_perf_ok.status_code == 200
    assert "d450" in r_perf_ok.json()["dimensiones"]

    # Aprobar perfil completo -> 200
    r_aprob_ok = client.post(
        f"/api/v1/perfiles/{caso_id}/aprobar",
        json={"texto_editado": "Perfil validado completamente."},
        headers=headers_esp,
    )
    assert r_aprob_ok.status_code == 200
    assert r_aprob_ok.json()["aprobado"] is True
