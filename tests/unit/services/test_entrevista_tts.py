"""Tests TDD de integración Piper TTS en el flujo de entrevista y modelo local (M3)."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import MagicMock

from app.ia.piper_client import TTSResult

REPO_ROOT = Path(__file__).resolve().parents[3]


def test_iniciar_entrevista_voz_genera_audio_url(
    client, auth_headers, seeded_db, monkeypatch
) -> None:
    """En modalidad voz, iniciar entrevista sintetiza la primera pregunta y expone audio_url."""
    from app.services import tts_service

    mock_tts = MagicMock(
        return_value=TTSResult(
            audio_path="/tmp/inclulab_tts/tts_demo.wav",
            texto_visible="Cuénteme sobre su día a día.",
            modelo="es_ES-davefx-medium.onnx",
            generado=True,
        )
    )
    monkeypatch.setattr(tts_service, "sintetizar_texto", mock_tts)

    caso_id = seeded_db["caso"].id
    resp = client.post(
        f"/api/v1/entrevistas/{caso_id}/iniciar",
        json={"modalidad": "voz"},
        headers=auth_headers("especialista"),
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["primera_pregunta"]["texto"] == "Cuénteme sobre su día a día."
    assert data["primera_pregunta"]["audio_url"] == "/api/v1/entrevistas/audio/tts_demo.wav"
    mock_tts.assert_called_once_with("Cuénteme sobre su día a día.")


def test_registrar_turno_voz_fallback_sin_audio_mantiene_texto(
    client, auth_headers, seeded_db, monkeypatch
) -> None:
    """Si Piper falla en un turno de voz, siguiente_pregunta mantiene texto y audio_url=None."""
    from app.services import tts_service

    monkeypatch.setattr(
        tts_service,
        "sintetizar_texto",
        MagicMock(
            return_value=TTSResult(
                audio_path=None,
                texto_visible="Texto fallback",
                modelo="es_ES-davefx-medium.onnx",
                generado=False,
            )
        ),
    )

    caso_id = seeded_db["caso"].id
    ini = client.post(
        f"/api/v1/entrevistas/{caso_id}/iniciar",
        json={"modalidad": "voz"},
        headers=auth_headers("especialista"),
    )
    entrevista_id = ini.json()["entrevista_id"]
    pregunta_id = ini.json()["primera_pregunta"]["pregunta_id"]

    turno = client.post(
        f"/api/v1/entrevistas/{entrevista_id}/turnos",
        json={
            "pregunta_id": pregunta_id,
            "respuesta_texto": "Trabajo bien en equipo.",
            "timestamp_inicio": datetime.now(UTC).isoformat(),
        },
        headers=auth_headers("especialista"),
    )
    assert turno.status_code == 201
    sig = turno.json()["siguiente_pregunta"]
    assert sig is not None
    assert sig["texto"]
    assert sig["audio_url"] is None


def test_iniciar_entrevista_texto_no_invoca_tts(
    client, auth_headers, seeded_db, monkeypatch
) -> None:
    """En modalidad texto, no se invoca TTS y audio_url es None."""
    from app.services import tts_service

    mock_tts = MagicMock()
    monkeypatch.setattr(tts_service, "sintetizar_texto", mock_tts)

    caso_id = seeded_db["caso"].id
    resp = client.post(
        f"/api/v1/entrevistas/{caso_id}/iniciar",
        json={"modalidad": "texto"},
        headers=auth_headers("especialista"),
    )
    assert resp.status_code == 201
    assert resp.json()["primera_pregunta"]["audio_url"] is None
    mock_tts.assert_not_called()


def test_endpoint_audio_tts_sirve_wav_y_bloquea_path_traversal(
    client, auth_headers, seeded_db, tmp_path, monkeypatch
) -> None:
    """GET /api/v1/entrevistas/audio/{filename} sirve WAV locales y rechaza rutas inválidas."""
    monkeypatch.setenv("PIPER_OUTPUT_DIR", str(tmp_path))
    wav_file = tmp_path / "tts_test.wav"
    wav_file.write_bytes(b"RIFF\x00\x00\x00\x00WAVEfmt ")

    ok = client.get(
        "/api/v1/entrevistas/audio/tts_test.wav",
        headers=auth_headers("especialista"),
    )
    assert ok.status_code == 200
    assert ok.headers["content-type"].startswith("audio/wav")
    assert ok.content.startswith(b"RIFF")

    missing = client.get(
        "/api/v1/entrevistas/audio/no_existe.wav",
        headers=auth_headers("especialista"),
    )
    assert missing.status_code == 404

    invalid = client.get(
        "/api/v1/entrevistas/audio/secreto.txt",
        headers=auth_headers("especialista"),
    )
    assert invalid.status_code == 400


def test_dockerfile_api_descarga_modelo_piper() -> None:
    """Valida que Dockerfile.api incluya el modelo local Piper en español."""
    dockerfile = (REPO_ROOT / "Dockerfile.api").read_text(encoding="utf-8")
    assert "PIPER_MODEL_PATH" in dockerfile
    assert "es_ES-davefx-medium.onnx" in dockerfile
