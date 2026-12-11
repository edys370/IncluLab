"""Tests unitarios para contenido versionado, esquema dinámico CIF, consola y O*NET (RF-11, RF-19, RF-29..31, RF-42)."""

import pytest

from app.core.errors import InclulabError
from app.models.enums import EstadoPuesto, TipoContenidoVersion
from app.schemas.contenido import ContenidoVersionCreateRequest
from app.schemas.estacion import EscenarioCreateRequest, EscenarioUpdateRequest
from app.schemas.ficha import CifCodigoCreateRequest
from app.schemas.puesto import (
    AjusteCreateRequest,
    OnetImportItem,
    OnetImportRequest,
    PuestoPatchRequest,
)
from app.services import (
    contenido_service,
    estacion_service,
    ficha_service,
    puesto_service,
)


def test_contenido_versionado_crear_listar_y_activar(session, seeded_db) -> None:
    admin = seeded_db["admin"]

    v1 = contenido_service.crear_contenido(
        session,
        ContenidoVersionCreateRequest(
            tipo=TipoContenidoVersion.PREGUNTA,
            datos={"texto": "Pregunta v1", "fase": "apertura"},
        ),
        admin,
    )
    assert v1.version == 1
    assert v1.activo is False

    v2 = contenido_service.crear_contenido(
        session,
        ContenidoVersionCreateRequest(
            tipo=TipoContenidoVersion.PREGUNTA,
            datos={"texto": "Pregunta v2", "fase": "apertura"},
        ),
        admin,
    )
    assert v2.version == 2
    assert v2.activo is False

    # Activar v1 y luego v2: solo v2 debe quedar activa
    act1 = contenido_service.activar_contenido(session, v1.id, admin)
    assert act1.activo is True

    act2 = contenido_service.activar_contenido(session, v2.id, admin)
    assert act2.activo is True

    listado = contenido_service.listar_contenido(
        session, tipo=TipoContenidoVersion.PREGUNTA
    )
    assert len(listado) == 2
    activos = [item for item in listado if item.activo]
    assert len(activos) == 1
    assert activos[0].id == v2.id


def test_contenido_activar_inexistente_lanza_404(session, seeded_db) -> None:
    from uuid import uuid4

    admin = seeded_db["admin"]
    with pytest.raises(InclulabError) as exc_info:
        contenido_service.activar_contenido(session, uuid4(), admin)
    assert exc_info.value.status_code == 404


def test_cif_esquema_dinamico_y_busqueda(session, seeded_db) -> None:
    coord = seeded_db["coordinador"]

    esquema_inicial = ficha_service.obtener_esquema_cif(session)
    codigos_iniciales = {item.codigo for item in esquema_inicial}
    assert "d450" in codigos_iniciales

    creado = ficha_service.agregar_codigo_cif(
        session,
        CifCodigoCreateRequest(
            codigo="d475",
            descripcion="Conducción de vehículos adaptados",
            dominio="movilidad",
        ),
        coord,
    )
    assert creado.codigo == "d475"

    esquema_actualizado = ficha_service.obtener_esquema_cif(session)
    assert any(item.codigo == "d475" for item in esquema_actualizado)

    encontrados = ficha_service.buscar_cif(session, "adaptados")
    assert any(item.codigo == "d475" for item in encontrados)

    # Duplicado debe fallar con 409
    with pytest.raises(InclulabError) as exc_dup:
        ficha_service.agregar_codigo_cif(
            session,
            CifCodigoCreateRequest(
                codigo="d475",
                descripcion="Duplicado",
                dominio="movilidad",
            ),
            coord,
        )
    assert exc_dup.value.status_code == 409


def test_escenario_crud_consola(session, seeded_db) -> None:
    coord = seeded_db["coordinador"]

    creado = estacion_service.crear_escenario(
        session,
        EscenarioCreateRequest(
            nombre="Clasificación de paquetes",
            instrucciones={"texto": "Ordenar cajas por color", "lsec": "video.mp4"},
            duracion_seg=240,
            mediciones={"tiempos": [], "errores": 0},
            reglas_seguridad={"peso_max_kg": 5},
        ),
        coord,
    )
    assert creado.nombre == "Clasificación de paquetes"
    assert creado.activo is True

    actualizado = estacion_service.actualizar_escenario(
        session,
        creado.escenario_id,
        EscenarioUpdateRequest(duracion_seg=180, activo=False),
        coord,
    )
    assert actualizado.duracion_seg == 180
    assert actualizado.activo is False


def test_puesto_patch_ajuste_create_e_importar_onet(session, seeded_db) -> None:
    coord = seeded_db["coordinador"]
    puesto = seeded_db["puesto"]

    puesto_actualizado = puesto_service.actualizar_puesto(
        session,
        puesto.id,
        PuestoPatchRequest(
            estado=EstadoPuesto.BORRADOR.value,
            demandas={"atencion": 4, "comunicacion": 4},
        ),
        coord,
    )
    assert puesto_actualizado.estado == "borrador"
    assert puesto_actualizado.version == 2

    ajuste = puesto_service.crear_ajuste(
        session,
        AjusteCreateRequest(
            dimension="atencion",
            limitacion="fatiga_cognitiva",
            descripcion="Pausas activas cada 45 minutos",
            costo_estimado="nulo",
            referencia="JAN-2025",
        ),
        coord,
    )
    assert ajuste.dimension == "atencion"
    assert ajuste.activo is True

    importacion = puesto_service.importar_onet(
        session,
        OnetImportRequest(
            items=[
                OnetImportItem(
                    onet_code="43-9061.00",
                    title="Office Clerks, General",
                    skills={"Active Listening": 3.8, "Reading Comprehension": 3.5},
                    abilities={"Finger Dexterity": 3.0, "Selective Attention": 3.6},
                    work_context={"Indoors, Environmentally Controlled": 4.5},
                )
            ]
        ),
        coord,
    )
    assert importacion.importados == 1
    p_onet = importacion.puestos[0]
    assert p_onet.codigo == "43-9061.00"
    assert p_onet.estado == "borrador"
    assert p_onet.fuente == "O*NET"
    assert isinstance(p_onet.demandas, dict)
    assert len(p_onet.demandas) > 0
