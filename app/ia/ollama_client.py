"""Cliente HTTP local para Ollama con control de latencia (RNF-12) y trazabilidad (RNF-19)."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse

import httpx

_LOCAL_HOSTS = {"localhost", "127.0.0.1", "ollama", "::1"}


class OllamaError(RuntimeError):
    """Error general al invocar el servidor local Ollama."""


class OllamaTimeoutError(OllamaError):
    """Error cuando Ollama excede el presupuesto de latencia (RNF-12)."""


@dataclass(frozen=True)
class OllamaResponse:
    """Respuesta estructurada de Ollama con metadatos de trazabilidad (RNF-19)."""

    text: str
    model: str
    prompt_version: str
    latency_ms: float
    created_at: str
    raw: dict[str, Any]


def _validate_local_url(base_url: str) -> str:
    parsed = urlparse(base_url)
    host = (parsed.hostname or "").lower()
    if host not in _LOCAL_HOSTS and not host.startswith("192.168.") and not host.startswith("10."):
        raise OllamaError(
            f"RNF-06: OLLAMA_BASE_URL debe apuntar a un host local, recibido '{host}'."
        )
    return base_url.rstrip("/")


def _resolve_timeout_sec(timeout_sec: float | None, default: float = 3.0) -> float:
    if timeout_sec is not None:
        return float(timeout_sec)
    raw = os.getenv("OLLAMA_TIMEOUT_SEC", "").strip()
    if not raw:
        return default
    try:
        parsed = float(raw)
        return parsed if parsed > 0 else default
    except ValueError:
        return default


class OllamaClient:
    """Cliente síncrono/asíncrono para inferencia LLM local vía Ollama."""

    def __init__(
        self,
        base_url: str | None = None,
        default_model: str | None = None,
        timeout_sec: float | None = None,
    ) -> None:
        raw_url = base_url or os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
        self.base_url = _validate_local_url(raw_url)
        self.default_model = default_model or os.getenv("OLLAMA_MODEL", "llama3.1:8b")
        self.timeout_sec = _resolve_timeout_sec(timeout_sec)

    def generate(
        self,
        prompt: str,
        *,
        model: str | None = None,
        prompt_version: str = "1.0.0",
        system: str | None = None,
        temperature: float = 0.2,
        format_json: bool = False,
    ) -> OllamaResponse:
        """Ejecuta /api/generate en Ollama y retorna texto + trazabilidad."""
        target_model = model or self.default_model
        payload: dict[str, Any] = {
            "model": target_model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if system:
            payload["system"] = system
        if format_json:
            payload["format"] = "json"

        start = time.perf_counter()
        try:
            with httpx.Client(timeout=self.timeout_sec) as client:
                resp = client.post(f"{self.base_url}/api/generate", json=payload)
                resp.raise_for_status()
                data = resp.json()
        except httpx.TimeoutException as exc:
            raise OllamaTimeoutError(
                f"Ollama superó el límite de {self.timeout_sec}s (RNF-12)."
            ) from exc
        except httpx.HTTPError as exc:
            raise OllamaError(f"Error HTTP comunicando con Ollama: {exc}") from exc

        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        return OllamaResponse(
            text=data.get("response", ""),
            model=data.get("model", target_model),
            prompt_version=prompt_version,
            latency_ms=latency_ms,
            created_at=datetime.now(UTC).isoformat(),
            raw=data,
        )

    async def agenerate(
        self,
        prompt: str,
        *,
        model: str | None = None,
        prompt_version: str = "1.0.0",
        system: str | None = None,
        temperature: float = 0.2,
        format_json: bool = False,
    ) -> OllamaResponse:
        """Versión asíncrona de generate() para endpoints async."""
        target_model = model or self.default_model
        payload: dict[str, Any] = {
            "model": target_model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if system:
            payload["system"] = system
        if format_json:
            payload["format"] = "json"

        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=self.timeout_sec) as client:
                resp = await client.post(f"{self.base_url}/api/generate", json=payload)
                resp.raise_for_status()
                data = resp.json()
        except httpx.TimeoutException as exc:
            raise OllamaTimeoutError(
                f"Ollama superó el límite de {self.timeout_sec}s (RNF-12)."
            ) from exc
        except httpx.HTTPError as exc:
            raise OllamaError(f"Error HTTP comunicando con Ollama: {exc}") from exc

        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        return OllamaResponse(
            text=data.get("response", ""),
            model=data.get("model", target_model),
            prompt_version=prompt_version,
            latency_ms=latency_ms,
            created_at=datetime.now(UTC).isoformat(),
            raw=data,
        )

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        prompt_version: str = "1.0.0",
        temperature: float = 0.2,
    ) -> OllamaResponse:
        """Ejecuta /api/chat en Ollama preservando trazabilidad."""
        target_model = model or self.default_model
        payload: dict[str, Any] = {
            "model": target_model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        }

        start = time.perf_counter()
        try:
            with httpx.Client(timeout=self.timeout_sec) as client:
                resp = client.post(f"{self.base_url}/api/chat", json=payload)
                resp.raise_for_status()
                data = resp.json()
        except httpx.TimeoutException as exc:
            raise OllamaTimeoutError(
                f"Ollama superó el límite de {self.timeout_sec}s (RNF-12)."
            ) from exc
        except httpx.HTTPError as exc:
            raise OllamaError(f"Error HTTP comunicando con Ollama: {exc}") from exc

        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        message_content = data.get("message", {}).get("content", "")
        return OllamaResponse(
            text=message_content,
            model=data.get("model", target_model),
            prompt_version=prompt_version,
            latency_ms=latency_ms,
            created_at=datetime.now(UTC).isoformat(),
            raw=data,
        )

    def healthcheck(self) -> bool:
        """Verifica si el servidor Ollama local responde."""
        try:
            with httpx.Client(timeout=1.5) as client:
                resp = client.get(f"{self.base_url}/api/tags")
                return resp.status_code == 200
        except httpx.HTTPError:
            return False
