"""Tests unitarios de perfil_service, puesto_service e informe_service (RF-26..RF-39)."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.core.errors import InclulabError
from app.models.caso import Caso
from app.models.entrevista import Entrevista, EntrevistaTurno
from app.models.enums import EstadoCaso, EstadoInforme, EstadoPuesto
from app.models.estacion import EstacionEjecucion
from app.models.ficha import FichaFuncional
from app.models.perfil import PerfilFuncional
from app.models.puesto import AjusteRazonable
from app.schemas.informe import InformeAprobarRequest
from app.schemas.perfil import PerfilAprobarRequest
from app.schemas.puesto import PuestoCreateRequest
from app.services import ia_service, informe_service, perfil_service, puesto_service


def test_perfil_integracion_fuentes_con_trazabilidad(session, seeded_db, monkeypatch) -> None:
    caso = seeded_db["caso"]
    usuario = seeded_db["especialista"]
    escenario = seeded_db["escenario"]
    estacion = seeded_db["estacion"]

    ficha = FichaFuncional(
        caso_id=caso.id,
        version=1,
        datos={"cif_codes": {"atencion": 1, "memoria": 2}},
        created_by=usuario.id,
    )
    entrevista = Entrevista(caso_id=caso.id, modalidad="estandar", estado="completada")
    session.add_all([ficha, entrevista])
    session.flush()

    pregunta = seeded_db["preguntas"][0]
    turno = EntrevistaTurno(
        entrevista_id=entrevista.id,
        pregunta_id=pregunta.id,
        respuesta_texto="Uso listas diarias.",
        timestamp_inicio=datetime.now(UTC),
    )
    ejecucion = EstacionEjecucion(
        caso_id=caso.id,
        escenario_id=escenario.id,
        estacion_id=estacion.id,
        mediciones={"aciertos": 9},
        estado="completada",
    )
    session.add_all([turno, ejecucion])
    session.commit()

    monkeypatch.setattr(
        ia_service,
        "generar_borrador_perfil",
        lambda codigo_seudonimo, dimensiones: f"Borrador claro para {codigo_seudonimo}",
    )

    perfil = perfil_service.obtener_perfil(db=session, caso_id=caso.id, usuario=usuario)
    assert perfil.caso_id == caso.id
    assert perfil.version == 1
    assert perfil.aprobado is False
    assert perfil.texto_borrador == f"Borrador claro para {caso.codigo_seudonimo}"

    assert perfil.dimensiones["atencion"] == {
        "valor": 80,
        "fuente": "ficha_cif",
        "ficha_version": 1,
    }
    assert perfil.dimensiones["memoria"] == {
        "valor": 60,
        "fuente": "ficha_cif",
        "ficha_version": 1,
    }
    assert perfil.dimensiones["comunicacion_entrevista"] == {
        "valor": 80,
        "fuente": "entrevista",
        "turnos_count": 1,
    }
    assert perfil.dimensiones["desempeno_estacion"] == {
        "valor": 85,
        "fuente": "estacion_jetson",
        "ejecuciones_count": 1,
    }

    # Segunda llamada retorna el perfil ya persistido
    perfil_2 = perfil_service.obtener_perfil(db=session, caso_id=caso.id, usuario=usuario)
    assert perfil_2.perfil_id == perfil.perfil_id


def test_perfil_bloqueo_403_si_faltan_fuentes_y_aprobacion(session, seeded_db, monkeypatch) -> None:
    caso = seeded_db["caso"]
    usuario = seeded_db["especialista"]

    monkeypatch.setattr(
        ia_service,
        "generar_borrador_perfil",
        lambda codigo_seudonimo, dimensiones: "Borrador sin fuentes",
    )

    # Sin fuentes, se crea perfil con dimensiones={} y al intentar aprobar bloquea con 403
    perfil = perfil_service.obtener_perfil(db=session, caso_id=caso.id, usuario=usuario)
    assert perfil.dimensiones == {}

    with pytest.raises(InclulabError) as exc_info:
        perfil_service.aprobar_perfil(
            db=session,
            caso_id=caso.id,
            payload=PerfilAprobarRequest(),
            usuario=usuario,
        )
    assert exc_info.value.status_code == 403
    assert exc_info.value.code == "perfil_no_aprobable"

    # Agregamos dimensiones válidas y aprobamos
    perfil_db = session.get(PerfilFuncional, perfil.perfil_id)
    perfil_db.dimensiones = {"atencion": {"valor": 80, "fuente": "ficha_cif"}}
    session.add(perfil_db)
    session.commit()

    aprobado = perfil_service.aprobar_perfil(
        db=session,
        caso_id=caso.id,
        payload=PerfilAprobarRequest(texto_editado="Texto validado por especialista."),
        usuario=usuario,
    )
    assert aprobado.aprobado is True
    assert aprobado.perfil_id == perfil.perfil_id
    assert aprobado.aprobado_en is not None

    session.refresh(perfil_db)
    assert perfil_db.aprobado is True
    assert perfil_db.texto_borrador == "Texto validado por especialista."


def test_perfil_bloqueo_403_si_caso_revocado(session, seeded_db) -> None:
    usuario = seeded_db["especialista"]
    caso_rev = Caso(
        codigo_seudonimo="CASO-REV-001",
        estado=EstadoCaso.REVOCADO,
        especialista_id=usuario.id,
    )
    session.add(caso_rev)
    session.commit()

    with pytest.raises(InclulabError) as exc_info:
        perfil_service.aprobar_perfil(
            db=session,
            caso_id=caso_rev.id,
            payload=PerfilAprobarRequest(),
            usuario=usuario,
        )
    assert exc_info.value.status_code == 403
    assert exc_info.value.code == "perfil_no_aprobable"


def test_puesto_service_listar_crear_duplicado_y_ajustes(session, seeded_db) -> None:
    usuario = seeded_db["especialista"]

    # Crear puesto borrador
    nuevo = puesto_service.crear_puesto(
        db=session,
        payload=PuestoCreateRequest(
            codigo="BOD-002",
            nombre="Operario de bodega",
            demandas={"motricidad": 3, "atencion": 2},
            condiciones_entorno={"ruido": "medio"},
            fuente="OIT",
        ),
        usuario=usuario,
    )
    assert nuevo.codigo == "BOD-002"
    assert nuevo.estado == EstadoPuesto.BORRADOR.value
    assert nuevo.version == 1

    # Duplicado 409
    with pytest.raises(InclulabError) as exc_dup:
        puesto_service.crear_puesto(
            db=session,
            payload=PuestoCreateRequest(
                codigo="BOD-002",
                nombre="Duplicado",
                demandas={"motricidad": 1},
            ),
            usuario=usuario,
        )
    assert exc_dup.value.status_code == 409
    assert exc_dup.value.code == "puesto_duplicado"

    # Listar con filtros
    borradores = puesto_service.listar_puestos(db=session, estado=EstadoPuesto.BORRADOR.value)
    assert [p.codigo for p in borradores] == ["BOD-002"]

    con_memoria = puesto_service.listar_puestos(db=session, dimension="memoria")
    assert any(p.codigo == "TEST-001" for p in con_memoria)
    assert all(p.codigo != "BOD-002" for p in con_memoria)

    # Ajustes JAN
    ajuste_inactivo = AjusteRazonable(
        dimension="motricidad",
        limitacion="carga_pesada",
        descripcion="Carretilla hidráulica",
        costo_estimado="medio",
        referencia="JAN",
        activo=False,
    )
    session.add(ajuste_inactivo)
    session.commit()

    ajustes = puesto_service.listar_ajustes(
        db=session, dimension="comunicacion", limitacion="dificultad_expresion_oral"
    )
    assert len(ajustes) == 1
    assert ajustes[0].referencia == "JAN"


def test_informe_service_borrador_pdf_fallback_y_aprobar(
    session, seeded_db, tmp_path, monkeypatch
) -> None:
    caso = seeded_db["caso"]
    usuario = seeded_db["especialista"]

    # Sin perfil -> 404 perfil_no_encontrado
    with pytest.raises(InclulabError) as exc_missing:
        informe_service.obtener_informe(db=session, caso_id=caso.id, usuario=usuario)
    assert exc_missing.value.status_code == 404
    assert exc_missing.value.code == "perfil_no_encontrado"

    # Caso inexistente -> 404
    with pytest.raises(InclulabError) as exc_caso:
        informe_service.obtener_informe(db=session, caso_id=uuid4(), usuario=usuario)
    assert exc_caso.value.status_code == 404

    # Crear perfil y obtener informe borrador
    perfil = PerfilFuncional(
        caso_id=caso.id,
        version=1,
        dimensiones={"atencion": {"valor": 80}},
        texto_borrador="Resumen funcional accesible.",
        aprobado=True,
    )
    session.add(perfil)
    session.commit()

    informe = informe_service.obtener_informe(db=session, caso_id=caso.id, usuario=usuario)
    assert informe.estado == EstadoInforme.BORRADOR.value
    assert informe.perfil_id == perfil.id
    assert caso.codigo_seudonimo in (informe.contenido_html or "")
    assert "Resumen funcional accesible." in (informe.contenido_html or "")

    # Generar PDF usando tmp_path y fallback determinista
    monkeypatch.setattr(informe_service, "_PDF_DIR", tmp_path)
    pdf_res = informe_service.generar_pdf(db=session, caso_id=caso.id, usuario=usuario)
    pdf_file = tmp_path / f"informe_{caso.id}.pdf"
    assert pdf_res.pdf_path == str(pdf_file)
    assert pdf_file.is_file()
    assert pdf_file.read_bytes().startswith(b"%PDF-")

    # Aprobar informe
    aprob_res = informe_service.aprobar_informe(
        db=session,
        caso_id=caso.id,
        payload=InformeAprobarRequest(aprobado_por=usuario.id),
        usuario=usuario,
    )
    assert aprob_res.estado == EstadoInforme.APROBADO.value
    informe_actualizado = informe_service.obtener_informe(
        db=session, caso_id=caso.id, usuario=usuario
    )
    assert informe_actualizado.estado == EstadoInforme.APROBADO.value
    assert informe_actualizado.pdf_path == str(pdf_file)
