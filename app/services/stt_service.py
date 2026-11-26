"""Servicio STT local con faster-whisper y fallback manual (RF-15, RNF-15)."""

from __future__ import annotations

from typing import Optional

from app.ia.whisper_client import FasterWhisperClient, TranscriptResult, WhisperError


def transcribir_audio(
    audio_path: str,
    client: Optional[FasterWhisperClient] = None,
) -> TranscriptResult:
    """Transcribe un archivo de audio local devolviendo marcas de tiempo."""
    whisper = client or FasterWhisperClient()
    try:
        return whisper.transcribe(audio_path, language="es")
    except WhisperError:
        return TranscriptResult(
            text="[Transcripción manual requerida]",
            segments=[],
            language="es",
            model_size=whisper.model_size,
            duration_sec=0.0,
        )
