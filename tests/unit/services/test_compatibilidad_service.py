"""Tests unitarios del motor determinista de compatibilidad (RF-28, RF-32, RF-35)."""

from app.core.errors import InclulabError
from app.models.enums import VARIABLES_PROTEGIDAS
from app.models.perfil import PerfilFuncional
from app.schemas.puesto import CompatibilidadCalcularRequest
from app.services import compatibilidad_service


def test_compatibilidad_determinista_y_excluye_protegidas(session, seeded_db) -> None:
    caso = seeded_db["caso"]
    puesto = seeded_db["puesto"]
    usuario = seeded_db["especialista"]

    perfil = PerfilFuncional(
        caso_id=caso.id,
        version=1,
        dimensiones={
            "atencion": {"valor": 80, "fuente": "ficha_cif"},
            "memoria": {"valor": 60, "fuente": "ficha_cif"},
            "comunicacion": {"valor": 40, "fuente": "entrevista"},
            "edad": 45,
            "sexo": "M",
            "tipo_discapacidad": "auditiva",
            "etnia": "mestizo",
        },
        texto_borrador="Perfil de prueba.",
        aprobado=True,
        aprobado_por=usuario.id,
    )
    session.add(perfil)
    session.commit()

    req = CompatibilidadCalcularRequest(
        perfil_id=perfil.id, puesto_id=puesto.id, con_ajustes=False
    )
    res1 = compatibilidad_service.calcular(db=session, payload=req, usuario=usuario)
    res2 = compatibilidad_service.calcular(db=session, payload=req, usuario=usuario)

    assert res1.puntaje == res2.puntaje
    assert 0 <= res1.puntaje <= 100
    assert set(res1.variables_excluidas) == set(VARIABLES_PROTEGIDAS)
    for var in VARIABLES_PROTEGIDAS:
        assert var not in res1.desglose

    req_ajustes = CompatibilidadCalcularRequest(
        perfil_id=perfil.id, puesto_id=puesto.id, con_ajustes=True
    )
    res_aj = compatibilidad_service.calcular(
        db=session, payload=req_ajustes, usuario=usuario
    )
    assert res_aj.puntaje >= res1.puntaje
    assert len(res_aj.ajustes_sugeridos) >= 1


def test_compatibilidad_bloquea_perfil_no_aprobado(session, seeded_db) -> None:
    caso = seeded_db["caso"]
    puesto = seeded_db["puesto"]
    usuario = seeded_db["especialista"]

    perfil = PerfilFuncional(
        caso_id=caso.id,
        version=1,
        dimensiones={"atencion": {"valor": 80}},
        aprobado=False,
    )
    session.add(perfil)
    session.commit()

    req = CompatibilidadCalcularRequest(
        perfil_id=perfil.id, puesto_id=puesto.id, con_ajustes=False
    )
    try:
        compatibilidad_service.calcular(db=session, payload=req, usuario=usuario)
        raise AssertionError("Debió rechazar perfil no aprobado")
    except InclulabError as exc:
        assert exc.status_code == 403
        assert exc.code == "perfil_no_aprobado"
