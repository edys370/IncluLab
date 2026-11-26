"""Heartbeat periódico de la estación Jetson (RF-43)."""

from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Optional

import httpx


@dataclass(frozen=True)
class HeartbeatStatus:
    """Respuesta del endpoint POST /api/v1/estaciones/{estacion_id}/heartbeat."""

    estacion_id: str
    estado: str
    ultimo_heartbeat: str


class HeartbeatClient:
    """Cliente HTTP/HTTPS para enviar heartbeats individuales."""

    def __init__(
        self,
        api_base_url: str,
        *,
        token: Optional[str] = None,
        verify_tls: bool | str = True,
        timeout_sec: float = 3.0,
    ) -> None:
        self.api_base_url = api_base_url.rstrip("/")
        self.token = token
        self.verify_tls = verify_tls
        self.timeout_sec = timeout_sec

    def enviar(self, estacion_id: str) -> HeartbeatStatus:
        """Envía un heartbeat único para la estación indicada."""
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        with httpx.Client(verify=self.verify_tls, timeout=self.timeout_sec) as client:
            resp = client.post(
                f"{self.api_base_url}/api/v1/estaciones/{estacion_id}/heartbeat",
                headers=headers,
            )
            resp.raise_for_status()
            data = resp.json()

        return HeartbeatStatus(
            estacion_id=str(data.get("estacion_id", estacion_id)),
            estado=str(data.get("estado", "online")),
            ultimo_heartbeat=str(data.get("ultimo_heartbeat", "")),
        )


class HeartbeatRunner:
    """Hilo en segundo plano que envía heartbeats periódicos hasta detenerse."""

    def __init__(
        self,
        client: HeartbeatClient,
        estacion_id: str,
        interval_sec: float = 15.0,
    ) -> None:
        self.client = client
        self.estacion_id = estacion_id
        self.interval_sec = interval_sec
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.last_error: Optional[str] = None

    def start(self) -> None:
        """Inicia el envío periódico de heartbeats en un hilo daemon."""
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Detiene el hilo de heartbeat de forma limpia."""
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2.0)

    def _loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                self.client.enviar(self.estacion_id)
                self.last_error = None
            except Exception as exc:  # noqa: BLE001
                self.last_error = str(exc)
            self._stop_event.wait(self.interval_sec)
