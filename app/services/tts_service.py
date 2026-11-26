"""Servicio TTS local con Piper garantizando texto siempre visible (RF-15, RF-18)."""

from __future__ import annotations

from typing import Optional

from app.ia.piper_client import PiperTTSClient, TTSResult


def sintetizar_texto(
    texto: str,
    client: Optional[PiperTTSClient] = None,
) -> TTSResult:
    """Sintetiza voz localmente con Piper; si falla, retorna solo texto visible."""
    piper = client or PiperTTSClient()
    return piper.synthesize(texto, fallback_solo_texto=True)
