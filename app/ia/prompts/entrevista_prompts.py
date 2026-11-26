"""Prompts versionados para entrevista simulada adaptativa (RF-12, RF-14, RF-16, RNF-19, RNF-20)."""

from __future__ import annotations

from typing import Dict, List

PROMPT_VERSION = "1.0.0"

FASES_VALIDAS = ("apertura", "experiencia", "situaciones", "cierre")

TEMAS_PROHIBIDOS = (
    "diagnóstico médico o psiquiátrico",
    "historial clínico privado",
    "estado civil, embarazo o planes familiares",
    "religión, etnia u orientación sexual",
    "afiliación política o sindical",
    "situación socioeconómica familiar",
)


def build_entrevista_pregunta_prompt(
    *,
    fase: str,
    modalidad: str,
    contexto_ficha: Dict[str, object],
    historial_resumen: List[str],
) -> str:
    """Construye prompt en español (Ecuador) para adaptar pregunta según fase y modalidad."""
    if fase not in FASES_VALIDAS:
        raise ValueError(f"Fase inválida '{fase}'. Debe ser una de {FASES_VALIDAS}.")

    estilo = (
        "Usa frases cortas, concretas y vocabulario cotidiano de Ecuador (lectura fácil)."
        if modalidad == "lectura_facil"
        else "Usa lenguaje claro, respetuoso y vocabulario cotidiano de Ecuador."
    )
    prohibidos = "; ".join(TEMAS_PROHIBIDOS)
    resumen_previo = "\n".join(f"- {item}" for item in historial_resumen) or "Sin turnos previos."

    return (
        f"[PROMPT_VERSION={PROMPT_VERSION}]\n"
        "Eres un asistente de orientación laboral inclusiva en Ecuador.\n"
        f"Fase actual de la entrevista: {fase}.\n"
        f"Modalidad: {modalidad}. {estilo}\n"
        f"REGLA ESTRICTA (RF-14): Está prohibido preguntar sobre: {prohibidos}.\n"
        "No evalúes fluidez verbal, velocidad del habla ni contacto visual (RNF-09).\n"
        f"Contexto funcional relevante: {contexto_ficha}\n"
        f"Resumen de turnos anteriores:\n{resumen_previo}\n"
        "Formula UNA sola pregunta breve y pertinente para la fase actual."
    )


def build_entrevista_resumen_prompt(
    *,
    pregunta: str,
    respuesta: str,
) -> str:
    """Construye prompt para resumir un turno enlazando una cita textual obligatoria (RF-16)."""
    return (
        f"[PROMPT_VERSION={PROMPT_VERSION}]\n"
        "Resume la respuesta laboral de la persona evaluada en español (Ecuador).\n"
        "REGLAS OBLIGATORIAS:\n"
        "1. Incluye exactamente una cita textual breve extraída literalmente de la respuesta.\n"
        "2. NO evalúes fluidez verbal, dicción, muletillas ni contacto visual (RNF-09).\n"
        "3. Devuelve JSON válido con las claves: {\"resumen\": \"...\", \"cita\": \"...\"}.\n\n"
        f"Pregunta: {pregunta}\n"
        f"Respuesta: {respuesta}\n"
    )
