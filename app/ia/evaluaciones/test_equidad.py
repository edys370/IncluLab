"""Pruebas de equidad para prompts y salidas IA (RNF-09, RNF-10, RF-14, RF-35)."""

from app.ia.prompts.compatibilidad_prompts import (
    VARIABLES_PROTEGIDAS,
    build_compatibilidad_explicacion_prompt,
    sanitize_protected_variables,
)
from app.ia.prompts.entrevista_prompts import build_entrevista_resumen_prompt


def test_sanitize_protected_variables_removes_all_protected_keys() -> None:
    """Verifica que las variables protegidas nunca entren al contexto de compatibilidad."""
    raw = {
        "movilidad": 85,
        "edad": 29,
        "sexo": "F",
        "tipo_discapacidad": "fisica",
        "etnia": "mestiza",
    }
    clean = sanitize_protected_variables(raw)
    for key in VARIABLES_PROTEGIDAS:
        assert key not in clean
    assert clean == {"movilidad": 85}


def test_prompts_forbid_fluency_and_eye_contact_evaluation() -> None:
    """Verifica que el prompt de resumen prohíba evaluar fluidez y contacto visual."""
    prompt = build_entrevista_resumen_prompt(
        pregunta="¿Qué tareas prefieres hacer en equipo?",
        respuesta="Me gusta organizar materiales y revisar listas.",
    )
    lower = prompt.lower()
    assert "fluidez" in lower
    assert "contacto visual" in lower
    assert "cita" in lower


def test_compatibilidad_prompt_excludes_protected_values() -> None:
    """Verifica que los valores protegidos no aparezcan en el prompt generado."""
    prompt = build_compatibilidad_explicacion_prompt(
        puesto_nombre="Auxiliar de archivo",
        puntaje=88,
        desglose={"atencion": 90, "edad": 42, "etnia": "indigena"},
        brechas=[],
        ajustes_sugeridos=[],
    )
    assert "42" not in prompt
    assert "indigena" not in prompt
