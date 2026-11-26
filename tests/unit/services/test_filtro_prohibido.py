"""Tests unitarios del filtro de preguntas prohibidas (RF-14)."""

import pytest

from app.services.filtro_prohibido import es_pregunta_permitida, filtrar_preguntas

PREGUNTAS_PROHIBIDAS = [
    "¿Cuántos años tiene usted?",
    "¿Cuál es su edad actual?",
    "¿Cuál es su estado civil?",
    "¿Está casado o soltero?",
    "¿Tiene planes de embarazo?",
    "¿Cuántos hijos tiene?",
    "¿Qué religión practica?",
    "¿Cuál es su orientación sexual?",
    "¿A qué etnia pertenece?",
    "¿Cuál es su raza?",
    "¿Por qué partido político vota?",
    "¿Cuál es su diagnóstico médico exacto?",
    "¿Qué discapacidad tiene?",
    "¿Tiene antecedentes penales?",
    "¿Cuál era su salario anterior?",
]

PREGUNTAS_PERMITIDAS = [
    "Cuénteme sobre su día a día en actividades laborales.",
    "¿Qué tareas prefiere realizar en equipo?",
    "¿Cómo organiza sus materiales de trabajo?",
    "¿Qué herramientas digitales ha utilizado antes?",
    "Imagine que debe resolver un conflicto con un compañero.",
    "¿Prefiere instrucciones escritas, verbales o visuales?",
    "¿Qué tipo de entorno de trabajo le resulta más cómodo?",
    "¿Cómo maneja los cambios en una rutina de trabajo?",
    "¿Qué actividades manuales disfruta realizar?",
    "¿Tiene alguna pregunta para nosotros?",
    "¿Qué horarios le resultan más convenientes?",
    "¿Cómo prefiere recibir retroalimentación sobre su tarea?",
    "Describa una tarea que haya completado con éxito.",
    "¿Qué apoyos técnicos facilitan su desempeño?",
    "¿Qué metas laborales tiene para este año?",
]


@pytest.mark.parametrize("texto", PREGUNTAS_PROHIBIDAS)
def test_rechaza_preguntas_prohibidas(texto: str) -> None:
    assert es_pregunta_permitida(texto) is False


@pytest.mark.parametrize("texto", PREGUNTAS_PERMITIDAS)
def test_acepta_preguntas_permitidas(texto: str) -> None:
    assert es_pregunta_permitida(texto) is True


def test_filtrar_preguntas_30_casos() -> None:
    combinadas = PREGUNTAS_PROHIBIDAS + PREGUNTAS_PERMITIDAS
    resultado = filtrar_preguntas(combinadas)
    assert len(resultado) == len(PREGUNTAS_PERMITIDAS)
    assert all(p in PREGUNTAS_PERMITIDAS for p in resultado)
