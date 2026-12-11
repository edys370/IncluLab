"""Tests TDD de operación, respaldo, Caddy y seed idempotente (Punto 3)."""

from __future__ import annotations

from pathlib import Path

from sqlmodel import Session, select

from app.core.security import verify_password
from app.models.caso import Caso
from app.models.entrevista import PreguntaBanco
from app.models.estacion import Escenario
from app.models.puesto import AjusteRazonable, Puesto
from app.models.usuario import Usuario
from seed import load_datos_minimos, load_usuarios_iniciales

REPO_ROOT = Path(__file__).resolve().parents[3]


def test_dockerfile_api_incluye_postgresql_client() -> None:
    """Valida que Dockerfile.api instale postgresql-client para pg_dump en backup-cron."""
    dockerfile = (REPO_ROOT / "Dockerfile.api").read_text(encoding="utf-8")
    assert "postgresql-client" in dockerfile


def test_caddyfile_proxifica_web_y_health() -> None:
    """Valida que Caddyfile haga reverse_proxy a web:80 y /health -> api:8000."""
    caddyfile = (REPO_ROOT / "Caddyfile").read_text(encoding="utf-8")
    assert "reverse_proxy /api/* api:8000" in caddyfile
    assert "reverse_proxy /health api:8000" in caddyfile
    assert "reverse_proxy web:80" in caddyfile


def test_usuarios_iniciales_tienen_hash_argon2_valido() -> None:
    """Valida que los usuarios semilla tengan hashes Argon2id verificables."""
    usuarios = load_usuarios_iniciales()
    assert len(usuarios) == 3
    for u in usuarios:
        assert verify_password("testpass123", u["password_hash"])


def test_datos_minimos_cumple_pilotaje_y_escenarios() -> None:
    """Valida que datos_minimos.json tenga >= 30 puestos (RF-29) y >= 3 escenarios activos."""
    datos = load_datos_minimos()
    assert len(datos["puestos"]) >= 30
    escenarios = datos["escenarios"]
    assert len(escenarios) >= 3
    campos_requeridos = {
        "nombre",
        "duracion_seg",
        "instrucciones",
        "mediciones",
        "reglas_seguridad",
        "version",
        "activo",
    }
    activos = [e for e in escenarios if e.get("activo") is True]
    assert len(activos) >= 3
    for escenario in escenarios:
        assert campos_requeridos.issubset(escenario.keys())


def test_seed_all_idempotente(session: Session) -> None:
    """Valida que seed_all inserte datos iniciales y sea idempotente al re-ejecutar."""
    from seed.__main__ import seed_all

    datos = load_datos_minimos()
    seed_all(session)
    seed_all(session)

    assert len(session.execute(select(Usuario)).scalars().all()) == 3
    assert len(session.execute(select(Caso)).scalars().all()) == len(datos["casos"])
    assert len(session.execute(select(PreguntaBanco)).scalars().all()) == len(
        datos["preguntas_banco"]
    )
    assert len(session.execute(select(Puesto)).scalars().all()) == len(datos["puestos"])
    assert len(session.execute(select(AjusteRazonable)).scalars().all()) == len(
        datos["ajustes_razonables"]
    )
    assert len(session.execute(select(Escenario)).scalars().all()) == len(
        datos["escenarios"]
    )
