"""Construcción y envío de mediciones MediaPipe+OpenCV con respaldo local (RF-21, RNF-15)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx


@dataclass
class MedicionesPayload:
    """Estructura de mediciones físicas/funcionales capturadas en estación."""

    ejecucion_id: str
    fps_promedio: float
    frames_procesados: int
    duracion_real_seg: float
    rango_movimiento_grados: Dict[str, float] = field(default_factory=dict)
    estabilidad_postural: Optional[float] = None
    eventos_audio: List[Dict[str, Any]] = field(default_factory=list)
    modo_manual: bool = False
    registrado_en: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_request_body(self) -> Dict[str, Any]:
        """Serializa al contrato POST /api/v1/estaciones/{estacion_id}/mediciones."""
        data = asdict(self)
        ejecucion_id = data.pop("ejecucion_id")
        return {
            "ejecucion_id": ejecucion_id,
            "mediciones": data,
        }


class MedicionesClient:
    """Envía mediciones al backend o las respalda localmente si falla la red (RNF-15)."""

    def __init__(
        self,
        api_base_url: str,
        *,
        token: Optional[str] = None,
        verify_tls: bool | str = True,
        fallback_dir: str = "/tmp/inclulab_mediciones_pendientes",
        timeout_sec: float = 5.0,
    ) -> None:
        self.api_base_url = api_base_url.rstrip("/")
        self.token = token
        self.verify_tls = verify_tls
        self.fallback_dir = Path(fallback_dir)
        self.timeout_sec = timeout_sec

    def enviar(self, estacion_id: str, payload: MedicionesPayload) -> bool:
        """Envía mediciones a POST /api/v1/estaciones/{estacion_id}/mediciones."""
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        body = payload.to_request_body()
        try:
            with httpx.Client(verify=self.verify_tls, timeout=self.timeout_sec) as client:
                resp = client.post(
                    f"{self.api_base_url}/api/v1/estaciones/{estacion_id}/mediciones",
                    json=body,
                    headers=headers,
                )
                resp.raise_for_status()
                return bool(resp.json().get("guardado", True))
        except httpx.HTTPError:
            self._guardar_respaldo_local(estacion_id, body)
            return False

    def _guardar_respaldo_local(self, estacion_id: str, body: Dict[str, Any]) -> Path:
        self.fallback_dir.mkdir(parents=True, exist_ok=True)
        target = self.fallback_dir / f"{estacion_id}_{body['ejecucion_id']}.json"
        target.write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")
        return target
