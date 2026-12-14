# INCLULAB-AI

Plataforma web de red local para especialistas de **INCLULAB**, orientada a la evaluación funcional-ocupacional de personas con discapacidad y a la determinación de compatibilidad laboral con ajustes razonables apoyada por inteligencia artificial local.

> **Principio rector:** *"La IA propone; el especialista revisa y decide."*  
> Todo el procesamiento (LLM, transcripción de voz y síntesis de audio) se ejecuta en infraestructura local sin enviar datos personales, audio ni video a servicios externos (cumplimiento LOPDP).

---

## Flujo funcional (8 pasos)

1. **Registro de caso y consentimiento:** Creación del caso con código seudónimo y registro/revocación de consentimiento informado.
2. **Ficha funcional (CIF):** Registro versionado de capacidades, factores del entorno e intereses laborales, con búsqueda de códigos CIF.
3. **Configuración de apoyos:** Selección de modalidad de apoyo (voz, texto, lectura fácil, subtítulos).
4. **Entrevista adaptativa asistida por IA:** Sesión conversacional por turnos con pausa, reanudación, solicitud de ayuda y transcripción.
5. **Estaciones prácticas (Jetson):** Ejecución de escenarios físicos con cámara/micrófono (MediaPipe + OpenCV), registro de estación, *heartbeat*, mediciones y parada de emergencia.
6. **Perfil funcional-ocupacional:** Consolidación versionada del perfil y aprobación explícita por el especialista.
7. **Compatibilidad laboral y ajustes razonables:** Cálculo de compatibilidad contra puestos registrados y recomendación de ajustes razonables (con opción de descarte).
8. **Informe accesible:** Generación HTML/PDF y aprobación final del informe del caso.

---

## Estructura del proyecto

```text
IncluLab/
├── app/                      # Backend FastAPI
│   ├── main.py               # Inicialización FastAPI, handler InclulabError, GET /health
│   ├── agente_estacion/      # Lógica de estación práctica (escenario, heartbeat, mediciones, parada, registro)
│   ├── api/v1/               # Router principal (/api/v1) y endpoints por dominio
│   ├── core/                 # Configuración, dependencias, errores y seguridad (Argon2 + JWT + TOTP)
│   ├── db/                   # Engine SQLModel, session factory y get_db
│   ├── ia/                   # Clientes locales (Ollama, Whisper, Piper), prompts y evaluaciones
│   ├── models/               # Modelos SQLModel y enums
│   ├── repositories/         # Repositorios de acceso a datos (casos, perfiles)
│   ├── schemas/              # Esquemas Pydantic de entrada/salida
│   ├── services/             # Lógica de negocio (16 módulos de servicio)
│   └── workers/              # Workers de respaldo y cálculo de compatibilidad
├── alembic/                  # Migraciones de esquema PostgreSQL (0001, 0002)
├── seed/                     # Datos semilla (usuarios_iniciales.json, datos_minimos.json)
├── scripts/                  # Script de respaldo automático (backup.sh)
├── web/                      # Frontend React + TypeScript + Vite
│   ├── src/pages/            # Login, Dashboard, Casos, CasoDetalle, Puestos
│   ├── src/components/       # Layout, Logo, Modal, Badge, Estado
│   ├── nginx.conf            # Proxy inverso /api/ y /health -> host.docker.internal:8000
│   ├── Dockerfile            # Build multi-stage (Node 20 -> Nginx Alpine)
│   └── docker-compose.yml    # Servicio front en puerto 3000
├── tests/                    # Suite pytest: unit/, integration/ y e2e/
├── docs/
│   ├── operacion/            # manual_instalacion.md, manual_usuario.md
│   └── specs/                # Arquitectura, esquema BD, API backend y despliegue
├── docker-compose.yml        # Stack completo (postgres, api, web, ollama, caddy, backup-cron)
├── Dockerfile.api            # Imagen Python 3.12 + uv + alembic upgrade head + uvicorn
├── Dockerfile.web            # Build multi-stage React + Vite (web/) servido con Nginx Alpine
├── Caddyfile                 # Proxy inverso HTTPS local (inclulab.local)
└── pyproject.toml            # Dependencias Python, pytest, coverage y ruff
```

---

## Stack tecnológico

- **Backend:** Python 3.12, FastAPI, SQLModel / SQLAlchemy, PostgreSQL 15, Alembic, Argon2id, JWT, TOTP (2FA).
- **IA local:** Ollama (`ollama/ollama:latest`), `faster-whisper` (STT), Piper (TTS).
- **Frontend:** React 18.3, TypeScript 5.6, Vite 5.4, `react-router-dom` 6.28, `lucide-react`.
- **Infraestructura:** Docker Compose, Caddy 2 (TLS local), Nginx Alpine, respaldo periódico cifrado con GPG (`backup-cron`).

