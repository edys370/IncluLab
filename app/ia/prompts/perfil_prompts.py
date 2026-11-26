"""Prompts versionados para borrador en lenguaje claro del perfil funcional-laboral (RF-26, RF-27)."""

from __future__ import annotations

from typing import Any, Dict, List

PROMPT_VERSION = "1.0.0"


def build_perfil_borrador_prompt(
    *,
    dimensiones_con_trazabilidad: Dict[str, Any],
    factores_entorno: List[Dict[str, str]],
    intereses: List[Dict[str, str]],
) -> str:
    """Genera prompt para redactar borrador claro y trazable sin sesgos (RNF-09, RNF-20)."""
    return (
        f"[PROMPT_VERSION={PROMPT_VERSION}]\n"
        "Redacta un borrador en español claro (Ecuador) del perfil funcional-laboral.\n"
        "REGLAS:\n"
        "1. Describe capacidades, apoyos necesarios y preferencias laborales en tono objetivo.\n"
        "2. Mantén trazabilidad explícita a la fuente (CIF, entrevista o estación) de cada afirmación.\n"
        "3. No incluyas etiquetas médicas ni variables protegidas (edad, sexo, etnia, tipo de discapacidad).\n\n"
        f"Dimensiones con trazabilidad: {dimensiones_con_trazabilidad}\n"
        f"Factores del entorno (facilitadores/barreras): {factores_entorno}\n"
        f"Intereses laborales expresados: {intereses}\n"
    )
