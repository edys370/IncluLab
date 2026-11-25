"""Datos semilla iniciales del esquema INCLULAB-AI."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SEED_DIR = Path(__file__).resolve().parent


def load_usuarios_iniciales() -> list[dict[str, Any]]:
    """Carga usuarios iniciales (especialista, coordinador, admin)."""
    with open(SEED_DIR / "usuarios_iniciales.json", encoding="utf-8") as fh:
        data = json.load(fh)
    return data["usuarios"]


def load_datos_minimos() -> dict[str, Any]:
    """Carga casos, preguntas, puestos y ajustes ficticios."""
    with open(SEED_DIR / "datos_minimos.json", encoding="utf-8") as fh:
        return json.load(fh)
