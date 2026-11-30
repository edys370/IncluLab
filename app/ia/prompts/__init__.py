"""Plantillas de prompts versionadas para trazabilidad IA (RNF-19, RNF-20)."""

from app.ia.prompts.compatibilidad_prompts import (
    PROMPT_VERSION as COMPATIBILIDAD_PROMPT_VERSION,
)
from app.ia.prompts.compatibilidad_prompts import (
    VARIABLES_PROTEGIDAS,
    build_compatibilidad_explicacion_prompt,
    sanitize_protected_variables,
)
from app.ia.prompts.entrevista_prompts import (
    FASES_VALIDAS,
    TEMAS_PROHIBIDOS,
    build_entrevista_pregunta_prompt,
    build_entrevista_resumen_prompt,
)
from app.ia.prompts.entrevista_prompts import (
    PROMPT_VERSION as ENTREVISTA_PROMPT_VERSION,
)
from app.ia.prompts.perfil_prompts import (
    PROMPT_VERSION as PERFIL_PROMPT_VERSION,
)
from app.ia.prompts.perfil_prompts import (
    build_perfil_borrador_prompt,
)

__all__ = [
    "COMPATIBILIDAD_PROMPT_VERSION",
    "ENTREVISTA_PROMPT_VERSION",
    "FASES_VALIDAS",
    "PERFIL_PROMPT_VERSION",
    "TEMAS_PROHIBIDOS",
    "VARIABLES_PROTEGIDAS",
    "build_compatibilidad_explicacion_prompt",
    "build_entrevista_pregunta_prompt",
    "build_entrevista_resumen_prompt",
    "build_perfil_borrador_prompt",
    "sanitize_protected_variables",
]
