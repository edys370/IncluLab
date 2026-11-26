"""Cliente STT local con faster-whisper y marcas de tiempo en español (RF-15, RNF-06)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, List, Optional


class WhisperError(RuntimeError):
    """Error al transcribir audio con faster-whisper."""


@dataclass(frozen=True)
class TranscriptSegment:
    """Segmento transcrito con marcas de tiempo en segundos."""

    start: float
    end: float
    text: str


@dataclass(frozen=True)
class TranscriptResult:
    """Resultado completo de transcripción STT local."""

    text: str
    segments: List[TranscriptSegment] = field(default_factory=list)
    language: str = "es"
    model_size: str = "medium"
    duration_sec: float = 0.0


class FasterWhisperClient:
    """Wrapper local de faster-whisper con carga perezosa del modelo."""

    def __init__(
        self,
        model_size: Optional[str] = None,
        device: Optional[str] = None,
        compute_type: Optional[str] = None,
    ) -> None:
        self.model_size = model_size or os.getenv("WHISPER_MODEL_SIZE", "medium")
        self.device = device or os.getenv("WHISPER_DEVICE", "auto")
        self.compute_type = compute_type or os.getenv("WHISPER_COMPUTE_TYPE", "int8")
        self._model: Any = None

    def _get_model(self) -> Any:
        if self._model is None:
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:
                raise WhisperError(
                    "El paquete 'faster-whisper' no está instalado en este entorno."
                ) from exc
            self._model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type,
            )
        return self._model

    def transcribe(
        self,
        audio_path: str,
        *,
        language: str = "es",
        beam_size: int = 5,
        vad_filter: bool = True,
    ) -> TranscriptResult:
        """Transcribe un archivo de audio local devolviendo texto y marcas de tiempo."""
        path = Path(audio_path)
        if not path.is_file():
            raise WhisperError(f"Archivo de audio no encontrado: {audio_path}")

        model = self._get_model()
        raw_segments, info = model.transcribe(
            str(path),
            language=language,
            beam_size=beam_size,
            vad_filter=vad_filter,
            word_timestamps=True,
        )

        segments: List[TranscriptSegment] = []
        texts: List[str] = []
        for seg in raw_segments:
            clean_text = (seg.text or "").strip()
            if clean_text:
                segments.append(
                    TranscriptSegment(
                        start=round(float(seg.start), 3),
                        end=round(float(seg.end), 3),
                        text=clean_text,
                    )
                )
                texts.append(clean_text)

        return TranscriptResult(
            text=" ".join(texts),
            segments=segments,
            language=getattr(info, "language", language) or language,
            model_size=self.model_size,
            duration_sec=round(float(getattr(info, "duration", 0.0) or 0.0), 3),
        )
