"""Tests TDD de subida de audio del navegador para transcripción STT en entrevistas (M3)."""

from __future__ import annotations

from pathlib import Path


def test_subir_audio_entrevista_ok(
    client, auth_headers, seeded_db, tmp_path, monkeypatch
) -> None:
    """POST /api/v1/entrevistas/audio guarda el archivo en STT_UPLOAD_DIR y retorna audio_path."""
    monkeypatch.setenv("STT_UPLOAD_DIR", str(tmp_path))

    resp = client.post(
        "/api/v1/entrevistas/audio",
        files={"file": ("respuesta.wav", b"RIFF\x00\x00\x00\x00WAVEfmt ", "audio/wav")},
        headers=auth_headers("especialista"),
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["filename"].endswith(".wav")
    assert data["size_bytes"] > 0
    saved = Path(data["audio_path"])
    assert saved.is_file()
    assert saved.parent == tmp_path.resolve()


def test_subir_audio_extension_invalida_retorna_400(
    client, auth_headers, seeded_db, tmp_path, monkeypatch
) -> None:
    """Rechaza archivos con extensión no permitida."""
    monkeypatch.setenv("STT_UPLOAD_DIR", str(tmp_path))

    resp = client.post(
        "/api/v1/entrevistas/audio",
        files={"file": ("notas.txt", b"hola", "text/plain")},
        headers=auth_headers("especialista"),
    )
    assert resp.status_code == 400


def test_subir_audio_vacio_retorna_400(
    client, auth_headers, seeded_db, tmp_path, monkeypatch
) -> None:
    """Rechaza archivos de audio vacíos."""
    monkeypatch.setenv("STT_UPLOAD_DIR", str(tmp_path))

    resp = client.post(
        "/api/v1/entrevistas/audio",
        files={"file": ("vacio.webm", b"", "audio/webm")},
        headers=auth_headers("especialista"),
    )
    assert resp.status_code == 400


def test_subir_audio_sin_auth_retorna_401(client) -> None:
    """Requiere autenticación para subir audio de entrevista."""
    resp = client.post(
        "/api/v1/entrevistas/audio",
        files={"file": ("respuesta.wav", b"RIFF", "audio/wav")},
    )
    assert resp.status_code == 401
