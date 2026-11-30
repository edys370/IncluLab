"""Servicio de respaldo cifrado y restauración de base de datos (RNF-16)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

from app.core.errors import InclulabError


def _latest_gpg_file(backup_path: Path) -> str | None:
    if not backup_path.exists():
        return None
    archivos = sorted(backup_path.glob("*.gpg"), reverse=True)
    return str(archivos[0]) if archivos else None


def ejecutar_respaldo(
    backup_dir: str | Path = "/backup",
    script_path: str | Path = "scripts/backup.sh",
) -> dict[str, Any]:
    """Ejecuta el script de respaldo pg_dump + GPG y retorna metadata del archivo."""
    script = Path(script_path)
    if not script.exists():
        raise InclulabError(
            "backup_script_no_encontrado",
            f"Script de respaldo no encontrado: {script}",
            404,
        )

    backup_path = Path(backup_dir)
    env = {**os.environ, "BACKUP_DIR": str(backup_path)}

    try:
        result = subprocess.run(
            ["sh", str(script)],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise InclulabError(
            "backup_fallido",
            f"Error al invocar el script de respaldo: {exc}",
            500,
        ) from exc

    if result.returncode != 0:
        detalle = result.stderr.strip() or result.stdout.strip() or "codigo != 0"
        raise InclulabError(
            "backup_fallido",
            f"Error ejecutando respaldo: {detalle}",
            500,
        )

    return {
        "status": "ok",
        "backup_dir": str(backup_path),
        "archivo": _latest_gpg_file(backup_path),
        "stdout": result.stdout.strip(),
    }


def restaurar_respaldo(
    archivo_respaldo: str | Path,
    passphrase_file: str | Path | None = None,
) -> dict[str, Any]:
    """Descifra y restaura un archivo de respaldo GPG validando precondiciones."""
    archivo = Path(archivo_respaldo)
    if not archivo.exists():
        raise InclulabError(
            "respaldo_no_encontrado",
            f"Archivo de respaldo no encontrado: {archivo}",
            404,
        )

    cmd = ["gpg", "--batch", "--yes"]
    if passphrase_file is not None:
        pass_path = Path(passphrase_file)
        if not pass_path.exists():
            raise InclulabError(
                "passphrase_no_encontrada",
                f"Archivo de passphrase no encontrado: {pass_path}",
                404,
            )
        cmd.extend(["--passphrase-file", str(pass_path)])
    cmd.extend(["-d", str(archivo)])

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise InclulabError(
            "restauracion_fallida",
            f"Error al ejecutar restauración: {exc}",
            500,
        ) from exc

    if result.returncode != 0:
        detalle = result.stderr.strip() or result.stdout.strip() or "codigo != 0"
        raise InclulabError(
            "restauracion_fallida",
            f"Error restaurando respaldo: {detalle}",
            500,
        )

    return {
        "status": "ok",
        "archivo": str(archivo),
        "restaurado": True,
    }
