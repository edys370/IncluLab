"""Tests de integración API para permisos por rol RNF-08."""


def test_rnf08_anonimo_retorna_401(client, seeded_db) -> None:
    caso = seeded_db["caso"]
    esp = seeded_db["especialista"]

    rutas_get = [
        "/api/v1/admin/usuarios",
        "/api/v1/admin/auditoria",
        "/api/v1/admin/export.csv",
        "/api/v1/casos",
    ]
    for ruta in rutas_get:
        assert client.get(ruta).status_code == 401

    assert (
        client.post("/api/v1/auth/2fa/verify", json={"token": "123456"}).status_code
        == 401
    )
    assert (
        client.post(
            f"/api/v1/casos/{caso.id}/reasignar",
            json={"nuevo_especialista_id": str(esp.id), "motivo": "test"},
        ).status_code
        == 401
    )


def test_rnf08_especialista_y_coordinador_bloqueados_en_admin_403(
    client, seeded_db, auth_headers
) -> None:
    esp = seeded_db["especialista"]
    for rol in ("especialista", "coordinador"):
        headers = auth_headers(rol)
        assert client.get("/api/v1/admin/usuarios", headers=headers).status_code == 403
        assert (
            client.post(
                "/api/v1/admin/usuarios",
                json={
                    "email": f"no.{rol}@inclulab.local",
                    "password": "Password123!",
                    "rol": "especialista",
                },
                headers=headers,
            ).status_code
            == 403
        )
        assert (
            client.patch(
                f"/api/v1/admin/usuarios/{esp.id}",
                json={"activo": False},
                headers=headers,
            ).status_code
            == 403
        )
        assert client.get("/api/v1/admin/auditoria", headers=headers).status_code == 403
        assert (
            client.get("/api/v1/admin/export.csv", headers=headers).status_code == 403
        )


def test_rnf08_especialista_bloqueado_en_2fa_y_reasignar_403(
    client, seeded_db, auth_headers
) -> None:
    caso = seeded_db["caso"]
    coordinador = seeded_db["coordinador"]
    headers_esp = auth_headers("especialista")

    r_2fa = client.post(
        "/api/v1/auth/2fa/verify",
        json={"token": "123456"},
        headers=headers_esp,
    )
    assert r_2fa.status_code == 403

    r_reasignar = client.post(
        f"/api/v1/casos/{caso.id}/reasignar",
        json={"nuevo_especialista_id": str(coordinador.id), "motivo": "cambio"},
        headers=headers_esp,
    )
    assert r_reasignar.status_code == 403


def test_rnf08_admin_permitido_en_admin_200(client, seeded_db, auth_headers) -> None:
    headers_admin = auth_headers("admin")

    r_users = client.get("/api/v1/admin/usuarios", headers=headers_admin)
    assert r_users.status_code == 200
    assert isinstance(r_users.json(), list)
    assert len(r_users.json()) >= 3

    r_aud = client.get("/api/v1/admin/auditoria", headers=headers_admin)
    assert r_aud.status_code == 200
    assert isinstance(r_aud.json(), list)

    r_csv = client.get("/api/v1/admin/export.csv", headers=headers_admin)
    assert r_csv.status_code == 200
    assert "codigo_seudonimo,estado,actualizado_en" in r_csv.text
