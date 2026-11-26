"""Tests de integración API para Auth, 2FA, Casos y Consentimiento (RF-01..RF-05)."""

from app.core.security import generate_totp


def test_login_bloqueo_y_2fa(client, seeded_db) -> None:
    # Login exitoso
    resp = client.post(
        "/api/v1/auth/login",
        json={
            "email": "especialista@inclulab.local",
            "password": "testpass123",
            "rol": "especialista",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["token_type"] == "bearer"
    token = data["access_token"]

    # 2FA admin exitoso y fallido
    admin = seeded_db["admin"]
    admin_login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "admin@inclulab.local",
            "password": "testpass123",
            "rol": "admin",
        },
    )
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["access_token"]
    totp_code = generate_totp(admin.two_factor_secret)

    r_2fa_ok = client.post(
        "/api/v1/auth/2fa/verify",
        json={"token": totp_code},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert r_2fa_ok.status_code == 200
    assert r_2fa_ok.json()["valido"] is True

    r_2fa_bad = client.post(
        "/api/v1/auth/2fa/verify",
        json={"token": "000000"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert r_2fa_bad.status_code == 403

    # Bloqueo tras 5 intentos fallidos (429)
    for _ in range(4):
        r_fail = client.post(
            "/api/v1/auth/login",
            json={"email": "coordinador@inclulab.local", "password": "wrong"},
        )
        assert r_fail.status_code == 401
    r_locked = client.post(
        "/api/v1/auth/login",
        json={"email": "coordinador@inclulab.local", "password": "wrong"},
    )
    assert r_locked.status_code == 429
    assert r_locked.json()["error"] == "cuenta_bloqueada"

    # Logout revoca sesión
    r_logout = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r_logout.status_code == 204


def test_casos_maquina_estados_y_consentimiento(client, seeded_db, auth_headers) -> None:
    headers_esp = auth_headers("especialista")
    headers_coord = auth_headers("coordinador")

    # Crear caso seudonimizado
    r_create = client.post(
        "/api/v1/casos",
        json={"nombre_completo": "Juan Pérez", "documento": "0102030405"},
        headers=headers_esp,
    )
    assert r_create.status_code == 201
    caso_id = r_create.json()["id"]
    assert r_create.json()["estado"] == "Registrado"

    # Transición inválida -> 409
    r_bad = client.patch(
        f"/api/v1/casos/{caso_id}/estado",
        json={"estado_destino": "Entrega", "motivo": "salto inválido"},
        headers=headers_esp,
    )
    assert r_bad.status_code == 409

    # Registrar consentimiento -> pasa a Con consentimiento
    r_cons = client.post(
        f"/api/v1/casos/{caso_id}/consentimiento",
        json={
            "version": "1.0",
            "alcance": {"texto": True, "audio": True, "video_lsec": False, "lectura_facil": True},
            "aceptado_por": "persona",
        },
        headers=headers_esp,
    )
    assert r_cons.status_code == 201

    # Consentimiento duplicado -> 409
    r_cons_dup = client.post(
        f"/api/v1/casos/{caso_id}/consentimiento",
        json={
            "version": "1.0",
            "alcance": {"texto": True},
            "aceptado_por": "persona",
        },
        headers=headers_esp,
    )
    assert r_cons_dup.status_code == 409

    # Transición válida -> En evaluación
    r_ok = client.patch(
        f"/api/v1/casos/{caso_id}/estado",
        json={"estado_destino": "En evaluación", "motivo": "inicio"},
        headers=headers_esp,
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["estado_destino"] == "En evaluación"

    # Reasignar caso (solo coordinador/admin)
    nuevo_esp_id = str(seeded_db["especialista"].id)
    r_reasig_forbidden = client.post(
        f"/api/v1/casos/{caso_id}/reasignar",
        json={"nuevo_especialista_id": nuevo_esp_id, "motivo": "carga"},
        headers=headers_esp,
    )
    assert r_reasig_forbidden.status_code == 403

    r_reasig = client.post(
        f"/api/v1/casos/{caso_id}/reasignar",
        json={"nuevo_especialista_id": nuevo_esp_id, "motivo": "carga"},
        headers=headers_coord,
    )
    assert r_reasig.status_code == 200

    # Revocar consentimiento -> estado Revocado
    r_rev = client.post(
        f"/api/v1/casos/{caso_id}/consentimiento/revocar",
        headers=headers_esp,
    )
    assert r_rev.status_code == 200
    assert r_rev.json()["estado"] == "Revocado"
