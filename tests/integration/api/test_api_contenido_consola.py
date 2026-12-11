"""Tests de integración API para contenido versionado, CIF dinámico, consola y O*NET."""


def test_api_contenido_versionado_rf42(client, seeded_db, auth_headers) -> None:
    headers_admin = auth_headers("admin")
    headers_coord = auth_headers("coordinador")
    headers_esp = auth_headers("especialista")

    # Especialista no puede acceder
    r_forbidden = client.get("/api/v1/admin/contenido", headers=headers_esp)
    assert r_forbidden.status_code == 403

    # Coordinador no puede crear/activar contenido (solo admin)
    r_coord_create = client.post(
        "/api/v1/admin/contenido",
        json={"tipo": "rubrica", "datos": {"criterio": "claridad", "peso": 1.0}},
        headers=headers_coord,
    )
    assert r_coord_create.status_code == 403

    # Admin crea v1 y v2
    r_v1 = client.post(
        "/api/v1/admin/contenido",
        json={"tipo": "rubrica", "datos": {"criterio": "claridad", "peso": 1.0}},
        headers=headers_admin,
    )
    assert r_v1.status_code == 201
    v1_id = r_v1.json()["id"]
    assert r_v1.json()["version"] == 1

    r_v2 = client.post(
        "/api/v1/admin/contenido",
        json={"tipo": "rubrica", "datos": {"criterio": "claridad", "peso": 2.0}},
        headers=headers_admin,
    )
    assert r_v2.status_code == 201
    v2_id = r_v2.json()["id"]
    assert r_v2.json()["version"] == 2

    # Admin activa v1, luego v2
    r_act1 = client.post(
        f"/api/v1/admin/contenido/{v1_id}/activar",
        headers=headers_admin,
    )
    assert r_act1.status_code == 200
    assert r_act1.json()["activo"] is True

    r_act2 = client.post(
        f"/api/v1/admin/contenido/{v2_id}/activar",
        headers=headers_admin,
    )
    assert r_act2.status_code == 200
    assert r_act2.json()["activo"] is True

    # Coordinador puede listar con filtro ?tipo=rubrica
    r_list = client.get("/api/v1/admin/contenido?tipo=rubrica", headers=headers_coord)
    assert r_list.status_code == 200
    items = r_list.json()
    assert len(items) == 2
    assert sum(1 for i in items if i["activo"]) == 1


def test_api_cif_esquema_dinamico_rf11(client, seeded_db, auth_headers) -> None:
    headers_esp = auth_headers("especialista")
    headers_coord = auth_headers("coordinador")

    r_esquema = client.get("/api/v1/cif/esquema", headers=headers_esp)
    assert r_esquema.status_code == 200
    assert any(c["codigo"] == "d450" for c in r_esquema.json())

    # Especialista no puede agregar códigos CIF
    r_forb = client.post(
        "/api/v1/cif/codigos",
        json={
            "codigo": "d845",
            "descripcion": "Conseguir, mantener y finalizar un trabajo",
            "dominio": "vida_laboral",
        },
        headers=headers_esp,
    )
    assert r_forb.status_code == 403

    # Coordinador agrega código nuevo y búsqueda inmediata lo encuentra
    r_add = client.post(
        "/api/v1/cif/codigos",
        json={
            "codigo": "d845",
            "descripcion": "Conseguir, mantener y finalizar un trabajo",
            "dominio": "vida_laboral",
        },
        headers=headers_coord,
    )
    assert r_add.status_code == 201
    assert r_add.json()["codigo"] == "d845"

    r_buscar = client.get("/api/v1/cif/buscar?q=finalizar", headers=headers_esp)
    assert r_buscar.status_code == 200
    assert any(c["codigo"] == "d845" for c in r_buscar.json())


def test_api_escenarios_puestos_ajustes_onet(client, seeded_db, auth_headers) -> None:
    headers_esp = auth_headers("especialista")
    headers_coord = auth_headers("coordinador")
    puesto_id = str(seeded_db["puesto"].id)

    # RF-19: Escenarios CRUD
    r_esc_forb = client.post(
        "/api/v1/estaciones/escenarios",
        json={
            "nombre": "Escenario Test",
            "instrucciones": {"texto": "Paso 1"},
            "duracion_seg": 120,
        },
        headers=headers_esp,
    )
    assert r_esc_forb.status_code == 403

    r_esc_create = client.post(
        "/api/v1/estaciones/escenarios",
        json={
            "nombre": "Escenario Empaque",
            "instrucciones": {"texto": "Empacar 5 piezas"},
            "duracion_seg": 180,
            "mediciones": {"errores": 0},
        },
        headers=headers_coord,
    )
    assert r_esc_create.status_code == 201
    esc_id = r_esc_create.json()["escenario_id"]

    r_esc_patch = client.patch(
        f"/api/v1/estaciones/escenarios/{esc_id}",
        json={"activo": False, "duracion_seg": 200},
        headers=headers_coord,
    )
    assert r_esc_patch.status_code == 200
    assert r_esc_patch.json()["activo"] is False
    assert r_esc_patch.json()["duracion_seg"] == 200

    # RF-29/30: PATCH puesto
    r_puesto_patch = client.patch(
        f"/api/v1/puestos/{puesto_id}",
        json={"estado": "borrador", "demandas": {"atencion": 5, "memoria": 3}},
        headers=headers_coord,
    )
    assert r_puesto_patch.status_code == 200
    assert r_puesto_patch.json()["estado"] == "borrador"

    # RF-31: POST ajuste
    r_ajuste = client.post(
        "/api/v1/ajustes",
        json={
            "dimension": "movilidad",
            "limitacion": "baja_destreza",
            "descripcion": "Teclado ergonómico de teclas grandes",
            "costo_estimado": "medio",
            "referencia": "JAN",
        },
        headers=headers_coord,
    )
    assert r_ajuste.status_code == 201
    assert r_ajuste.json()["dimension"] == "movilidad"

    # RF-30: POST importar O*NET
    r_onet = client.post(
        "/api/v1/puestos/importar-onet",
        json={
            "items": [
                {
                    "onet_code": "43-4051.00",
                    "title": "Customer Service Representatives",
                    "skills": {"Speaking": 4.2, "Active Listening": 4.5},
                    "abilities": {"Oral Expression": 4.1, "Oral Comprehension": 4.0},
                    "work_context": {"Telephone": 4.8},
                }
            ]
        },
        headers=headers_coord,
    )
    assert r_onet.status_code == 201
    data_onet = r_onet.json()
    assert data_onet["importados"] == 1
    assert data_onet["puestos"][0]["estado"] == "borrador"
    assert data_onet["puestos"][0]["fuente"] == "O*NET"
