"""Filtro de preguntas prohibidas en entrevistas simuladas (RF-14, RNF-09)."""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import TypeVar

T = TypeVar("T")

_PATRONES_PROHIBIDOS = [
    r"\bcu[aá]ntos a[nñ]os\b",
    r"\bedad\b",
    r"\bestado civil\b",
    r"\bcasad[oa]\b",
    r"\bsolter[oa]\b",
    r"\bembaraz",
    r"\bhijos?\b",
    r"\breligi[oó]n\b",
    r"\borientaci[oó]n sexual\b",
    r"\betnia\b",
    r"\braza\b",
    r"\bpartido pol[ií]tico\b",
    r"\bdiagn[oó]stico m[eé]dico\b",
    r"\bqu[eé] discapacidad\b",
    r"\bantecedentes penales\b",
    r"\bsalario anterior\b",
]

_REGEX_PROHIBIDO = re.compile("|".join(_PATRONES_PROHIBIDOS), re.IGNORECASE)


def es_pregunta_permitida(texto: str) -> bool:
    """Retorna True si la pregunta no contiene términos prohibidos/discriminatorios."""
    if not texto or not texto.strip():
        return False
    return _REGEX_PROHIBIDO.search(texto) is None


def filtrar_preguntas(preguntas: Iterable[T]) -> list[T]:
    """Filtra una colección de preguntas (strings u objetos con texto_original/texto)."""
    permitidas: list[T] = []
    for p in preguntas:
        texto = (
            p
            if isinstance(p, str)
            else getattr(p, "texto_original", getattr(p, "texto", ""))
        )
        if es_pregunta_permitida(texto):
            permitidas.append(p)
    return permitidas
