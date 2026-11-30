"""Tests unitarios de ficha_service (RF-06..RF-11)."""

import pytest

from app.core.errors import InclulabError
from app.schemas.ficha import (
    FactorEntornoSchema,
    FichaUpdateRequest,
    InteresLaboralSchema,
)
from app.services import ficha_service


def test_obtener_ficha_inexistente_lanza_404(session, seeded_db) -> None:
    esp = seeded_db["especialista"]
    caso = seeded_db["caso"]

    with pytest.raises(InclulabError) as exc_info:
        ficha_service.obtener_ficha(session, caso.id, esp)
    assert exc_info.value.status_code == 404
    assert exc_info.value.code == "ficha_no_encontrada"


def test_actualizar_y_obtener_ficha_cif_con_versionado_entorno_e_intereses(
    session, seeded_db
) -> None:
    esp = seeded_db["especialista"]
    caso = seeded_db["caso"]

    # Calificador fuera de rango 0..4 lanza 400
    with pytest.raises(InclulabError) as exc_cal:
        ficha_service.actualizar_ficha(
            session,
            caso.id,
            FichaUpdateRequest(
                datos={"cif_codes": {"d450": 5}},
                factores_entorno=[],
                intereses=[],
            ),
            esp,
        )
    assert exc_cal.value.status_code == 400
    assert exc_cal.value.code == "calificador_invalido"

    # Versión 1
    v1 = ficha_service.actualizar_ficha(
        session,
        caso.id,
        FichaUpdateRequest(
            datos={"cif_codes": {"d450": 1, "b140": 2}},
            factores_entorno=[
                FactorEntornoSchema(
                    codigo="e115",
                    tipo="facilitador",
                    descripcion="Uso de ayudas técnicas",
                )
            ],
            intereses=[
                InteresLaboralSchema(
                    tipo="texto",
                    contenido="Atención al cliente",
                )
            ],
        ),
        esp,
    )
    assert v1.version == 1
    assert v1.datos["cif_codes"]["d450"] == 1
    assert len(v1.factores_entorno) == 1
    assert v1.factores_entorno[0].tipo == "facilitador"
    assert len(v1.intereses) == 1
    assert v1.intereses[0].contenido == "Atención al cliente"

    # Versión 2 (inmutable)
    v2 = ficha_service.actualizar_ficha(
        session,
        caso.id,
        FichaUpdateRequest(
            datos={"cif_codes": {"d450": 0, "d440": 1}},
            factores_entorno=[
                FactorEntornoSchema(
                    codigo="e250",
                    tipo="barrera",
                    descripcion="Ruido elevado en oficina",
                )
            ],
            intereses=[
                InteresLaboralSchema(
                    tipo="voz",
                    contenido="Trabajo en archivo",
                    transcript="Me gustaría trabajar organizando documentos",
                )
            ],
        ),
        esp,
    )
    assert v2.version == 2
    assert v2.ficha_id != v1.ficha_id

    actual = ficha_service.obtener_ficha(session, caso.id, esp)
    assert actual.version == 2
    assert actual.factores_entorno[0].codigo == "e250"
    assert actual.factores_entorno[0].tipo == "barrera"
    assert actual.intereses[0].tipo == "voz"
    assert actual.intereses[0].transcript == "Me gustaría trabajar organizando documentos"

    versiones = ficha_service.listar_versiones(session, caso.id, esp)
    assert [v.version for v in versiones] == [2, 1]


def test_buscar_cif_caminar_devuelve_d450(session) -> None:
    resultados = ficha_service.buscar_cif(session, "caminar")
    codigos = [r.codigo for r in resultados]
    assert "d450" in codigos

    assert ficha_service.buscar_cif(session, "   ") == []
