"""Carga idempotente de datos semilla iniciales (`python -m seed`)."""

from __future__ import annotations

from sqlalchemy.orm import Session as SASession
from sqlmodel import Session, select

from app.db.session import engine
from app.models.caso import Caso
from app.models.entrevista import PreguntaBanco
from app.models.enums import EstadoCaso, EstadoPuesto, FasePregunta, RolUsuario
from app.models.estacion import Escenario
from app.models.puesto import AjusteRazonable, Puesto
from app.models.usuario import Usuario
from seed import load_datos_minimos, load_usuarios_iniciales


def seed_all(session: SASession | Session) -> None:
    """Inserta usuarios iniciales y datos mínimos de forma idempotente."""
    usuarios_data = load_usuarios_iniciales()
    datos_minimos = load_datos_minimos()

    usuarios_por_rol: dict[str, Usuario] = {}
    for item in usuarios_data:
        existente = session.execute(
            select(Usuario).where(Usuario.email == item["email"])
        ).scalar_one_or_none()
        if existente is None:
            existente = Usuario(
                email=item["email"],
                password_hash=item["password_hash"],
                rol=RolUsuario(item["rol"]),
                activo=item["activo"],
                two_factor_secret=item["two_factor_secret"],
                intentos_fallidos=item["intentos_fallidos"],
                bloqueado_hasta=item["bloqueado_hasta"],
            )
            session.add(existente)
        usuarios_por_rol[item["rol"]] = existente

    session.flush()

    especialista = usuarios_por_rol["especialista"]
    for item in datos_minimos["casos"]:
        if (
            session.execute(
                select(Caso).where(Caso.codigo_seudonimo == item["codigo_seudonimo"])
            ).scalar_one_or_none()
            is None
        ):
            session.add(
                Caso(
                    codigo_seudonimo=item["codigo_seudonimo"],
                    estado=EstadoCaso(item["estado"]),
                    especialista_id=especialista.id,
                )
            )

    for item in datos_minimos["preguntas_banco"]:
        if (
            session.execute(
                select(PreguntaBanco).where(
                    PreguntaBanco.texto_original == item["texto_original"]
                )
            ).scalar_one_or_none()
            is None
        ):
            session.add(
                PreguntaBanco(
                    fase=FasePregunta(item["fase"]),
                    texto_original=item["texto_original"],
                    dimension=item.get("dimension"),
                    version=item.get("version", 1),
                    activo=item.get("activo", True),
                )
            )

    for item in datos_minimos["puestos"]:
        if (
            session.execute(
                select(Puesto).where(Puesto.codigo == item["codigo"])
            ).scalar_one_or_none()
            is None
        ):
            session.add(
                Puesto(
                    codigo=item["codigo"],
                    nombre=item["nombre"],
                    demandas=item["demandas"],
                    condiciones_entorno=item.get("condiciones_entorno"),
                    fuente=item.get("fuente"),
                    estado=EstadoPuesto(item["estado"]),
                    version=item.get("version", 1),
                )
            )

    for item in datos_minimos["ajustes_razonables"]:
        if (
            session.execute(
                select(AjusteRazonable).where(
                    AjusteRazonable.dimension == item["dimension"],
                    AjusteRazonable.limitacion == item["limitacion"],
                    AjusteRazonable.descripcion == item["descripcion"],
                )
            ).scalar_one_or_none()
            is None
        ):
            session.add(
                AjusteRazonable(
                    dimension=item["dimension"],
                    limitacion=item["limitacion"],
                    descripcion=item["descripcion"],
                    costo_estimado=item.get("costo_estimado"),
                    referencia=item.get("referencia"),
                    activo=item.get("activo", True),
                )
            )

    for item in datos_minimos.get("escenarios", []):
        if (
            session.execute(
                select(Escenario).where(Escenario.nombre == item["nombre"])
            ).scalar_one_or_none()
            is None
        ):
            session.add(
                Escenario(
                    nombre=item["nombre"],
                    instrucciones=item["instrucciones"],
                    duracion_seg=item["duracion_seg"],
                    mediciones=item["mediciones"],
                    reglas_seguridad=item.get("reglas_seguridad"),
                    version=item.get("version", 1),
                    activo=item.get("activo", True),
                )
            )

    session.flush()


def main() -> None:
    """Punto de entrada CLI para ejecutar la carga inicial."""
    with Session(engine) as session:
        seed_all(session)
        session.commit()


if __name__ == "__main__":
    main()