---

## Servicios y puertos (Docker Compose)

### Stack principal (`docker-compose.yml`)

| Servicio | Imagen / Build | Puerto(s) | Descripción |
| :--- | :--- | :--- | :--- |
| `postgres` | `postgres:15-alpine` | `5432` (interno) | Base de datos `inclulab` (usa secreto `db_password`) |
| `api` | `Dockerfile.api` | `8000:8000` | Ejecuta `alembic upgrade head` y levanta `uvicorn app.main:app` |
| `ollama` | `ollama/ollama:latest` | `11434` (interno) | Servidor local de modelos LLM |
| `web` | `Dockerfile.web` | `80` (interno) | Frontend React + Vite compilado en Nginx detrás de Caddy |
| `caddy` | `caddy:2-alpine` | `18080:80`, `18443:443` | Reverse proxy para `inclulab.local` y `/api/*` |
| `backup-cron` | `Dockerfile.api` | — | Ejecuta `/app/scripts/backup.sh` cada 24 horas |

### Frontend prototipo (`web/docker-compose.yml`)

| Servicio | Build | Puerto | Descripción |
| :--- | :--- | :--- | :--- |
| `front` | `web/Dockerfile` | `3000:80` | Sirve la SPA compilada en Nginx y proxifica `/api/` y `/health` al puerto `8000` del host |

---

## Inicio rápido

### Opción recomendada (un solo comando con `make` en macOS, Linux y Windows)

El [Makefile](Makefile) detecta automáticamente el sistema operativo:
- En **macOS / Linux** usa `bash`.
- En **Windows** (`OS=Windows_NT`) usa **PowerShell** (`powershell.exe`).

```bash
# macOS / Linux (Terminal) o Windows (PowerShell con make instalado)
make up
```

`make up` genera automáticamente `secrets/`, `backup/` y `.env` (si no existen), levanta el stack principal y el frontend React, espera a que la API responda en `/health` y ejecuta la carga inicial idempotente (`python -m seed`).

Otros comandos útiles: `make help`, `make down`, `make restart`, `make status`, `make logs`, `make seed`, `make backup`, `make test`, `make cov`.

#### Uso en Windows (PowerShell)

Si aún no tienes `make` en Windows, puedes instalarlo con:
```powershell
winget install GnuWin32.Make
# o con Chocolatey: choco install make
```
Y luego ejecutar `make up` directamente en PowerShell.

Si prefieres levantar en **PowerShell sin `make`**:
```powershell
New-Item -ItemType Directory -Force -Path secrets, backup | Out-Null
foreach ($f in @('db_password','app_secret','gpg_passphrase')) {
  if (-not (Test-Path "secrets\$f")) {
    python -c "import secrets; print(secrets.token_hex(24), end='')" | Set-Content "secrets\$f" -NoNewline -Encoding Ascii
  }
}
if (-not (Test-Path '.env')) {
  $dbPass = Get-Content 'secrets\db_password' -Raw
  "DB_PASSWORD=$dbPass`nOLLAMA_MODEL=llama3.1:8b" | Set-Content '.env' -Encoding Ascii
}
docker compose up -d --build
docker compose -f web/docker-compose.yml up -d --build
docker compose exec -T api python -m seed
```

### Inicio manual paso a paso

#### 1. Requisitos previos

- Docker y Docker Compose v2.
- Archivos de secretos en `./secrets/`:
  - `secrets/db_password`
  - `secrets/app_secret`
  - `secrets/gpg_passphrase`
- Archivo `.env` en la raíz (si aplica para `DB_PASSWORD` u otras variables).

#### 2. Levantar los servicios

```bash
# Stack principal (PostgreSQL, API, Ollama, Caddy, backup-cron)
docker compose up -d --build

# Frontend React en puerto 3000
docker compose -f web/docker-compose.yml up -d --build

# Cargar usuarios y datos iniciales (idempotente)
docker compose exec -T api python -m seed
```

Verificación rápida:

```bash
curl http://localhost:8000/health   # {"status":"ok"}
curl http://localhost:3000/health   # {"status":"ok"}
```

- **Frontend:** `http://localhost:3000`
- **API / OpenAPI:** `http://localhost:8000/docs`

### Usuarios iniciales (`python -m seed`)

