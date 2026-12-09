"""Punto de entrada CLI para ejecutar el agente de estación Jetson (`python -m app.agente_estacion`)."""

from __future__ import annotations

import uvicorn

from app.agente_estacion.server import AgenteEstacionConfig, create_agente_app


def main() -> None:
    """Inicia el servidor HTTP/WebSocket del agente de estación Jetson."""
    cfg = AgenteEstacionConfig.from_env()
    app = create_agente_app(config=cfg, auto_lifecycle=True)
    uvicorn.run(app, host=cfg.host, port=cfg.port)


if __name__ == "__main__":
    main()
