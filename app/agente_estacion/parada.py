"""Controlador de parada de emergencia de la estación Jetson (<1s RF-25)."""

from __future__ import annotations

import contextlib
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

import httpx


@dataclass(frozen=True)
class ParadaResultado:
    """Resultado de una parada de emergencia ejecutada localmente y notificada."""

    detenida: bool
    latencia_ms: float
    notificado_api: bool
    ejecucion_id: str | None = None


class ParadaEmergenciaController:
    """Coordina la detención inmediata (<1s) de cámara, micrófono y escenario."""

    def __init__(
        self,
        api_base_url: str | None = None,
        *,
        token: str | None = None,
        verify_tls: bool | str = True,
    ) -> None:
        self.api_base_url = api_base_url.rstrip("/") if api_base_url else None
        self.token = token
        self.verify_tls = verify_tls
        self._stop_event = threading.Event()
        self._callbacks: list[Callable[[], None]] = []

    @property
    def detenida(self) -> bool:
        """Indica si la parada de emergencia está activa."""
        return self._stop_event.is_set()

    def reset(self) -> None:
        """Reinicia la bandera de parada antes de iniciar un nuevo escenario."""
        self._stop_event.clear()

    def register_cleanup(self, callback: Callable[[], None]) -> None:
        """Registra un callback de liberación de hardware (cámara/mic)."""
        self._callbacks.append(callback)

    def activar_parada(self, estacion_id: str | None = None) -> ParadaResultado:
        """Activa la parada inmediata (<1s), ejecuta cleanups y notifica al backend."""
        start = time.perf_counter()
        self._stop_event.set()

        for cb in self._callbacks:
            with contextlib.suppress(Exception):
                cb()

        notificado = False
        ejecucion_id: str | None = None
        if self.api_base_url and estacion_id:
            headers = {"Content-Type": "application/json"}
            if self.token:
                headers["Authorization"] = f"Bearer {self.token}"
            try:
                with httpx.Client(verify=self.verify_tls, timeout=0.8) as client:
                    resp = client.post(
                        f"{self.api_base_url}/api/v1/estaciones/{estacion_id}/parada",
                        headers=headers,
                    )
                    if resp.status_code < 400:
                        notificado = True
                        ejecucion_id = resp.json().get("ejecucion_id")
            except httpx.HTTPError:
                notificado = False

        latencia_ms = round((time.perf_counter() - start) * 1000.0, 2)
        return ParadaResultado(
            detenida=True,
            latencia_ms=latencia_ms,
            notificado_api=notificado,
            ejecucion_id=ejecucion_id,
        )