Al ejecutar `make up` o `python -m seed`, se crean de forma idempotente los 3 usuarios de `seed/usuarios_iniciales.json` con contraseña `testpass123`:
- `admin@inclulab.local` (`rol: admin`, `two_factor_secret: JBSWY3DPEHPK3PXP`)
- `especialista@inclulab.local` (`rol: especialista`)
- `coordinacion@inclulab.local` (`rol: coordinador`)

---

## API REST (`/api/v1`)

Todos los endpoints de negocio están montados bajo `/api/v1` (además de `GET /health` en la raíz):

- **Autenticación (`/auth`):** `POST /login`, `POST /2fa/verify`, `POST /logout`
- **Casos (`/casos`):** `GET /`, `GET /especialistas`, `POST /`, `GET /{caso_id}`, `PATCH /{caso_id}/estado`, `POST /{caso_id}/consentimiento`, `POST /{caso_id}/consentimiento/revocar`, `POST /{caso_id}/reasignar`
- **Fichas y CIF:** `GET /fichas/{caso_id}`, `PUT /fichas/{caso_id}`, `GET /fichas/{caso_id}/versiones`, `GET /cif/buscar`, `GET /cif/esquema`, `GET /cif/codigos`
- **Entrevistas (`/entrevistas`):** `POST /{caso_id}/iniciar`, `POST /audio` (subida de audio navegador para STT), `GET /audio/{filename}` (descarga WAV TTS Piper), `POST /{entrevista_id}/turnos`, `POST /{entrevista_id}/pausar`, `POST /{entrevista_id}/retomar`, `POST /{entrevista_id}/terminar`, `POST /{entrevista_id}/ayuda`, `GET /ayudas-pendientes`, `POST /ayudas/{alerta_id}/atender`, `GET /{entrevista_id}/transcripcion`
- **Estaciones (`/estaciones`):** `POST /registro`, `POST /{estacion_id}/heartbeat`, `GET /`, `GET /escenarios`, `POST /escenarios`, `PATCH /escenarios/{escenario_id}`, `POST /{estacion_id}/escenario/asignar`, `POST /{estacion_id}/parada`, `POST /{estacion_id}/mediciones`
- **Perfiles (`/perfiles`):** `GET /{caso_id}`, `POST /{caso_id}/aprobar`
- **Puestos y ajustes:** `GET /puestos`, `POST /puestos`, `PATCH /puestos/{puesto_id}`, `POST /puestos/importar-onet`, `GET /ajustes`, `POST /ajustes`
- **Compatibilidad (`/compatibilidad`):** `POST /calcular`, `GET /{caso_id}`, `POST /{compatibilidad_id}/descartar`
- **Informes (`/informes`):** `GET /{caso_id}`, `POST /{caso_id}/generar-pdf` (soporta `formato=lectura_facil`), `GET /{caso_id}/pdf` (soporta `formato=lectura_facil`), `POST /{caso_id}/aprobar`
- **Administración (`/admin`):** `GET /usuarios`, `POST /usuarios`, `PATCH /usuarios/{usuario_id}`, `GET /auditoria`, `GET /export.csv`, `GET /estadisticas`, `GET /contenido`, `POST /contenido`, `POST /contenido/{contenido_id}/activar`

---

## Desarrollo local del frontend (`web/`)

```bash
cd web
npm install
npm run dev       # Servidor Vite en http://localhost:5173 (proxy a http://localhost:8000)
npm run build     # Verificación TypeScript (tsc --noEmit) + build de producción
```

Rutas principales en `web/src/App.tsx`:
- Sin sesión: renderiza `Login`.
- Con sesión: `/` (`Dashboard`), `/casos` (`Casos`), `/casos/:id` (`CasoDetalle`), `/puestos` (`Puestos`).

---

## Pruebas y calidad

La suite de pruebas está configurada en `pyproject.toml` con `pytest` (`unit`, `integration`, `e2e`):

```bash
# Pruebas unitarias (rápidas, sin servicios externos)
pytest -m "not integration"

# Suite completa
pytest

# Linter
ruff check app tests
```

Si trabajas con la mesa de trabajo multi-agente (`Makefile.agents` en la raíz del repositorio):

```bash
make -f Makefile.agents test-unit DIR=.worktrees/<rama>
make -f Makefile.agents test-all DIR=.worktrees/<rama>
```

---

## Documentación adicional

- [Manual de instalación](docs/operacion/manual_instalacion.md)
- [Manual de usuario](docs/operacion/manual_usuario.md)
- [Arquitectura](docs/specs/00_ARCHITECTURE_EDISSON.md)
- [Esquema de base de datos](docs/specs/01_DB_SCHEMA.md)
- [Especificación de API](docs/specs/02_BACKEND_API.md)
- [Despliegue e integración](docs/specs/03_DEPLOY_INTEGRATION.md)
