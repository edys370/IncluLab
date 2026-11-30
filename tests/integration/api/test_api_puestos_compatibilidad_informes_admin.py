"""Tests de integración API para Puestos, Compatibilidad, Informes, Admin y Salud (RF-29..RF-44)."""


def test_puestos_ajustes_compatibilidad_e_informes(client, seeded_db, auth_headers) -> None:
    headers_esp = auth_headers("especialista")
    headers_coord = auth_headers("coordinador")

    caso_id = str(seeded_db["caso"].id)
    puesto_id = str(seeded_db["puesto"].id)

    # Preparar ficha y perfil para calcular compatibilidad
    r_ficha = client.put(
        f"/api/v1/fichas/{caso_id}",
        json={
            "datos": {"cif_codes": {"d450": 1, "atencion": 1}},
            "factores_entorno": [],
            "intereses": [],
        },
        headers=headers_esp,
    )
    assert r_ficha.status_code == 200

    r_perf = client.get(f"/api/v1/perfiles/{caso_id}", headers=headers_esp)
    assert r_perf.status_code == 200
    perfil_id = r_perf.json()["perfil_id"]

    r_aprob_perf = client.post(
        f"/api/v1/perfiles/{caso_id}/aprobar",
        json={"texto_editado": "Perfil validado para compatibilidad."},
        headers=headers_esp,
    )
    assert r_aprob_perf.status_code == 200

    # GET /api/v1/puestos y POST /api/v1/puestos
    r_puestos = client.get("/api/v1/puestos", headers=headers_esp)
    assert r_puestos.status_code == 200
    assert len(r_puestos.json()) >= 1

    r_crear_puesto = client.post(
        "/api/v1/puestos",
        json={
            "codigo": "P-NEW-01",
            "nombre": "Auxiliar de Archivo Digital",
            "demandas": {"atencion": 60, "movilidad": 30},
            "condiciones_entorno": {"ruido": "bajo"},
            "fuente": "Catálogo Interno",
        },
        headers=headers_coord,
    )
    assert r_crear_puesto.status_code == 201
    assert r_crear_puesto.json()["codigo"] == "P-NEW-01"

    # GET /api/v1/ajustes
    r_ajustes = client.get("/api/v1/ajustes", headers=headers_esp)
    assert r_ajustes.status_code == 200
    assert isinstance(r_ajustes.json(), list)

    # POST /api/v1/compatibilidad/calcular
    r_calc = client.post(
        "/api/v1/compatibilidad/calcular",
        json={"perfil_id": perfil_id, "puesto_id": puesto_id, "con_ajustes": True},
        headers=headers_esp,
    )
    assert r_calc.status_code == 200
    calc_data = r_calc.json()
    comp_id = calc_data["compatibilidad_id"]
    assert 0 <= calc_data["puntaje"] <= 100

    # GET /api/v1/compatibilidad/{caso_id}
    r_rank = client.get(f"/api/v1/compatibilidad/{caso_id}", headers=headers_esp)
    assert r_rank.status_code == 200
    assert len(r_rank.json()) >= 1

    # POST /api/v1/compatibilidad/{id}/descartar
    r_desc = client.post(
        f"/api/v1/compatibilidad/{comp_id}/descartar",
        json={"motivo": "Horario incompatible"},
        headers=headers_esp,
    )
    assert r_desc.status_code == 200
    assert r_desc.json()["guardado"] is True
    assert r_desc.json()["motivo"] == "Horario incompatible"

    # GET /api/v1/informes/{caso_id}, POST /generar-pdf, POST /aprobar
    r_inf = client.get(f"/api/v1/informes/{caso_id}", headers=headers_esp)
    assert r_inf.status_code == 200

    r_pdf = client.post(f"/api/v1/informes/{caso_id}/generar-pdf", headers=headers_esp)
    assert r_pdf.status_code == 200
    assert r_pdf.json()["pdf_path"].endswith(".pdf")

    r_aprob = client.post(
        f"/api/v1/informes/{caso_id}/aprobar",
        json={"observaciones": "Conforme"},
        headers=headers_esp,
    )
    assert r_aprob.status_code == 200
    assert r_aprob.json()["estado"] == "aprobado"


def test_admin_usuarios_auditoria_estadisticas_export_y_health(
    client, seeded_db, auth_headers
) -> None:
    headers_admin = auth_headers("admin")
    headers_coord = auth_headers("coordinador")

    # GET /api/v1/admin/usuarios
    r_users = client.get("/api/v1/admin/usuarios", headers=headers_admin)
    assert r_users.status_code == 200
    assert len(r_users.json()) >= 3

    # POST /api/v1/admin/usuarios
    r_create = client.post(
        "/api/v1/admin/usuarios",
        json={
            "email": "nuevo_esp@inclulab.local",
            "password": "Password123!",
            "rol": "especialista",
            "two_factor": False,
        },
        headers=headers_admin,
    )
    assert r_create.status_code == 201
    nuevo_id = r_create.json()["id"]
    assert r_create.json()["activo"] is True

    # PATCH /api/v1/admin/usuarios/{usuario_id}
    r_patch = client.patch(
        f"/api/v1/admin/usuarios/{nuevo_id}",
        json={"activo": False},
        headers=headers_admin,
    )
    assert r_patch.status_code == 200
    assert r_patch.json()["activo"] is False

    # GET /api/v1/admin/auditoria
    r_aud = client.get("/api/v1/admin/auditoria", headers=headers_admin)
    assert r_aud.status_code == 200
    assert len(r_aud.json()) >= 1

    # GET /api/v1/admin/estadisticas
    r_est = client.get("/api/v1/admin/estadisticas", headers=headers_coord)
    assert r_est.status_code == 200

    # GET /api/v1/admin/export.csv
    r_csv = client.get("/api/v1/admin/export.csv", headers=headers_admin)
    assert r_csv.status_code == 200
    assert "codigo_seudonimo" in r_csv.text

    # GET /openapi.json y GET /health
    r_openapi = client.get("/openapi.json")
    assert r_openapi.status_code == 200
    assert "paths" in r_openapi.json()

    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"
