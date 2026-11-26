"""Registro HTTPS de la estación Jetson en el backend (RF-20, RNF-07)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import httpx


class RegistroEstacionError(RuntimeError):
    """Error al registrar la estación Jetson contra la API."""


@dataclass(frozen=True)
class RegistroEstacionResponse:
    """Respuesta del endpoint POST /api/v1/estaciones/registro."""

    estacion_id: str
    estado: str
    registrado_en: str


class RegistroEstacionClient:
    """Cliente HTTPS para registrar la estación Jetson al iniciar el agente."""

    def __init__(
        self,
        api_base_url: str,
        *,
        token: Optional[str] = None,
        verify_tls: bool | str = True,
        timeout_sec: float = 5.0,
    ) -> None:
        self.api_base_url = api_base_url.rstrip("/")
        self.token = token
        self.verify_tls = verify_tls
        self.timeout_sec = timeout_sec

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def registrar(
        self,
        *,
        nombre: str,
        ip: str,
        version_agente: str,
    ) -> RegistroEstacionResponse:
        """Envía POST /api/v1/estaciones/registro vía HTTPS."""
        payload = {
            "nombre": nombre,
            "ip": ip,
            "version_agente": version_agente,
        }
        try:
            with httpx.Client(
                verify=self.verify_tls,
                timeout=self.timeout_sec,
            ) as client:
                resp = client.post(
                    f"{self.api_base_url}/api/v1/estaciones/registro",
                    json=payload,
                    headers=self._headers(),
                )
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            raise RegistroEstacionError(
                f"No se pudo registrar la estación '{nombre}': {exc}"
            ) from exc

        return RegistroEstacionResponse(
            estacion_id=str(data["estacion_id"]),
            estado=str(data.get("estado", "online")),
            registrado_en=str(data.get("registrado_en", "")),
        )
