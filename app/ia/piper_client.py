"""Cliente TTS local con Piper garantizando texto siempre visible (RF-15, RF-18, RNF-06)."""

from __future__ import annotations

import os
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


class PiperError(RuntimeError):
    """Error al sintetizar voz con Piper TTS."""


@dataclass(frozen=True)
class TTSResult:
    """Resultado de síntesis TTS: siempre incluye el texto visible además del audio."""

    audio_path: Optional[str]
    texto_visible: str
    modelo: str
    generado: bool


class PiperTTSClient:
    """Cliente local de Piper TTS usando binario CLI sin llamadas externas."""

    def __init__(
        self,
        piper_bin: Optional[str] = None,
        model_path: Optional[str] = None,
        output_dir: Optional[str] = None,
    ) -> None:
        self.piper_bin = piper_bin or os.getenv("PIPER_BIN", "piper")
        self.model_path = model_path or os.getenv(
            "PIPER_MODEL_PATH", "/models/piper/es_ES-davefx-medium.onnx"
        )
        self.output_dir = Path(
            output_dir or os.getenv("PIPER_OUTPUT_DIR", "/tmp/inclulab_tts")
        )

    def synthesize(
        self,
        texto: str,
        *,
        output_filename: Optional[str] = None,
        fallback_solo_texto: bool = True,
    ) -> TTSResult:
        """Sintetiza audio WAV local con Piper; si falla y fallback está activo, retorna solo texto visible."""
        texto_limpio = texto.strip()
        if not texto_limpio:
            raise PiperError("El texto a sintetizar no puede estar vacío.")

        self.output_dir.mkdir(parents=True, exist_ok=True)
        filename = output_filename or f"tts_{uuid.uuid4().hex}.wav"
        target_path = self.output_dir / filename

        cmd = [
            self.piper_bin,
            "--model",
            self.model_path,
            "--output_file",
            str(target_path),
        ]

        try:
            subprocess.run(
                cmd,
                input=texto_limpio,
                text=True,
                capture_output=True,
                check=True,
                timeout=10,
            )
            return TTSResult(
                audio_path=str(target_path),
                texto_visible=texto_limpio,
                modelo=Path(self.model_path).name,
                generado=True,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            if fallback_solo_texto:
                return TTSResult(
                    audio_path=None,
                    texto_visible=texto_limpio,
                    modelo=Path(self.model_path).name,
                    generado=False,
                )
            raise PiperError(f"Error ejecutando Piper TTS: {exc}") from exc
