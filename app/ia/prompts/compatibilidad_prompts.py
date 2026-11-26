"""Prompts versionados para explicar compatibilidad laboral sin variables protegidas (RF-33, RF-35, RNF-09)."""

from __future__ import annotations

from typing import Any, Dict, List

PROMPT_VERSION = "1.0.0"

VARIABLES_PROTEGIDAS = ("edad", "sexo", "tipo_discapacidad", "etnia")


def sanitize_protected_variables(data: Dict[str, Any]) -> Dict[str, Any]:
    """Elimina variables protegidas antes de construir cualquier prompt o cálculo (RF-35)."""
    return {k: v for k, v in data.items() if k not in VARIABLES_PROTEGIDAS}


def build_compatibilidad_explicacion_prompt(
    *,
    puesto_nombre: str,
    puntaje: int,
    desglose: Dict[str, Any],
    brechas: List[Dict[str, Any]],
    ajustes_sugeridos: List[Dict[str, Any]],
) -> str:
    """Construye prompt para explicar brechas y ajustes razonables del puntaje calculado."""
    desglose_limpio = sanitize_protected_variables(desglose)
    return (
        f"[PROMPT_VERSION={PROMPT_VERSION}]\n"
        "Explica en español claro (Ecuador) el resultado de compatibilidad laboral.\n"
        f"Puesto evaluado: {puesto_nombre}\n"
        f"Puntaje determinista: {puntaje}/100\n"
        f"Desglose funcional: {desglose_limpio}\n"
        f"Brechas detectadas: {brechas}\n"
        f"Ajustes razonables sugeridos: {ajustes_sugeridos}\n"
        "No menciones edad, sexo, etnia ni diagnósticos."
    )
