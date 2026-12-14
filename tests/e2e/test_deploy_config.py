"""Tests de configuración de despliegue sin requerir Docker."""

from __future__ import annotations

import os
import re
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_compose() -> dict:
    """Carga y parsea docker-compose.yml desde la raíz del worktree."""
    compose_path = REPO_ROOT / "docker-compose.yml"
    assert compose_path.is_file(), f"No existe {compose_path}"
    with compose_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    assert isinstance(data, dict)
    return data


def _extract_host_port(port_spec: str | int | dict) -> str | None:
    """Extrae el puerto de host de una entrada de `ports` en Compose."""
    if isinstance(port_spec, dict):
        published = port_spec.get("published")
        return str(published) if published is not None else None
    raw = str(port_spec).split("/", maxsplit=1)[0]
    raw = re.sub(r"\$\{[^:}]+:-([^}]+)\}", r"\1", raw)
    parts = raw.split(":")
    if len(parts) == 2:
        return parts[0]
    if len(parts) >= 3:
        return parts[-2]
    return None


def test_compose_has_six_required_services() -> None:
    """Valida que docker-compose.yml defina los 6 servicios base requeridos."""
    compose = _load_compose()
    services = compose.get("services", {})
    expected = {"postgres", "api", "web", "ollama", "caddy", "backup-cron"}
    assert expected.issubset(set(services.keys()))


def test_compose_no_duplicate_host_ports() -> None:
    """Valida que ningún puerto de host esté duplicado entre servicios."""
    compose = _load_compose()
    services = compose.get("services", {})
    seen_ports: dict[str, str] = {}

    for service_name, service_cfg in services.items():
        for port_spec in service_cfg.get("ports", []) or []:
            host_port = _extract_host_port(port_spec)
            if host_port is None:
                continue
            assert host_port not in seen_ports, (
                f"Puerto de host {host_port} duplicado entre "
                f"{seen_ports[host_port]} y {service_name}"
            )
            seen_ports[host_port] = service_name


def test_web_uses_expose_without_colliding_with_caddy() -> None:
    """Valida que el servicio web use expose y no publique el puerto 80."""
    compose = _load_compose()
    services = compose.get("services", {})
    web = services["web"]
    caddy = services["caddy"]

    web_host_ports = {
        _extract_host_port(p) for p in (web.get("ports") or [])
    }
    caddy_host_ports = {
        _extract_host_port(p) for p in (caddy.get("ports") or [])
    }

    assert "18080" in caddy_host_ports
    assert "80" not in web_host_ports
    assert "18080" not in web_host_ports
    assert "80" in [str(p) for p in (web.get("expose") or [])]


def test_api_mounts_app_and_seed_without_hiding_workdir() -> None:
    """Valida que api monte ./app:/app/app y ./seed:/app/seed."""
    compose = _load_compose()
    api = compose["services"]["api"]
    volumes = api.get("volumes", [])

    assert "./app:/app/app" in volumes
    assert "./seed:/app/seed" in volumes


def test_required_deploy_files_and_executable_backup_script_exist() -> None:
    """Valida la existencia de artefactos de despliegue y permisos de backup.sh."""
    required_files = [
        "Dockerfile.api",
        "Dockerfile.web",
        "Dockerfile.jetson",
        "Caddyfile",
        "scripts/backup.sh",
        ".github/workflows/ci.yml",
        "docs/operacion/manual_instalacion.md",
    ]
    for rel_path in required_files:
        target = REPO_ROOT / rel_path
        assert target.is_file(), f"Falta archivo requerido: {rel_path}"

    backup_script = REPO_ROOT / "scripts/backup.sh"
    assert os.access(backup_script, os.X_OK), "scripts/backup.sh debe ser ejecutable"


def test_conftest_defines_five_frozen_fixtures() -> None:
    """Valida que tests/conftest.py defina las 5 fixtures congeladas."""
    conftest_path = REPO_ROOT / "tests/conftest.py"
    assert conftest_path.is_file()
    content = conftest_path.read_text(encoding="utf-8")

    frozen_fixtures = ("engine", "session", "client", "auth_headers", "seeded_db")
    for fixture_name in frozen_fixtures:
        assert f"def {fixture_name}(" in content, (
            f"Falta fixture congelada '{fixture_name}' en tests/conftest.py"
        )


