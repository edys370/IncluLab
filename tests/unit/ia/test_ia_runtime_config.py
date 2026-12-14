"""Tests de configuración de dependencias y modelos de IA, voz y PDF en runtime."""

from __future__ import annotations

import os
import tomllib
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]


def test_pyproject_declara_dependencias_ia_y_pdf() -> None:
    """Valida que pyproject.toml declare faster-whisper, piper-tts y weasyprint en extra ia."""
    pyproject_data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    optional_deps = pyproject_data.get("project", {}).get("optional-dependencies", {})
    ia_deps = optional_deps.get("ia", [])
    joined = "\n".join(ia_deps)

    assert "faster-whisper" in joined
    assert "weasyprint" in joined
    assert "piper-tts" in joined


def test_dockerfile_api_instala_ia_y_librerias_sistema() -> None:
    """Valida que Dockerfile.api instale librerías de sistema (PDF/audio) y el extra [ia]."""
    dockerfile = (REPO_ROOT / "Dockerfile.api").read_text(encoding="utf-8")

    for pkg in ("ffmpeg", "libpango-1.0-0", "libpangoft2-1.0-0", "libharfbuzz0b", "shared-mime-info"):
        assert pkg in dockerfile, f"Falta paquete de sistema '{pkg}' en Dockerfile.api"

    assert ".[ia]" in dockerfile


def test_ollama_entrypoint_existe_y_descarga_modelo() -> None:
    """Valida que scripts/ollama-entrypoint.sh exista, sea ejecutable y descargue OLLAMA_MODEL."""
    script_path = REPO_ROOT / "scripts/ollama-entrypoint.sh"
    assert script_path.is_file(), "Falta scripts/ollama-entrypoint.sh"
    assert os.access(script_path, os.X_OK), "scripts/ollama-entrypoint.sh debe ser ejecutable"

    content = script_path.read_text(encoding="utf-8")
    assert "ollama serve" in content
    assert "ollama pull" in content
    assert "OLLAMA_MODEL" in content


def test_compose_ollama_usa_entrypoint_sin_romper_servicios() -> None:
    """Valida que docker-compose.yml mantenga los 6 servicios base y configure ollama con entrypoint."""
    compose = yaml.safe_load((REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    services = compose.get("services", {})
    base_services = {"postgres", "api", "web", "ollama", "caddy", "backup-cron"}
    assert base_services.issubset(set(services.keys()))
    extra_services = set(services.keys()) - base_services
    for extra in extra_services:
        assert services[extra].get("profiles"), f"Servicio extra '{extra}' debe estar bajo profiles"

    ollama = services["ollama"]
    volumes = ollama.get("volumes") or []
    env = ollama.get("environment") or {}

    assert any("ollama-entrypoint.sh" in str(v) for v in volumes)
    assert "entrypoint" in ollama
    assert "OLLAMA_MODEL" in env
