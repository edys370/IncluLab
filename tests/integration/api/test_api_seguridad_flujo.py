"""Tests de integración API para 2FA aleatorio, especialistas, ayudas en tiempo real, lectura fácil y revocación."""

from app.models.perfil import PerfilFuncional


def test_api_admin_crear_usuario_2fa_uri_y_casos_especialistas(
    client, seeded_db, auth_headers
) -> None:
    headers_admin = auth_headers("admin")
    headers_coord = auth_headers("coordinador")

    # RF-01: crear dos usuarios con 2FA genera URIs distintos
    r1 = client.post(
        "/api/v1/admin/usuarios",
        json={
            "email": "totp1@inclulab.local",
            "password": "Password123!",
            "rol": "especialista",
            "two_factor": True,
        },
        headers=headers_admin,
    )
    assert r1.status_code == 201
    d1 = r1.json()
    assert d1.get("two_factor_uri", "").startswith("otpauth://totp/")

    r2 = client.post(
        "/api/v1/admin/usuarios",
        json={
            "email": "totp2@inclulab.local",
            "password": "Password123!",
            "rol": "especialista",
            "two_factor": True,
        },
        headers=headers_admin,
    )
    assert r2.status_code == 201
    d2 = r2.json()
    assert d2.get("two_factor_uri", "").startswith("otpauth://totp/")
    assert d1["two_factor_uri"] != d2["two_factor_uri"]
    assert "JBSWY3DPEHPK3PXP" not in d1["two_factor_uri"]

    # RF-05: coordinador puede listar especialistas activos desde /casos/especialistas
    r_esp = client.get("/api/v1/casos/especialistas", headers=headers_coord)
    assert r_esp.status_code == 200
    especialistas = r_esp.json()
    emails = {item["email"] for item in especialistas}
    assert "especialista@inclulab.local" in emails
    assert "totp1@inclulab.local" in emails
    assert "coordinador@inclulab.local" not in emails


def test_api_entrevistas_ayudas_pendientes_y_atender(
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
        json={"mensaje": "Ayuda con pregunta"},
        headers=headers_esp,
    )
    assert r_ayuda.status_code == 200
    alerta_id = r_ayuda.json()["alerta_id"]
    assert alerta_id is not None

    r_pend = client.get("/api/v1/entrevistas/ayudas-pendientes", headers=headers_esp)
    assert r_pend.status_code == 200
    pendientes = r_pend.json()
    assert any(a["alerta_id"] == alerta_id for a in pendientes)

    r_atender = client.post(
        f"/api/v1/entrevistas/ayudas/{alerta_id}/atender",
        headers=headers_esp,
    )
    assert r_atender.status_code == 200
    assert r_atender.json()["atendida"] is True

    r_pend2 = client.get("/api/v1/entrevistas/ayudas-pendientes", headers=headers_esp)
    assert r_pend2.status_code == 200
    assert all(a["alerta_id"] != alerta_id for a in r_pend2.json())


def test_api_informe_lectura_facil_y_pdf(
    client, session, seeded_db, auth_headers
) -> None:
    headers_esp = auth_headers("especialista")
    esp = seeded_db["especialista"]
    caso = seeded_db["caso"]

    perfil = PerfilFuncional(
        caso_id=caso.id,
        version=1,
        dimensiones={"atencion": 2},
        texto_borrador="Necesita instrucciones claras paso a paso.",
        aprobado_por=esp.id,
    )
    session.add(perfil)
    session.commit()

    r_inf = client.get(f"/api/v1/informes/{caso.id}", headers=headers_esp)
    assert r_inf.status_code == 200
    assert "Lectura Fácil" in (r_inf.json().get("contenido_lectura_facil_html") or "")

    r_gen = client.post(
        f"/api/v1/informes/{caso.id}/generar-pdf?formato=lectura_facil",
        headers=headers_esp,
    )
    assert r_gen.status_code == 200
    assert "lectura_facil" in r_gen.json()["pdf_path"]

    r_pdf = client.get(
        f"/api/v1/informes/{caso.id}/pdf?formato=lectura_facil",
        headers=headers_esp,
    )
    assert r_pdf.status_code == 200
    assert r_pdf.headers["content-type"].startswith("application/pdf")
    assert r_pdf.content.startswith(b"%PDF")