def test_dockerfile_api_copies_alembic_ini() -> None:
    """Valida que Dockerfile.api copie alembic.ini antes de alembic/."""
    dockerfile = (REPO_ROOT / "Dockerfile.api").read_text(encoding="utf-8")
    assert "COPY alembic.ini" in dockerfile
    assert dockerfile.index("COPY alembic.ini") < dockerfile.index("COPY alembic/")


def test_compose_defines_and_mounts_secrets() -> None:
    """Valida que docker-compose.yml defina secrets y los monte en los servicios."""
    compose = _load_compose()
    top_secrets = compose.get("secrets", {})
    expected_secrets = {"db_password", "app_secret", "gpg_passphrase"}
    assert expected_secrets.issubset(set(top_secrets.keys()))

    services = compose["services"]
    assert "db_password" in (services["postgres"].get("secrets") or [])
    assert "app_secret" in (services["api"].get("secrets") or [])
    assert "gpg_passphrase" in (services["backup-cron"].get("secrets") or [])


def test_compose_api_exposes_8000() -> None:
    """Valida que el servicio api publique el puerto 8000:8000 y web/front use 3000:80."""
    compose = _load_compose()
    api_ports = [str(p) for p in (compose["services"]["api"].get("ports") or [])]
    assert "8000:8000" in api_ports

    web_compose = yaml.safe_load((REPO_ROOT / "web/docker-compose.yml").read_text(encoding="utf-8"))
    front_ports = [str(p) for p in (web_compose["services"]["front"].get("ports") or [])]
    assert "3000:80" in front_ports

    nginx_conf = (REPO_ROOT / "web/nginx.conf").read_text(encoding="utf-8")
    assert "host.docker.internal:8000" in nginx_conf


def test_compose_ollama_has_no_mandatory_nvidia_driver() -> None:
    """Valida que ollama no exija driver: nvidia para poder arrancar sin GPU."""
    compose = _load_compose()
    ollama = compose["services"]["ollama"]
    devices = (
        ollama.get("deploy", {})
        .get("resources", {})
        .get("reservations", {})
        .get("devices", [])
    )
    drivers = [d.get("driver") for d in devices if isinstance(d, dict)]
    assert "nvidia" not in drivers


def test_gitignore_excludes_secrets_and_backup() -> None:
    """Valida que .gitignore excluya secrets/ y backup/."""
    gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
    lines = {line.strip() for line in gitignore.splitlines()}
    assert "secrets/" in lines
    assert "backup/" in lines


def test_ci_build_matrix_y_dockerfiles_explicitos() -> None:
    """Valida que el job build en ci.yml use matrix con Dockerfile.api/web y load válido."""
    ci_path = REPO_ROOT / ".github/workflows/ci.yml"
    assert ci_path.is_file(), f"No existe {ci_path}"
    with ci_path.open("r", encoding="utf-8") as fh:
        ci_data = yaml.safe_load(fh)
    assert isinstance(ci_data, dict)

    build_job = ci_data["jobs"]["build"]
    steps = build_job.get("steps", [])
    build_steps = [
        step
        for step in steps
        if isinstance(step, dict)
        and str(step.get("uses", "")).startswith("docker/build-push-action")
    ]
    assert build_steps, "El job build debe incluir al menos un paso docker/build-push-action"

    for step in build_steps:
        with_cfg = step.get("with", {}) or {}
        assert with_cfg.get("context") == ".", (
            "Todo paso docker/build-push-action debe definir context: ."
        )
        platforms = str(with_cfg.get("platforms", ""))
        load_enabled = with_cfg.get("load") is True or str(with_cfg.get("load")).lower() == "true"
        assert not (load_enabled and "," in platforms), (
            "docker/build-push-action no puede combinar load: true con múltiples plataformas"
        )

    matrix_include = (
        build_job.get("strategy", {}).get("matrix", {}).get("include", []) or []
    )
    if matrix_include:
        dockerfiles = {
            entry.get("dockerfile") for entry in matrix_include if isinstance(entry, dict)
        }
        assert {"Dockerfile.api", "Dockerfile.web"}.issubset(dockerfiles)
        assert any(
            str((step.get("with", {}) or {}).get("file", "")) == "${{ matrix.dockerfile }}"
            for step in build_steps
        )
    else:
        files = {
            (step.get("with", {}) or {}).get("file") for step in build_steps
        }
        assert {"Dockerfile.api", "Dockerfile.web"}.issubset(files)


