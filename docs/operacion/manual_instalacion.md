# Manual de Instalación - INCLULAB-AI (RNF-18)

Responsabilidad: Edisson Morocho (Backend) — Agente T4.
Instalación completa con un comando: `docker compose up -d --build`.

## 1. Requisitos previos

- Docker Engine + Docker Compose (v2)
- Git
- ~8 GB RAM libres para API + PostgreSQL + Ollama

## 2. Instalación unificada

```bash
# Clonar repositorio
git clone <repo-inclulab>

# Levantar stack completo
cd inclulab
make up
# O directamente con Docker Compose:
docker compose up -d --build

# Levantar incluyendo el nodo Jetson (perfil opcional)
docker compose --profile jetson up -d --build
```

Este comando levanta los services:
- **postgres**: PostgreSQL 15 (healthcheck `pg_isready`)
- **api**: FastAPI con migraciones Alembic automáticas
- **web**: Frontend React servido estático
- **ollama**: Motor de IA local (GPU opcional)
- **caddy**: Reverse proxy con HTTPS local automático (puertos host `18080` HTTP y `18443` HTTPS por defecto)
- **backup-cron**: Sidecar con backup diario (pg_dump + GPG + retención 7 días)
- **jetson** (perfil `jetson`): Agente de estación práctica basado en `Dockerfile.jetson` (WebSocket en `/websocket/*`)

## 3. Verificación de estado

```bash
# Ver logs del API
docker compose logs -f api

# Estado de healthchecks
docker compose ps

# Comprobar salud desde el host
curl https://inclulab.local/health
# O usando los puertos por defecto de Caddy (18080 / 18443):
curl http://localhost:18080/health
curl -k https://localhost:18443/health
```

## 4. Comandos de operación

### 4.1 Levantar stack

```bash
make up
# O manualmente:
docker compose up -d --build

# Con agente Jetson (perfil opcional):
docker compose --profile jetson up -d --build
```

### 4.2 Detener stack

```bash
docker compose down
```

### 4.3 Limpiar todo (incluyendo volúmenes)

```bash
docker compose down --volumes
```

### 4.4 Respaldo manual

```bash
scripts/backup.sh
# O desde dentro del contenedor:
docker compose exec backup-cron /app/scripts/backup.sh
```

Genera: `/backup/inclulab_<timestamp>.dump.gpg` (retención 7 días)

### 4.5 Restauración

```bash
# 1. Copiar backup a máquina de restauración
docker cp /backup/inclulab_20240101_120000.dump.gpg host:/tmp/restored_inclulab.dump.gpg

# 2. Descomprimir
gpg --batch --yes --passphrase-file /run/secrets/gpg_passphrase -d /tmp/restored_inclulab.dump.gpg > /tmp/restored_inclulab.dump

# 3. Restaurar en nueva instancia Postgres
docker compose up -d postgres
docker exec -i <container_id> pg_restore --clean --if-exists -U inclulab -d inclulab /tmp/restored_inclulab.dump
```

### 4.6 Worker de purga de retención (LOPDP)

```bash
python -m app.workers.purga_worker
# O dentro del contenedor API:
docker compose exec api python -m app.workers.purga_worker
```

## 5. Acceso a la aplicación

- Web (Caddy HTTPS / HTTP por defecto): `https://inclulab.local` (`18443` / `18080` en host)
- API: `https://inclulab.local/api/v1`
- WebSocket Jetson (RF-23): `wss://inclulab.local/websocket/*`
- Documentación OpenAPI: `https://inclulab.local/docs`
- Health: `https://inclulab.local/health`

## 6. Variables de entorno

| Variable | Descripción | Valor por defecto |
|----------|-------------|-------------------|
| `DATABASE_URL` | SQLAlchemy URL PostgreSQL | `postgresql+psycopg://inclulab:${DB_PASSWORD}@postgres:5432/inclulab` |
| `SECRET_KEY_FILE` | Ruta clave JWT | `/run/secrets/app_secret` |
| `OLLAMA_BASE_URL` | URL Ollama | `http://ollama:11434` |
| `GPG_PASSPHRASE_FILE` | Archivo con passphrase GPG | `/run/secrets/gpg_passphrase` |

## 7. Troubleshooting

- **API no arranca**: `docker compose logs api`
- **Postgres no pasa healthcheck**: `docker compose logs postgres`
- **Ollama no conecta**: verificar GPU/CUDA en Jetson, modelo descargado
- **HTTPS local**: Caddy emite certificado automáticamente (Let's Encrypt o local)

## 8. Validación final (DoD RNF-18)

- [ ] `docker compose up -d --build` instalación completa probada
- [ ] `curl https://inclulab.local/health` retorna 200
- [ ] Backup: `scripts/backup.sh` produce `.dump.gpg` restorable
- [ ] Restauración: `pg_restore` sobre nueva instancia funciona
- [ ] Documentación actualizada tras instalación probada por tercero
