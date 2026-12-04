"""Tests TDD de compatibilidad multiplataforma (macOS/Linux + Windows PowerShell) del Makefile."""

from __future__ import annotations

import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]


def test_makefile_soporta_windows_powershell_y_mac() -> None:
    """Valida que Makefile tenga apartado Windows/PowerShell y apartado macOS/Linux."""
    makefile = (REPO_ROOT / "Makefile").read_text(encoding="utf-8")
    assert "ifeq ($(OS),Windows_NT)" in makefile
    assert "powershell.exe" in makefile
    assert ".SHELLFLAGS" in makefile
    assert "New-Item" in makefile
    assert "Start-Sleep" in makefile
    assert "SHELL := /bin/bash" in makefile


def test_makefile_help_funciona_en_mac() -> None:
    """Valida que `make help` ejecute sin errores y liste los targets principales."""
    proc = subprocess.run(
        ["make", "-f", str(REPO_ROOT / "Makefile"), "help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    for target in ("init-secrets", "up", "down", "status", "logs", "seed", "backup", "test", "cov"):
        assert target in proc.stdout


def test_readme_documenta_uso_mac_y_windows_powershell() -> None:
    """Valida que README.md documente el uso en macOS/Linux y Windows PowerShell."""
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "PowerShell" in readme
    assert "Windows" in readme
    assert "macOS" in readme
