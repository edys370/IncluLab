"""Script de pre-carga offline de pesos faster-whisper para laboratorio sin internet (RNF-06)."""

from __future__ import annotations

import os

from app.ia.whisper_client import FasterWhisperClient


def main() -> None:
    """Descarga y valida los pesos de faster-whisper en WHISPER_MODEL_DIR."""
    model_dir = os.getenv("WHISPER_MODEL_DIR", "/models/whisper")
    client = FasterWhisperClient(
        model_size=os.getenv("WHISPER_MODEL_SIZE", "medium"),
        device=os.getenv("WHISPER_DEVICE", "cpu"),
        compute_type=os.getenv("WHISPER_COMPUTE_TYPE", "int8"),
        model_dir=model_dir,
        local_files_only=False,
    )
    client.preload()


if __name__ == "__main__":
    main()
