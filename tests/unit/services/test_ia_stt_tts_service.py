"""Tests unitarios de servicios IA, STT y TTS con mocks y fallback local (RF-13..RF-18, RNF-15)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from app.ia.ollama_client import OllamaError, OllamaResponse
from app.ia.piper_client import PiperTTSClient, TTSResult
from app.ia.whisper_client import (
    FasterWhisperClient,
    TranscriptResult,
    TranscriptSegment,
    WhisperError,
)
from app.services import ia_service, stt_service, tts_service


def test_resumir_respuesta_vacia_retorna_manual() -> None:
    res = ia_service.resumir_respuesta(pregunta="¿Cuál es su experiencia?", respuesta="   ")
    assert res["resumen"] == "Sin respuesta registrada."
    assert res["cita"] == ""
    assert res["modelo"] == "manual"


def test_resumir_respuesta_con_ollama_exitoso() -> None:
    mock_client = MagicMock()
    mock_client.generate.return_value = OllamaResponse(
        text='{"resumen": "Trabajó dos años archivando documentos.", "cita": "archivé documentos por dos años"}',
        model="llama3.1:8b",
        prompt_version="1.0.0",
        latency_ms=42.5,
        created_at="2026-01-01T00:00:00Z",
        raw={},
    )

    res = ia_service.resumir_respuesta(
        pregunta="¿Qué trabajos ha realizado?",
        respuesta="Yo archivé documentos por dos años en una oficina.",
        client=mock_client,
    )

    assert res["resumen"] == "Trabajó dos años archivando documentos."
    assert res["cita"] == "archivé documentos por dos años"
    assert res["modelo"] == "llama3.1:8b"
    assert res["prompt_version"] == "1.0.0"
    mock_client.generate.assert_called_once()


def test_resumir_respuesta_extrae_cita_si_ollama_omite_cita() -> None:
    mock_client = MagicMock()
    mock_client.generate.return_value = OllamaResponse(
        text='{"resumen": "Tiene experiencia en bodega."}',
        model="llama3.1:8b",
        prompt_version="1.0.0",
        latency_ms=15.0,
        created_at="2026-01-01T00:00:00Z",
        raw={},
    )

    res = ia_service.resumir_respuesta(
        pregunta="Cuénteme",
        respuesta="Ordenaba cajas en la bodega todas las mañanas.",
        client=mock_client,
    )

    assert res["resumen"] == "Tiene experiencia en bodega."
    assert res["cita"] == "Ordenaba cajas en la bodega todas las mañanas."


def test_resumir_respuesta_fallback_cuando_ollama_falla() -> None:
    mock_client = MagicMock()
    mock_client.generate.side_effect = OllamaError("Servidor local no disponible")

    res = ia_service.resumir_respuesta(
        pregunta="¿Cómo prefiere recibir instrucciones?",
        respuesta="Prefiero instrucciones escritas paso a paso con ejemplos visuales.",
        client=mock_client,
    )

    assert res["modelo"] == "fallback_determinista"
    assert res["resumen"].startswith("Evidencia reportada:")
    assert "Prefiero instrucciones escritas" in res["cita"]


def test_generar_borrador_perfil_con_ollama_y_fallback() -> None:
    mock_ok = MagicMock()
    mock_ok.generate.return_value = OllamaResponse(
        text="  Persona con fortaleza en atención sostenida y organización.  ",
        model="llama3.1:8b",
        prompt_version="1.0.0",
        latency_ms=30.0,
        created_at="2026-01-01T00:00:00Z",
        raw={},
    )

    texto_ok = ia_service.generar_borrador_perfil(
        codigo_seudonimo="CASO-001",
        dimensiones={"atencion": {"valor": 80, "fuente": "ficha_cif"}},
        client=mock_ok,
    )
    assert texto_ok == "Persona con fortaleza en atención sostenida y organización."

    mock_fail = MagicMock()
    mock_fail.generate.side_effect = OllamaError("Timeout")

    texto_fb = ia_service.generar_borrador_perfil(
        codigo_seudonimo="CASO-001",
        dimensiones={"atencion": {"valor": 80}, "memoria": {"valor": 60}},
        client=mock_fail,
    )
    assert "CASO-001" in texto_fb
    assert "atencion" in texto_fb
    assert "memoria" in texto_fb


def test_stt_transcribir_audio_con_mock_y_fallback_local(tmp_path) -> None:
    expected = TranscriptResult(
        text="Hola mundo",
        segments=[TranscriptSegment(start=0.0, end=1.2, text="Hola mundo")],
        language="es",
        model_size="medium",
        duration_sec=1.2,
    )
    mock_whisper = MagicMock(spec=FasterWhisperClient)
    mock_whisper.transcribe.return_value = expected

    res_ok = stt_service.transcribir_audio("audio.wav", client=mock_whisper)
    assert res_ok == expected
    mock_whisper.transcribe.assert_called_once_with("audio.wav", language="es")

    mock_fail = MagicMock(spec=FasterWhisperClient)
    mock_fail.model_size = "small"
    mock_fail.transcribe.side_effect = WhisperError("Audio no encontrado")

    res_fb = stt_service.transcribir_audio("inexistente.wav", client=mock_fail)
    assert res_fb.text == "[Transcripción manual requerida]"
    assert res_fb.segments == []
    assert res_fb.language == "es"
    assert res_fb.model_size == "small"
    assert res_fb.duration_sec == 0.0

    # También validamos FasterWhisperClient real con modelo mockeado
    audio_file = tmp_path / "prueba.wav"
    audio_file.write_bytes(b"RIFF")
    client_real = FasterWhisperClient(model_size="tiny")
    fake_model = MagicMock()
    fake_model.transcribe.return_value = (
        [SimpleNamespace(start=0.0, end=0.9, text=" Buenos días ")],
        SimpleNamespace(language="es", duration=0.9),
    )
    client_real._model = fake_model

    res_real = stt_service.transcribir_audio(str(audio_file), client=client_real)
    assert res_real.text == "Buenos días"
    assert len(res_real.segments) == 1
    assert res_real.duration_sec == 0.9


def test_tts_sintetizar_texto_con_mock_y_fallback_local(tmp_path) -> None:
    expected = TTSResult(
        audio_path="/tmp/tts_1.wav",
        texto_visible="Bienvenido a la entrevista",
        modelo="es_ES-davefx-medium.onnx",
        generado=True,
    )
    mock_piper = MagicMock(spec=PiperTTSClient)
    mock_piper.synthesize.return_value = expected

    res_ok = tts_service.sintetizar_texto("Bienvenido a la entrevista", client=mock_piper)
    assert res_ok == expected
    mock_piper.synthesize.assert_called_once_with(
        "Bienvenido a la entrevista", fallback_solo_texto=True
    )

    # Fallback local real cuando el binario piper no existe en el sistema
    piper_local = PiperTTSClient(
        piper_bin="piper_binario_inexistente_test",
        model_path="/models/piper/es_ES-davefx-medium.onnx",
        output_dir=str(tmp_path),
    )
    res_fb = tts_service.sintetizar_texto("  Texto siempre visible  ", client=piper_local)
    assert res_fb.audio_path is None
    assert res_fb.texto_visible == "Texto siempre visible"
    assert res_fb.generado is False
