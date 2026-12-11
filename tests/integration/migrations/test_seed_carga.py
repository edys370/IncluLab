"""Tests de carga de datos semilla iniciales en base de datos."""

from __future__ import annotations

from sqlalchemy.orm import Session
from sqlmodel import select

from app.models.caso import Caso
from app.models.entrevista import PreguntaBanco
from app.models.enums import EstadoCaso, EstadoPuesto, FasePregunta, RolUsuario
from app.models.estacion import Escenario
from app.models.puesto import AjusteRazonable, Puesto
from app.models.usuario import Usuario
from seed import load_datos_minimos, load_usuarios_iniciales


def test_seed_carga_usuarios_y_datos_minimos(session: Session) -> None:
    """Carga seed/usuarios_iniciales.json y seed/datos_minimos.json sin errores de FK."""
    usuarios_data = load_usuarios_iniciales()
    datos_minimos = load_datos_minimos()

    assert len(usuarios_data) == 3
    assert len(datos_minimos["puestos"]) >= 30
    assert len(datos_minimos["escenarios"]) >= 3

    usuarios_por_rol: dict[str, Usuario] = {}
    for item in usuarios_data:
        usuario = Usuario(
            email=item["email"],
            password_hash=item["password_hash"],
            rol=RolUsuario(item["rol"]),
            activo=item["activo"],
            two_factor_secret=item["two_factor_secret"],
            intentos_fallidos=item["intentos_fallidos"],
            bloqueado_hasta=item["bloqueado_hasta"],
        )
        session.add(usuario)
        usuarios_por_rol[item["rol"]] = usuario

    session.flush()

    assert set(usuarios_por_rol.keys()) == {"especialista", "coordinador", "admin"}
    assert usuarios_por_rol["especialista"].two_factor_secret is None
    assert usuarios_por_rol["coordinador"].two_factor_secret is None
    assert usuarios_por_rol["admin"].two_factor_secret is not None

    especialista = usuarios_por_rol["especialista"]
    for item in datos_minimos["casos"]:
        caso = Caso(
            codigo_seudonimo=item["codigo_seudonimo"],
            estado=EstadoCaso(item["estado"]),
            especialista_id=especialista.id,
        )
        session.add(caso)

    for item in datos_minimos["preguntas_banco"]:
        pregunta = PreguntaBanco(
            fase=FasePregunta(item["fase"]),
            texto_original=item["texto_original"],
            dimension=item.get("dimension"),
            version=item.get("version", 1),
            activo=item.get("activo", True),
        )
        session.add(pregunta)

    for item in datos_minimos["puestos"]:
        puesto = Puesto(
            codigo=item["codigo"],
            nombre=item["nombre"],
            demandas=item["demandas"],
            condiciones_entorno=item.get("condiciones_entorno"),
            fuente=item.get("fuente"),
            estado=EstadoPuesto(item["estado"]),
            version=item.get("version", 1),
        )
        session.add(puesto)

    for item in datos_minimos["ajustes_razonables"]:
        ajuste = AjusteRazonable(
            dimension=item["dimension"],
            limitacion=item["limitacion"],
            descripcion=item["descripcion"],
            costo_estimado=item.get("costo_estimado"),
            referencia=item.get("referencia"),
            activo=item.get("activo", True),
        )
        session.add(ajuste)

    for item in datos_minimos["escenarios"]:
        escenario = Escenario(
            nombre=item["nombre"],
            duracion_seg=item["duracion_seg"],
            instrucciones=item["instrucciones"],
            mediciones=item["mediciones"],
            reglas_seguridad=item.get("reglas_seguridad"),
            version=item.get("version", 1),
            activo=item.get("activo", True),
        )
        session.add(escenario)

    session.flush()

    assert len(session.execute(select(Usuario)).scalars().all()) == 3
    assert len(session.execute(select(Caso)).scalars().all()) == len(datos_minimos["casos"])
    assert len(session.execute(select(PreguntaBanco)).scalars().all()) == len(
        datos_minimos["preguntas_banco"]
    )
    assert len(session.execute(select(Puesto)).scalars().all()) == len(datos_minimos["puestos"])
    assert len(session.execute(select(AjusteRazonable)).scalars().all()) == len(
        datos_minimos["ajustes_razonables"]
    )
    assert len(session.execute(select(Escenario)).scalars().all()) == len(
        datos_minimos["escenarios"]
    )
