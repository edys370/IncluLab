"""Tests unitarios para FichaFuncional, FactorEntorno e InteresLaboral (RF-06..RF-11)."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from app.models.caso import Caso
from app.models.enums import TipoFactorEntorno, TipoInteresLaboral
from app.models.ficha import FactorEntorno, FichaFuncional, InteresLaboral
from app.models.usuario import Usuario


def test_crear_ficha_cif_con_calificadores_cero_a_cuatro(
    session: Session,
    caso_registrado: Caso,
    usuario_especialista: Usuario,
) -> None:
    """Persiste ficha funcional con códigos CIF y calificadores en rango 0-4 (RF-06)."""
    codigos = [
        {"codigo": "d450", "calificador": 0, "descripcion": "Andar"},
        {"codigo": "b210", "calificador": 2, "descripcion": "Funciones visuales"},
        {"codigo": "d160", "calificador": 4, "descripcion": "Centrar la atención"},
    ]
    ficha = FichaFuncional(
        caso_id=caso_registrado.id,
        datos={"codigos_cif": codigos, "observaciones": "Evaluación inicial"},
        created_by=usuario_especialista.id,
    )
    session.add(ficha)
    session.flush()
    session.refresh(ficha)

    assert ficha.id is not None
    assert ficha.version == 1
    assert ficha.caso_id == caso_registrado.id
    assert len(ficha.datos["codigos_cif"]) == 3
    for item in ficha.datos["codigos_cif"]:
        assert 0 <= item["calificador"] <= 4


def test_ficha_funcional_versionado_incremental(
    session: Session,
    caso_registrado: Caso,
    usuario_especialista: Usuario,
) -> None:
    """Permite múltiples versiones de ficha funcional para un mismo caso (RF-10)."""
    v1 = FichaFuncional(
        caso_id=caso_registrado.id,
        version=1,
        datos={"codigos_cif": [{"codigo": "d450", "calificador": 3}]},
        created_by=usuario_especialista.id,
    )
    v2 = FichaFuncional(
        caso_id=caso_registrado.id,
        version=2,
        datos={"codigos_cif": [{"codigo": "d450", "calificador": 2}]},
        created_by=usuario_especialista.id,
    )
    session.add_all([v1, v2])
    session.flush()

    assert v1.version == 1
    assert v2.version == 2
    assert v1.id != v2.id


@pytest.mark.parametrize(
    ("tipo", "codigo", "descripcion"),
    [
        (TipoFactorEntorno.FACILITADOR, "e115", "Productos y tecnología de apoyo"),
        (TipoFactorEntorno.BARRERA, "e150", "Barreras arquitectónicas en acceso"),
    ],
)
def test_factor_entorno_facilitador_y_barrera(
    session: Session,
    ficha_base: FichaFuncional,
    tipo: TipoFactorEntorno,
    codigo: str,
    descripcion: str,
) -> None:
    """Registra factores del entorno como facilitador o barrera (RF-08)."""
    factor = FactorEntorno(
        ficha_id=ficha_base.id,
        codigo=codigo,
        tipo=tipo,
        descripcion=descripcion,
    )
    session.add(factor)
    session.flush()
    session.refresh(factor)

    assert factor.id is not None
    assert factor.ficha_id == ficha_base.id
    assert factor.tipo == tipo
    assert factor.codigo == codigo


@pytest.mark.parametrize(
    ("tipo", "contenido", "transcript"),
    [
        (TipoInteresLaboral.VOZ, "/audio/interes_01.wav", "Prefiero trabajo en oficina"),
        (TipoInteresLaboral.TEXTO, "Atención al cliente y archivo digital", None),
        (TipoInteresLaboral.PICTOGRAMA, "pictograma:computadora_oficina", None),
    ],
)
def test_interes_laboral_multimodal(
    session: Session,
    ficha_base: FichaFuncional,
    tipo: TipoInteresLaboral,
    contenido: str,
    transcript: str | None,
) -> None:
    """Registra intereses laborales en modalidad voz, texto o pictograma (RF-09)."""
    interes = InteresLaboral(
        ficha_id=ficha_base.id,
        tipo=tipo,
        contenido=contenido,
        transcript=transcript,
    )
    session.add(interes)
    session.flush()
    session.refresh(interes)

    assert interes.id is not None
    assert interes.tipo == tipo
    assert interes.contenido == contenido
    assert interes.transcript == transcript
    assert interes.timestamp is not None
