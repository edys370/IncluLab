"""Tests TDD de descarga de PDF de informe y listado de escenarios para frontend (M4, M8)."""

from __future__ import annotations

from app.models.perfil import PerfilFuncional


def test_listar_escenarios_endpoint_ok(client, auth_headers, seeded_db) -> None:
    """GET /api/v1/estaciones/escenarios retorna el catálogo de escenarios activos."""
    resp = client.get(
        "/api/v1/estaciones/escenarios",
        headers=auth_headers("especialista"),
    )
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) >= 1
    assert items[0]["nombre"] == "Archivado documentos"
    assert "escenario_id" in items[0]
    assert "duracion_seg" in items[0]
    assert "instrucciones" in items[0]


def test_descargar_pdf_informe_ok_y_404(client, auth_headers, seeded_db, session) -> None:
    """GET /api/v1/informes/{caso_id}/pdf retorna 404 sin PDF y 200 application/pdf tras generarlo."""
    caso = seeded_db["caso"]
    especialista = seeded_db["especialista"]

    # Crear perfil aprobado mínimo para habilitar generación de informe
    perfil = PerfilFuncional(
        caso_id=caso.id,
        version=1,
        dimensiones={"atencion": {"valor": 80}},
        texto_borrador="Borrador de perfil.",
        aprobado=True,
        aprobado_por=especialista.id,
    )
    session.add(perfil)
    session.commit()

    sin_pdf = client.get(
        f"/api/v1/informes/{caso.id}/pdf",
        headers=auth_headers("especialista"),
    )
    assert sin_pdf.status_code == 404

    gen = client.post(
        f"/api/v1/informes/{caso.id}/generar-pdf",
        headers=auth_headers("especialista"),
    )
    assert gen.status_code == 200

    ok = client.get(
        f"/api/v1/informes/{caso.id}/pdf",
        headers=auth_headers("especialista"),
    )
    assert ok.status_code == 200
    assert ok.headers["content-type"].startswith("application/pdf")
    assert ok.content.startswith(b"%PDF")

    anon = client.get(f"/api/v1/informes/{caso.id}/pdf")
    assert anon.status_code == 401
