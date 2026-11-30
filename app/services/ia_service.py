"""Servicio de IA local vía Ollama con trazabilidad y fallback seguro (RF-13, RF-16, RNF-15)."""

from __future__ import annotations

import json
import re

from app.ia.ollama_client import OllamaClient, OllamaError
from app.ia.prompts.entrevista_prompts import (
    PROMPT_VERSION as ENTREVISTA_PROMPT_VERSION,
)
from app.ia.prompts.entrevista_prompts import (
    build_entrevista_resumen_prompt,
)
from app.ia.prompts.perfil_prompts import (
    PROMPT_VERSION as PERFIL_PROMPT_VERSION,
)
from app.ia.prompts.perfil_prompts import (
    build_perfil_borrador_prompt,
)


def _extraer_cita(respuesta: str) -> str:
    texto = respuesta.strip()
    if not texto:
        return ""
    palabras = texto.split()
    return " ".join(palabras[:12])


def resumir_respuesta(
    pregunta: str,
    respuesta: str,
    client: OllamaClient | None = None,
) -> dict[str, str]:
    """Genera resumen con cita textual sin evaluar fluidez ni contacto visual."""
    respuesta_limpia = (respuesta or "").strip()
    if not respuesta_limpia:
        return {"resumen": "Sin respuesta registrada.", "cita": "", "modelo": "manual"}

    prompt = build_entrevista_resumen_prompt(pregunta=pregunta, respuesta=respuesta_limpia)
    ollama = client or OllamaClient()
    try:
        resp = ollama.generate(
            prompt,
            prompt_version=ENTREVISTA_PROMPT_VERSION,
            format_json=True,
        )
        data = json.loads(resp.text)
        resumen = str(data.get("resumen") or "").strip()
        cita = str(data.get("cita") or "").strip() or _extraer_cita(respuesta_limpia)
        if resumen:
            return {
                "resumen": resumen,
                "cita": cita,
                "modelo": resp.model,
                "prompt_version": resp.prompt_version,
            }
    except (OllamaError, json.JSONDecodeError, ValueError, TypeError):
        pass

    cita = _extraer_cita(respuesta_limpia)
    resumen_fallback = re.sub(r"\s+", " ", respuesta_limpia)[:240]
    return {
        "resumen": f"Evidencia reportada: {resumen_fallback}",
        "cita": cita,
        "modelo": "fallback_determinista",
        "prompt_version": ENTREVISTA_PROMPT_VERSION,
    }


def generar_borrador_perfil(
    codigo_seudonimo: str,
    dimensiones: dict,
    factores_entorno: list[dict[str, str]] | None = None,
    intereses: list[dict[str, str]] | None = None,
    client: OllamaClient | None = None,
) -> str:
    """Genera texto borrador en lenguaje claro a partir de las dimensiones integradas (RF-27)."""
    prompt = build_perfil_borrador_prompt(
        dimensiones_con_trazabilidad=dimensiones,
        factores_entorno=factores_entorno or [],
        intereses=intereses or [],
    )
    ollama = client or OllamaClient()
    try:
        resp = ollama.generate(prompt, prompt_version=PERFIL_PROMPT_VERSION)
        if resp.text.strip():
            return resp.text.strip()
    except OllamaError:
        pass

    partes = [
        f"Perfil funcional-laboral del caso {codigo_seudonimo}.",
        f"Dimensiones evaluadas: {', '.join(sorted(dimensiones.keys())) or 'pendientes'}.",
    ]
    return " ".join(partes)
