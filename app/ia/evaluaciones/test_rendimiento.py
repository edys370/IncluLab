"""Pruebas de rendimiento de latencia <= 3s para el cliente Ollama (RNF-12)."""

from unittest.mock import MagicMock, patch

from app.ia.ollama_client import OllamaClient, OllamaTimeoutError


def test_ollama_client_default_timeout_meets_rnf12() -> None:
    """El timeout por defecto debe ser <= 3.0 segundos según RNF-12."""
    client = OllamaClient(base_url="http://localhost:11434")
    assert client.timeout_sec <= 3.0


def test_ollama_generate_records_latency_ms() -> None:
    """Verifica que generate() registre latencia_ms y metadatos de trazabilidad."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "model": "llama3.1:8b",
        "response": '{"resumen": "Prefiere tareas organizativas.", "cita": "organizar"}',
    }
    mock_response.raise_for_status.return_value = None

    with patch("httpx.Client.post", return_value=mock_response):
        client = OllamaClient(base_url="http://localhost:11434")
        result = client.generate("Resume la respuesta", prompt_version="1.0.0")
        assert result.latency_ms >= 0.0
        assert result.prompt_version == "1.0.0"
        assert result.model == "llama3.1:8b"


def test_ollama_timeout_raises_specific_error() -> None:
    """Verifica que al exceder timeout se lance OllamaTimeoutError para activar modo manual."""
    import httpx

    with patch("httpx.Client.post", side_effect=httpx.ReadTimeout("timeout")):
        client = OllamaClient(base_url="http://localhost:11434", timeout_sec=3.0)
        try:
            client.generate("Hola")
            raise AssertionError("Debió lanzar OllamaTimeoutError")
        except OllamaTimeoutError:
            assert True
