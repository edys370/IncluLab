"""Worker de ejecución puntual de respaldo."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.services import backup_service


def run_once(
    backup_dir: str | Path = "/backup",
    script_path: str | Path = "scripts/backup.sh",
) -> dict[str, Any]:
    """Ejecuta un ciclo único de respaldo delegando a backup_service."""
    return backup_service.ejecutar_respaldo(
        backup_dir=backup_dir,
        script_path=script_path,
    )
