"""Tests unitarios para Puesto, AjusteRazonable y Compatibilidad (RF-29..RF-35)."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy.orm import Session

from app.models.enums import VARIABLES_PROTEGIDAS, EstadoPuesto
from app.models.perfil import PerfilFuncional
from app.models.puesto import AjusteRazonable, Compatibilidad, Puesto


def test_crear_puesto_y_ajuste_razonable(session: Session) -> None:
    """Crea un puesto del catálogo y un ajuste razonable JAN (RF-29..RF-31)."""
    puesto = Puesto(
        codigo=f"PUE-{uuid4().hex[:6].upper()}",
        nombre="Auxiliar Administrativo",
        demandas={"movilidad": 2, "atencion": 3, "comunicacion": 3},
        condiciones_entorno={"iluminacion": "estandar", "ruido_max_db": 60},
        fuente="O*NET / Catálogo Nacional",
        estado=EstadoPuesto.ACTIVO,
    )
    ajuste = AjusteRazonable(
        dimension="atencion",
        limitacion="Distracción ante ruido ambiental",
        descripcion="Auriculares con cancelación de ruido y lista de tareas visual.",
        costo_estimado="bajo",
        referencia="JAN-AT-04",
    )
    session.add_all([puesto, ajuste])
    session.flush()
    session.refresh(puesto)
    session.refresh(ajuste)

    assert puesto.id is not None
    assert puesto.estado == EstadoPuesto.ACTIVO
    assert puesto.version == 1
    assert ajuste.id is not None
    assert ajuste.activo is True


def test_crear_compatibilidad_con_puntaje_desglose_y_con_ajustes(
    session: Session,
    perfil_aprobado: PerfilFuncional,
) -> None:
    """Persiste compatibilidad con puntaje 0-100, con_ajustes bool y desglose (RF-32..RF-35)."""
    puesto = Puesto(
        codigo=f"PUE-{uuid4().hex[:6].upper()}",
        nombre="Operador de Archivo Digital",
        demandas={"movilidad": 2, "comunicacion": 3},
        estado=EstadoPuesto.ACTIVO,
    )
    session.add(puesto)
    session.flush()

    desglose = {
        "movilidad": {"perfil": 3, "demanda": 2, "match": 100},
        "comunicacion": {"perfil": 4, "demanda": 3, "match": 100},
    }
    assert VARIABLES_PROTEGIDAS.isdisjoint(desglose.keys())

    compat = Compatibilidad(
        perfil_id=perfil_aprobado.id,
        puesto_id=puesto.id,
        puntaje=92,
        con_ajustes=True,
        desglose=desglose,
        brechas=[{"dimension": "ritmo", "diferencia": 1}],
        ajustes_sugeridos=[{"codigo": "JAN-01", "descripcion": "Pausas activas"}],
    )
    session.add(compat)
    session.flush()
    session.refresh(compat)

    assert compat.id is not None
    assert 0 <= compat.puntaje <= 100
    assert compat.con_ajustes is True
    assert compat.desglose == desglose
    assert compat.creado_en is not None
