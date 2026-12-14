.PHONY: help init-secrets up up-jetson down restart status logs seed migrate backup purga lint test cov test-e2e

WEB_COMPOSE := web/docker-compose.yml

# ==============================================================================
# Detección de sistema operativo:
#   - Windows (OS=Windows_NT) -> PowerShell
#   - macOS / Linux           -> Bash
# ==============================================================================
ifeq ($(OS),Windows_NT)
SHELL := powershell.exe
.SHELLFLAGS := -NoProfile -ExecutionPolicy Bypass -Command

# NOTA: en PowerShell cada receta va en UNA sola linea y solo con comillas simples
# (make no entiende las continuaciones con "\\" ni las comillas dobles se conservan).

help: ## Muestra los comandos disponibles
	@Select-String -Path Makefile -Pattern '^[a-zA-Z_-]+:.*##' | ForEach-Object { $$_.Line }

init-secrets: ## Crea secrets/, backup/ y .env si no existen (Windows PowerShell)
	@New-Item -ItemType Directory -Force -Path secrets, backup | Out-Null
	@foreach ($$f in 'db_password','app_secret','gpg_passphrase') { $$ruta = Join-Path $$PWD ('secrets\' + $$f); if (-not (Test-Path $$ruta)) { $$b = New-Object byte[] 24; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($$b); $$v = ($$b | ForEach-Object { $$_.ToString('x2') }) -join ''; [IO.File]::WriteAllText($$ruta, $$v); Write-Host ('Generado secrets\' + $$f) } }
	@if (-not (Test-Path '.env')) { $$p = [IO.File]::ReadAllText((Join-Path $$PWD 'secrets\db_password')); $$nl = [string][char]10; [IO.File]::WriteAllText((Join-Path $$PWD '.env'), ('DB_PASSWORD=' + $$p + $$nl + 'OLLAMA_MODEL=llama3.1:8b' + $$nl)); Write-Host 'Generado .env' }

up: init-secrets ## Levanta todo el stack (backend + frontend), espera /health y carga datos semilla
	docker compose up -d --build
	docker compose -f $(WEB_COMPOSE) up -d --build
	@Write-Host 'Esperando a que la API responda en http://localhost:8000/health...'
	@for ($$i = 1; $$i -le 30; $$i++) { try { $$r = Invoke-RestMethod -Uri 'http://localhost:8000/health' -TimeoutSec 2; if ($$r.status -eq 'ok') { Write-Host 'API lista.'; break } } catch {}; Start-Sleep -Seconds 2 }
	docker compose exec -T api python -m seed
	@Write-Host 'INCLULAB-AI listo: Frontend en http://localhost:3000 | API en http://localhost:8000/docs'

else
SHELL := /bin/bash

help: ## Muestra los comandos disponibles
	@grep -E '^[a-zA-Z_-]+:.*?##' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-14s %s\n", $$1, $$2}'

init-secrets: ## Crea secrets/, backup/ y .env si no existen (macOS / Linux)
	@mkdir -p secrets backup
	@for f in db_password app_secret gpg_passphrase; do \
		if [ ! -f "secrets/$$f" ]; then \
			python3 -c "import secrets; print(secrets.token_hex(24), end='')" > "secrets/$$f"; \
			chmod 600 "secrets/$$f"; \
			echo "Generado secrets/$$f"; \
		fi; \
	done
	@if [ ! -f .env ]; then \
		DB_PASS=$$(cat secrets/db_password); \
		printf "DB_PASSWORD=%s\nOLLAMA_MODEL=llama3.1:8b\n" "$$DB_PASS" > .env; \
		echo "Generado .env"; \
	fi

up: init-secrets ## Levanta todo el stack (backend + frontend), espera /health y carga datos semilla
	docker compose up -d --build
	docker compose -f $(WEB_COMPOSE) up -d --build
	@echo "Esperando a que la API responda en http://localhost:8000/health..."
	@for i in $$(seq 1 30); do \
		if curl -fsS http://localhost:8000/health >/dev/null 2>&1; then \
			echo "API lista."; \
			break; \
		fi; \
		sleep 2; \
	done
	docker compose exec -T api python -m seed
	@echo "INCLULAB-AI listo: Frontend en http://localhost:3000 | API en http://localhost:8000/docs"

endif

# ==============================================================================
# Comandos comunes (macOS / Linux / Windows PowerShell)
# ==============================================================================
down: ## Detiene todos los servicios
	docker compose -f $(WEB_COMPOSE) down
	docker compose down

restart: down up ## Reinicia todos los servicios

status: ## Muestra el estado de los contenedores
	docker compose ps
	docker compose -f $(WEB_COMPOSE) ps

logs: ## Sigue los logs del stack principal
	docker compose logs -f --tail=100

seed: ## Ejecuta carga idempotente de usuarios y datos iniciales
	docker compose exec -T api python -m seed

backup: ## Ejecuta respaldo manual cifrado (pg_dump + GPG)
	docker compose exec -T backup-cron /app/scripts/backup.sh

test: ## Ejecuta pruebas unitarias y de integración API sin Docker externo
	pytest -m "not integration"

cov: ## Ejecuta pruebas con reporte de cobertura
	pytest -m "not integration" --cov=app --cov-report=term-missing

lint: ## Ejecuta linter ruff en backend, tests y seed
	ruff check app tests seed

migrate: ## Aplica migraciones Alembic pendientes en el contenedor api
	docker compose exec -T api alembic upgrade head

purga: ## Ejecuta una vez el worker de purga de casos revocados (RF-04)
	docker compose exec -T api python -m app.workers.purga_worker

up-jetson: init-secrets ## Levanta el stack incluyendo el servicio opcional Jetson
	docker compose --profile jetson up -d --build

test-e2e: ## Ejecuta pruebas E2E smoke y backup/restore contra el stack activo
	pytest tests/e2e/test_backup_restore.py tests/e2e/test_deploy.py -k "not compose_up_build and not compose_down" -v
