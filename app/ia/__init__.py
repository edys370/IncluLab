"""Módulo de IA local (Ollama, faster-whisper, Piper TTS) y prompts versionados."""

from app.ia.ollama_client import OllamaClient, OllamaError, OllamaResponse, OllamaTimeoutError
from app.ia.piper_client import PiperError, PiperTTSClient, TTSResult
from app.ia.whisper_client import (
    FasterWhisperClient,
    TranscriptResult,
    TranscriptSegment,
    WhisperError,
)

__all__ = [
    "FasterWhisperClient",
    "OllamaClient",
    "OllamaError",
    "OllamaResponse",
    "OllamaTimeoutError",
    "PiperError",
    "PiperTTSClient",
    "TTSResult",
    "TranscriptResult",
    "TranscriptSegment",
    "WhisperError",
]
