"""Servidor HTTP/WebSocket local del agente de estación Jetson (M4, puerto 8765)."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from app.agente_estacion.escenario import EscenarioConfig, EscenarioRunner
from app.agente_estacion.heartbeat import HeartbeatClient, HeartbeatRunner
from app.agente_estacion.mediciones import MedicionesClient
from app.agente_estacion.parada import ParadaEmergenciaController
from app.agente_estacion.registro import RegistroEstacionClient, RegistroEstacionError


@dataclass(frozen=True)
class AgenteEstacionConfig:
    """Configuración de red e identidad del agente de estación Jetson."""

    api_base_url: str = "http://localhost:8000"
    token: str = ""
    estacion_id: str = "jetson-local"
    host: str = "0.0.0.0"
    port: int = 8765
    nombre: str = "Jetson-Local"
    ip: str = "127.0.0.1"
    version_agente: str = "0.1.0"
    heartbeat_interval_sec: float = 15.0

    @classmethod
    def from_env(cls) -> AgenteEstacionConfig:
        """Carga configuración desde variables de entorno."""
        return cls(
            api_base_url=os.getenv("API_BASE_URL", "http://localhost:8000"),
            token=os.getenv("ESTACION_TOKEN", ""),
            estacion_id=os.getenv("ESTACION_ID", "jetson-local"),
            host=os.getenv("JETSON_HOST", "0.0.0.0"),
            port=int(os.getenv("JETSON_PORT", "8765")),
            nombre=os.getenv("ESTACION_NOMBRE", "Jetson-Local"),
            ip=os.getenv("ESTACION_IP", "127.0.0.1"),
            version_agente=os.getenv("ESTACION_VERSION", "0.1.0"),
            heartbeat_interval_sec=float(os.getenv("HEARTBEAT_INTERVAL_SEC", "15.0")),
        )


def _construir_escenario_config(data: dict[str, Any]) -> EscenarioConfig:
    """Construye EscenarioConfig desde un mensaje JSON recibido por WebSocket."""
    return EscenarioConfig(
        ejecucion_id=str(data["ejecucion_id"]),
        caso_id=str(data["caso_id"]),
        escenario_id=str(data["escenario_id"]),
        duracion_seg=int(data.get("duracion_seg", 30)),
        consentimiento_video=bool(data.get("consentimiento_video", False)),
        instrucciones=dict(data.get("instrucciones") or {}),
        reglas_seguridad=dict(data.get("reglas_seguridad") or {}),
        camera_index=int(data.get("camera_index", 0)),
    )


def create_agente_app(
    config: AgenteEstacionConfig | None = None,
    runner: EscenarioRunner | None = None,
    mediciones_client: MedicionesClient | None = None,
    parada_controller: ParadaEmergenciaController | None = None,
    registro_client: RegistroEstacionClient | None = None,
    heartbeat_runner: HeartbeatRunner | None = None,
    auto_lifecycle: bool = False,
) -> FastAPI:
    """Crea la aplicación FastAPI/WebSocket del agente de estación Jetson."""
    cfg = config or AgenteEstacionConfig.from_env()
    parada = parada_controller or ParadaEmergenciaController(cfg.api_base_url, token=cfg.token)
    escenario_runner = runner or EscenarioRunner(parada)
    mediciones = mediciones_client or MedicionesClient(cfg.api_base_url, token=cfg.token)
    state = {"estacion_id": cfg.estacion_id}

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        active_hb = heartbeat_runner
        if auto_lifecycle:
            reg = registro_client or RegistroEstacionClient(cfg.api_base_url, token=cfg.token)
            try:
                reg_res = reg.registrar(
                    nombre=cfg.nombre,
                    ip=cfg.ip,
                    version_agente=cfg.version_agente,
                )
                state["estacion_id"] = reg_res.estacion_id
            except RegistroEstacionError:
                pass
            if active_hb is None:
                hb_client = HeartbeatClient(cfg.api_base_url, token=cfg.token)
                active_hb = HeartbeatRunner(
                    hb_client,
                    estacion_id=state["estacion_id"],
                    interval_sec=cfg.heartbeat_interval_sec,
                )
            active_hb.start()
        try:
            yield
        finally:
            if auto_lifecycle and active_hb is not None:
                active_hb.stop()

    app = FastAPI(
        title="INCLULAB-AI Agente Estación Jetson",
        version="0.1.0",
        lifespan=lifespan,
    )

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "estacion_id": state["estacion_id"],
            "detenida": parada.detenida,
        }

    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket) -> None:
        await websocket.accept()
        try:
            while True:
                data = await websocket.receive_json()
                accion = str(data.get("accion", "")).lower()

                if accion == "estado":
                    await websocket.send_json(
                        {
                            "ok": True,
                            "estacion_id": state["estacion_id"],
                            "detenida": parada.detenida,
                        }
                    )
                elif accion == "ejecutar":
                    esc_cfg = _construir_escenario_config(data)
                    resultado = escenario_runner.ejecutar(esc_cfg)
                    enviadas = mediciones.enviar(state["estacion_id"], resultado.mediciones)
                    await websocket.send_json(
                        {
                            "ok": True,
                            "ejecucion_id": resultado.ejecucion_id,
                            "estado": resultado.estado,
                            "video_path": resultado.video_path,
                            "mediciones_enviadas": enviadas,
                        }
                    )
                elif accion == "parada":
                    res = parada.activar_parada(state["estacion_id"])
                    await websocket.send_json(
                        {
                            "ok": True,
                            "detenida": res.detenida,
                            "notificado_api": res.notificado_api,
                            "latencia_ms": res.latencia_ms,
                            "ejecucion_id": res.ejecucion_id,
                        }
                    )
                else:
                    await websocket.send_json(
                        {"ok": False, "error": f"Acción no soportada: '{accion}'"}
                    )
        except WebSocketDisconnect:
            return

    return app