def test_dockerfile_web_compila_frontend_react() -> None:
    """Valida que Dockerfile.web compile web/ con Node y sirva la SPA sin placeholder."""
    dockerfile = (REPO_ROOT / "Dockerfile.web").read_text(encoding="utf-8")
    assert "web/package.json" in dockerfile
    assert "npm run build" in dockerfile
    assert "/usr/share/nginx/html" in dockerfile
    assert "Placeholder" not in dockerfile


def test_caddyfile_incluye_proxy_websocket_y_api_health() -> None:
    """Valida que Caddyfile proxifique /websocket/* a jetson:8765 y /api/* + /health a api:8000."""
    caddyfile = (REPO_ROOT / "Caddyfile").read_text(encoding="utf-8")
    assert caddyfile.count("reverse_proxy /websocket/* jetson:8765") >= 2
    assert caddyfile.count("reverse_proxy /api/* api:8000") >= 2
    assert caddyfile.count("reverse_proxy /health api:8000") >= 2


def test_compose_incluye_servicio_jetson_en_perfil() -> None:
    """Valida que docker-compose.yml defina el servicio jetson bajo profiles: ['jetson']."""
    compose = _load_compose()
    services = compose.get("services", {})
    assert "jetson" in services, "Falta el servicio 'jetson' en docker-compose.yml"
    jetson = services["jetson"]
    assert jetson.get("profiles") == ["jetson"]
    build_cfg = jetson.get("build", {})
    assert build_cfg.get("context") == "."
    assert build_cfg.get("dockerfile") == "Dockerfile.jetson"
    jetson_env = jetson.get("environment", {})
    assert jetson_env.get("API_BASE_URL") == "http://api:8000"
    assert str(jetson_env.get("JETSON_PORT")) == "8765"
    assert "inclulab_net" in (jetson.get("networks") or [])


def test_backup_cron_programa_purga_worker() -> None:
    """Valida que backup-cron ejecute también purga_worker con PURGA_DIAS_GRACIA."""
    compose = yaml.safe_load((REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    backup_cron = compose["services"]["backup-cron"]
    entrypoint = " ".join(backup_cron.get("entrypoint") or [])
    assert "app.workers.purga_worker" in entrypoint
    assert "PURGA_DIAS_GRACIA" in (backup_cron.get("environment") or {})


def test_dockerfile_api_alinea_postgresql_client_15() -> None:
    """Valida que Dockerfile.api instale postgresql-client-15 para coincidir con postgres:15-alpine."""
    dockerfile = (REPO_ROOT / "Dockerfile.api").read_text(encoding="utf-8")
    assert "postgresql-client-15" in dockerfile


def test_makefile_incluye_comandos_operativos() -> None:
    """Valida que Makefile incluya lint, migrate, purga, up-jetson y test-e2e."""
    makefile = (REPO_ROOT / "Makefile").read_text(encoding="utf-8")
    for target in ("lint:", "migrate:", "purga:", "up-jetson:", "test-e2e:"):
        assert target in makefile, f"Falta target {target} en Makefile"


def test_dockerfile_api_preload_whisper_sin_silenciar_errores() -> None:
    """Valida que Dockerfile.api soporte ARG PRELOAD_WHISPER=1 sin usar '|| true'."""
    dockerfile = (REPO_ROOT / "Dockerfile.api").read_text(encoding="utf-8")
    assert "ARG PRELOAD_WHISPER=1" in dockerfile
    assert "preload_whisper.py || true" not in dockerfile
    assert 'if [ "$PRELOAD_WHISPER" = "1" ]; then PYTHONPATH=/app python scripts/preload_whisper.py; fi' in (
        dockerfile
    )


def test_manual_instalacion_health_purga_y_perfil_jetson() -> None:
    """Valida que manual_instalacion.md use /health y documente purga_worker y --profile jetson."""
    manual = (REPO_ROOT / "docs/operacion/manual_instalacion.md").read_text(encoding="utf-8")
    assert "/api/health" not in manual
    assert "curl https://inclulab.local/health" in manual
    assert "python -m app.workers.purga_worker" in manual
    assert "--profile jetson" in manual

