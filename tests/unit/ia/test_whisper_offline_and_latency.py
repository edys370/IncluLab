"""Tests TDD de pre-carga offline de Whisper y presupuesto de latencia IA <= 3s (RNF-06, RNF-12)."""

from __future__ import annotations

import sys
import types
from pathlib import Path
from unittest.mock import MagicMock

from app.ia.whisper_client import FasterWhisperClient

REPO_ROOT = Path(__file__).resolve().parents[3]


def test_whisper_client_usa_model_dir_y_local_files_only(monkeypatch, tmp_path) -> None:
    """FasterWhisperClient pasa download_root y local_files_only a WhisperModel."""
    monkeypatch.setenv("WHISPER_MODEL_DIR", str(tmp_path))
    monkeypatch.setenv("WHISPER_LOCAL_ONLY", "true")

    captured: dict = {}

    class FakeWhisperModel:
        def __init__(self, model_size, **kwargs) -> None:
            captured["model_size"] = model_size
            captured["kwargs"] = kwargs

    fake_mod = types.SimpleNamespace(WhisperModel=FakeWhisperModel)
    monkeypatch.setitem(sys.modules, "faster_whisper", fake_mod)

    client = FasterWhisperClient(model_size="medium", device="cpu", compute_type="int8")
    client.preload()

    assert captured["model_size"] == "medium"
    assert captured["kwargs"]["download_root"] == str(tmp_path)
    assert captured["kwargs"]["local_files_only"] is True


def test_preload_whisper_script_y_dockerfile_configurados() -> None:
    """Valida scripts/preload_whisper.py y WHISPER_MODEL_DIR en Dockerfile.api."""
    script_path = REPO_ROOT / "scripts/preload_whisper.py"
    assert script_path.is_file(), "Falta scripts/preload_whisper.py"

    dockerfile = (REPO_ROOT / "Dockerfile.api").read_text(encoding="utf-8")
    assert "WHISPER_MODEL_DIR=/models/whisper" in dockerfile
    assert "preload_whisper.py" in dockerfile


def test_resumir_respuesta_fallback_rapido_en_timeout(monkeypatch) -> None:
    """Ante timeout de Ollama (RNF-12), resumir_respuesta activa fallback determinista rápido."""
    import time

    from app.ia.ollama_client import OllamaTimeoutError
    from app.services import ia_service

    fake_client = MagicMock()
    fake_client.generate.side_effect = OllamaTimeoutError("timeout > 3s")

    start = time.monotonic()
    res = ia_service.resumir_respuesta(
        pregunta="¿Cómo organiza su trabajo?",
        respuesta="Uso una lista diaria de pendientes.",
        client=fake_client,
    )
    elapsed = time.monotonic() - start

    assert elapsed < 1.0
    assert res["modelo"] == "fallback_determinista"
    assert res["cita"]
