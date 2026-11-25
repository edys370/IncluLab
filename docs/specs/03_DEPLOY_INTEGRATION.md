# 03_DEPLOY_INTEGRATION.md

Especificación atómica e independiente: Tests TDD y Docker Compose / Despliegue para **Edisson Morocho (Backend)**.

Propietario: Agente T4 (Tests TDD y Docker Compose).
No debe tocar: código de aplicación bajo `app/`, modelos de BD (`app/models/*`), schemas de API (`app/schemas/*`), tests de modelos/migraciones de T2, tests de servicios/API de T3.

## 1. Propósito

Definir la infraestructura de tests compartida, tests end-to-end, despliegue Docker Compose, CI/CD, scripts de respaldo y manual de operación para Edisson Morocho, sin archivos compartidos en conflicto con T2 o T3.

Trazable a RNF-15, 16, 17, 18 y a todas las RF de Edisson que requieren verificación de despliegue.

## 2. Archivos exactos a crear/modificar

### 2.1 Estructura de carpetas (T4)

```
tests/
  conftest.py              # fixtures congeladas COMPARTIDAS (T4 las define, T2/T3 solo consumen)
  e2e/
    __init__.py
    test_deploy.py         # docker compose up, smoke test endpoints, docker compose down
    test_backup_restore.py # backup, checksum, restore, RF-41 auditoría inmutable
docker-compose.yml
Dockerfile.api
Dockerfile.web
Dockerfile.jetson
Caddyfile
scripts/
  backup.sh                # pg_dump + gpg encrypt + retención 7 días
.github/
  workflows/
    ci.yml                 # lint, test, coverage ≥70%, build multi-arch
docs/
  operacion/
    manual_instalacion.md  # comandos un comando (RNF-18)
```

### 2.2 Contrato de fixtures congeladas (`tests/conftest.py`)

T4 define y **congela** los siguientes fixtures. T2 y T3 deben usar estos nombres exactamente; no pueden redefinirlos en `tests/conftest.py`. Si necesitan fixtures adicionales, crean `conftest.py` local en su subdirectorio (`tests/unit/models/conftest.py`, `tests/integration/api/conftest.py`).

```python
# tests/conftest.py (propiedad T4)
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

@pytest.fixture(scope="session")
def engine():
    """Motor de base de datos para tests (SQLite en memoria o Postgres test)."""
    ...

@pytest.fixture(scope="function")
def session(engine):
    """Sesión transaccional por test; rollback al final."""
    ...

@pytest.fixture(scope="function")
def client(session):
    """TestClient FastAPI con dependency override de get_db."""
    ...

@pytest.fixture
def auth_headers():
    """Factory: auth_headers(rol) -> headers con token simulado por rol."""
    ...

@pytest.fixture
def seeded_db(session):
    """Base con seed: 3 usuarios (especialista, coordinador, admin 2FA) y datos mínimos."""
    ...
```

### 2.3 Archivos NO propiedad de T4 (exclusión)

- `app/*` (T2 y T3)
- `tests/unit/models/*`, `tests/integration/migrations/*` (T2)
- `tests/unit/services/*`, `tests/integration/api/*` (T3)

## 3. Configuración Docker Compose (solo parte Edisson)

### 3.1 `docker-compose.yml`

Services: `caddy`, `api`, `web`, `postgres`, `ollama`, `backup-cron`.

```yaml
services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: inclulab
      POSTGRES_USER: inclulab
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U inclulab -d inclulab"]
      interval: 10s
      timeout: 5s
      retries: 5

  api:
    build:
      context: .
      dockerfile: Dockerfile.api
    depends_on:
      postgres:
        condition: service_healthy
      ollama:
        condition: service_started
    environment:
      DATABASE_URL: postgresql+psycopg://inclulab:${DB_PASSWORD}@postgres:5432/inclulab
      OLLAMA_BASE_URL: http://ollama:11434
      SECRET_KEY_FILE: /run/secrets/app_secret
    volumes:
      - ./app:/app
      - ./seed:/seed
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 15s
      timeout: 5s
      retries: 3

  web:
    build:
      context: .
      dockerfile: Dockerfile.web
    ports:
      - "80:80"

  ollama:
    image: ollama/ollama:latest
    volumes:
      - ollama_models:/root/.ollama/models
    environment:
      OLLAMA_HOST: 0.0.0.0:11434
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

  caddy:
    image: caddy:2-alpine
    ports:
      - "443:443"
      - "80:80"
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile
      - caddy_data:/data
      - caddy_config:/config
    depends_on:
      - api
      - web

  backup-cron:
    build:
      context: .
      dockerfile: Dockerfile.api
    entrypoint: ["sh", "-c", "while true; do /app/scripts/backup.sh; sleep 86400; done"]
    environment:
      DATABASE_URL: postgresql+psycopg://inclulab:${DB_PASSWORD}@postgres:5432/inclulab
      GPG_PASSPHRASE_FILE: /run/secrets/gpg_passphrase
    volumes:
      - ./backup:/backup
      - ./scripts:/scripts
    depends_on:
      - postgres

volumes:
  postgres_data:
  ollama_models:
  caddy_data:
  caddy_config:
```

Notas multi-arch: `Dockerfile.api` y `Dockerfile.web` definidos para `amd64` (servidor). `Dockerfile.jetson` definido para `arm64` (Jetson Orin Nano) pero sin construir en CI de este repo.

### 3.2 `Dockerfile.api` (python:3.12-slim)

