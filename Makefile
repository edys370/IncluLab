.PHONY: help init-secrets up down restart status logs seed backup test cov

SHELL := /bin/bash
WEB_COMPOSE := web/docker-compose.yml

help: ## Muestra los comandos disponibles
	@grep -E '^[a-zA-Z_-]+:.*?##' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-14s %s\n", $$1, $$2}'

init-secrets: ## Crea secrets/, backup/ y .env si no existen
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
