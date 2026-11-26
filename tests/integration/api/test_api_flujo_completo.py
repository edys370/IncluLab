"""Tests de integración API del flujo completo M2..M9 y RBAC (RF-06..RF-44, RNF-08)."""

from datetime import datetime, timezone


def test_flujo_completo_m2_a_m9(client, seeded_db, auth_headers) -> None:
    headers_esp = auth_headers("especialista")
    headers_coord = auth_headers("coordinador")
    headers_admin = auth_headers("admin")

    caso = seeded_db["caso"]
    caso_id = str(caso.id)
    puesto_id = str(seeded_db["puesto"].id)
    escenario_id = str(seeded_db["escenario"].id)

    # M2: Ficha CIF + búsqueda español
    r_cif = client.get("/api/v1/cif/buscar?q=caminar", headers=headers_esp)
    assert r_cif.status_code == 200
    assert any(item["codigo"] == "d450" for item in r_cif.json())

    r_ficha = client.put(
        f"/api/v1/fichas/{caso_id}",
        json={
            "datos": {"cif_codes": {"d450": 1, "atencion": 1}},
            "factores_entorno": [{"codigo": "e115", "tipo": "facilitador", "descripcion": "Ayuda técnica"}],
            "intereses": [{"tipo": "texto", "contenido": "Trabajo administrativo"}],
        },
        headers=headers_esp,
    )
    assert r_ficha.status_code == 200
    assert r_ficha.json()["version"] == 1

    r_vers = client.get(f"/api/v1/fichas/{caso_id}/versiones", headers=headers_esp)
    assert r_vers.status_code == 200
    assert len(r_vers.json()) == 1

    # M3: Entrevista simulada
    r_ent = client.post(
        f"/api/v1/entrevistas/{caso_id}/iniciar",
        json={"modalidad": "texto"},
        headers=headers_esp,
    )
    assert r_ent.status_code == 201
    ent_id = r_ent.json()["entrevista_id"]
    primera_q_id = r_ent.json()["primera_pregunta"]["pregunta_id"]

    r_turno = client.post(
        f"/api/v1/entrevistas/{ent_id}/turnos",
        json={
            "pregunta_id": primera_q_id,
            "respuesta_texto": "Me gusta organizar documentos en carpetas.",
            "timestamp_inicio": datetime.now(timezone.utc).isoformat(),
        },
        headers=headers_esp,
    )
    assert r_turno.status_code == 201
    assert r_turno.json()["cita"]

    assert client.post(f"/api/v1/entrevistas/{ent_id}/pausar", headers=headers_esp).status_code == 200
    assert client.post(f"/api/v1/entrevistas/{ent_id}/retomar", headers=headers_esp).status_code == 200
    assert (
        client.post(
            f"/api/v1/entrevistas/{ent_id}/ayuda",
            json={"mensaje": "Necesito pausa"},
            headers=headers_esp,
        ).status_code
        == 200
    )
    assert client.post(f"/api/v1/entrevistas/{ent_id}/terminar", headers=headers_esp).status_code == 200
    assert client.get(f"/api/v1/entrevistas/{ent_id}/transcripcion", headers=headers_esp).status_code == 200

    # M4: Estación Jetson
    r_reg = client.post(
        "/api/v1/estaciones/registro",
        json={"nombre": "Jetson-Lab-01", "ip": "192.168.1.50", "version_agente": "1.0.0"},
        headers=headers_esp,
    )
    assert r_reg.status_code == 201
    est_id = r_reg.json()["estacion_id"]

    assert client.post(f"/api/v1/estaciones/{est_id}/heartbeat", headers=headers_esp).status_code == 200
    assert len(client.get("/api/v1/estaciones", headers=headers_esp).json()) >= 1

    r_asig = client.post(
        f"/api/v1/estaciones/{est_id}/escenario/asignar",
        json={"caso_id": caso_id, "escenario_id": escenario_id},
        headers=headers_esp,
    )
    assert r_asig.status_code == 200
    ejec_id = r_asig.json()["ejecucion_id"]

    assert (
        client.post(
            f"/api/v1/estaciones/{est_id}/mediciones",
            json={"ejecucion_id": ejec_id, "mediciones": {"aciertos": 9, "tiempo_seg": 120}},
            headers=headers_esp,
        ).status_code
        == 201
    )
    assert client.post(f"/api/v1/estaciones/{est_id}/parada", headers=headers_esp).status_code == 200

    # M5: Perfil funcional-laboral
    r_perf = client.get(f"/api/v1/perfiles/{caso_id}", headers=headers_esp)
    assert r_perf.status_code == 200
    perfil_id = r_perf.json()["perfil_id"]

    r_aprob = client.post(
        f"/api/v1/perfiles/{caso_id}/aprobar",
        json={"texto_editado": "Perfil validado por especialista."},
        headers=headers_esp,
    )
    assert r_aprob.status_code == 200
    assert r_aprob.json()["aprobado"] is True

    # M6 & M7: Puestos, ajustes y compatibilidad
    assert client.get("/api/v1/puestos", headers=headers_esp).status_code == 200
    assert client.get("/api/v1/ajustes", headers=headers_esp).status_code == 200

    r_comp = client.post(
        "/api/v1/compatibilidad/calcular",
        json={"perfil_id": perfil_id, "puesto_id": puesto_id, "con_ajustes": True},
        headers=headers_esp,
    )
    assert r_comp.status_code == 200
    comp_id = r_comp.json()["compatibilidad_id"]
    assert 0 <= r_comp.json()["puntaje"] <= 100

    r_rank = client.get(f"/api/v1/compatibilidad/{caso_id}", headers=headers_esp)
    assert r_rank.status_code == 200
    assert len(r_rank.json()) >= 1

    assert (
        client.post(
            f"/api/v1/compatibilidad/{comp_id}/descartar",
            json={"motivo": "Distancia al domicilio"},
            headers=headers_esp,
        ).status_code
        == 200
    )

    # M8: Informes
    assert client.get(f"/api/v1/informes/{caso_id}", headers=headers_esp).status_code == 200
    r_pdf = client.post(f"/api/v1/informes/{caso_id}/generar-pdf", headers=headers_esp)
    assert r_pdf.status_code == 200
    assert r_pdf.json()["pdf_path"].endswith(".pdf")
    assert client.post(f"/api/v1/informes/{caso_id}/aprobar", json={}, headers=headers_esp).status_code == 200

    # M9: Admin & RBAC
    assert client.get("/api/v1/admin/usuarios", headers=headers_esp).status_code == 403
    assert client.get("/api/v1/admin/usuarios", headers=headers_admin).status_code == 200
    assert client.get("/api/v1/admin/auditoria", headers=headers_admin).status_code == 200
    assert client.get("/api/v1/admin/estadisticas", headers=headers_coord).status_code == 200
    r_csv = client.get("/api/v1/admin/export.csv", headers=headers_admin)
    assert r_csv.status_code == 200
    assert "codigo_seudonimo" in r_csv.text