- Instala `uv` y dependencias del `pyproject.toml`.
- Copia `app/`, `seed/`, `scripts/`, `alembic/`.
- Ejecuta `alembic upgrade head` en entrypoint.
- Healthcheck: `curl -f http://localhost:8000/health`.
- Puerto expuesto: 8000.

### 3.3 `Dockerfile.web` (node/vite)

- Build de React + TypeScript + Vite.
- Sirve archivos estáticos.
- Healthcheck en puerto 80.

### 3.4 `Dockerfile.jetson` (arm64)

- Base arm64 con Python + MediaPipe + OpenCV + faster-whisper CPU fallback.
- Copia `app/agente_estacion/`.
- Entry point: agente de estación Jetson.

### 3.5 `Caddyfile` (HTTPS automático local)

```
{
    email admin@inclulab.local
}

inclulab.local {
    root * /usr/share/caddy
    file_server

    reverse_proxy /api/* api:8000
    reverse_proxy /websocket/* jetson:8765

    header {
        Strict-Transport-Security "max-age=31536000; includeSubDomains"
        X-Content-Type-Options "nosniff"
        X-Frame-Options "DENY"
    }
}
```

### 3.6 `scripts/backup.sh` (RNF-16)

```bash
#!/bin/sh
# backup.sh: pg_dump diario + cifrado GPG + retención 7 días
set -e
BACKUP_DIR="/backup"
DATE=$(date +%Y%m%d_%H%M%S)
DUMP_FILE="${BACKUP_DIR}/inclulab_${DATE}.dump"
ENC_FILE="${DUMP_FILE}.gpg"

pg_dump -Fc -Z9 -h postgres -U inclulab -d inclulab -f "${DUMP_FILE}"
gpg --symmetric --batch --passphrase-file "${GPG_PASSPHRASE_FILE}" "${DUMP_FILE}"
rm -f "${DUMP_FILE}"

# Retención: eliminar archivos con más de 7 días
find "${BACKUP_DIR}" -name "*.gpg" -mtime +7 -delete
echo "Backup completado: ${ENC_FILE} $(date -Iseconds)" >> "${BACKUP_DIR}/backup.log"
```

## 4. CI/CD (`.github/workflows/ci.yml`)

Jobs:

1. **lint**: `ruff check --fix .` en todo el repositorio.
2. **test**: `pytest` con reporte de cobertura `--cov=app --cov-report=term-missing --cov-report=html`; fallar si cobertura < 70% (RNF-17). Artefacto: `coverage/index.html`.
3. **build**: `docker compose build` para `api` y `web`; etiquetar `amd64 latest`.

Se ejecuta en `push` y `pull_request` a `main`.

## 5. Casos de prueba TDD e2e (T4)

Deben **fallar primero** (RED), luego implementar infraestructura para que **pasen** (GREEN).

### 5.1 `tests/e2e/test_deploy.py`

| Test | Qué valida |
|------|------------|
| `test_compose_up_build` | `docker compose up -d --build` levanta todos los servicios; healthchecks OK (caddy, api, postgres, ollama) |
| `test_smoke_endpoints` | curl endpoints críticos tras compose up: login, casos, fichas, perfil, compatibilidad; códigos 200/201 esperados |
| `test_compose_down` | `docker compose down` limpia contenedores, volumes y redes sin errores |

### 5.2 `tests/e2e/test_backup_restore.py`

| Test | Qué valida |
|------|------------|
| `test_backup_ejecuta` | `scripts/backup.sh` ejecuta sin errores; archivo `.dump.gpg` existe |
| `test_backup_checksum` | verificar SHA256 del archivo de backup antes y después de cifrado |
| `test_restore_preserva_auditoria` | restaurar backup a nueva instancia `docker compose up`; verificar tabla `auditoria` inmutable preservada (RF-41) |

## 6. Manual de operación (RNF-18)

Archivo `docs/operacion/manual_instalacion.md` con comandos:

- `docker compose up -d --build` — instalación completa con un comando.
- `docker compose down` — parada y limpieza.
- `scripts/backup.sh` — respaldo manual bajo demanda.
- Restauración: descomprimir `.gpg`, `pg_restore` en nueva instancia Postgres.
- Verificación de salud: `curl https://inclulab.local/health` y `curl https://inclulab.local/api/health`.

## 7. Criterios de aceptación trazables (T4)

Todos deben cumplirse al finalizar:

- [ ] `docker compose up -d --build` levanta todos los services con healthchecks OK.
- [ ] `pytest tests/ -v` pasa con cobertura ≥70% global (RNF-17).
- [ ] `scripts/backup.sh` ejecuta sin errores; archivo `.dump.gpg` existe y es restaurable.
- [ ] `docker compose down` limpia volumes y redes sin residuos.
- [ ] Backup restore preserva tabla `auditoria` inmutable (RF-41).
- [ ] CI workflow GitHub Actions: lint + test + build pasa en pull request.
- [ ] Instalación con un comando documentada y probada por tercero (RNF-18).
- [ ] Tests e2e pasan en verde (`pytest tests/e2e -v`).

## 8. Criterios de definición de terminado (DoD T4)

- [ ] Todos los tests e2e y de despliegue pasan en verde.
- [ ] `tests/conftest.py` con fixtures congeladas definido y consumido por T2/T3 sin conflictos.
- [ ] `docker-compose.yml`, `Dockerfile*`, `Caddyfile`, `.github/workflows/ci.yml`, `scripts/backup.sh` creados.
- [ ] No hay archivos compartidos en conflicto con T2 o T3 (ver matriz en `00_ARCHITECTURE_EDISSON.md`).
