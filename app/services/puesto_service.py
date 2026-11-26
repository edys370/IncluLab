"""Servicio de catálogo de puestos y biblioteca de ajustes razonables (RF-29..RF-31)."""

from __future__ import annotations

from typing import Optional

from sqlmodel import Session, select

from app.core.errors import InclulabError
from app.models.enums import EstadoPuesto
from app.models.puesto import AjusteRazonable, Puesto
from app.models.usuario import Usuario
from app.schemas.puesto import AjusteRazonableItem, PuestoCreateRequest, PuestoItem
from app.services.auditoria_helper import registrar_auditoria


def _enum_str(val) -> str:
    return val.value if hasattr(val, "value") else str(val)


def listar_puestos(
    db: Session,
    estado: Optional[str] = None,
    dimension: Optional[str] = None,
) -> list[PuestoItem]:
    """Lista puestos del catálogo con filtro opcional por estado o dimensión."""
    stmt = select(Puesto)
    if estado:
        stmt = stmt.where(Puesto.estado == estado)
    puestos = db.scalars(stmt).all()

    resultados: list[PuestoItem] = []
    for p in puestos:
        if dimension and dimension not in (p.demandas or {}):
            continue
        resultados.append(
            PuestoItem(
                id=p.id,
                codigo=p.codigo,
                nombre=p.nombre,
                demandas=p.demandas,
                condiciones_entorno=p.condiciones_entorno,
                fuente=p.fuente,
                estado=_enum_str(p.estado),
                version=p.version,
            )
        )
    return resultados


def crear_puesto(
    db: Session,
    payload: PuestoCreateRequest,
    usuario: Usuario,
) -> PuestoItem:
    """Crea un puesto nuevo en estado borrador por defecto (RF-29, RF-30)."""
    existente = db.scalars(select(Puesto).where(Puesto.codigo == payload.codigo)).first()
    if existente is not None:
        raise InclulabError(
            "puesto_duplicado",
            f"Ya existe un puesto con código '{payload.codigo}'",
            409,
        )

    puesto = Puesto(
        codigo=payload.codigo,
        nombre=payload.nombre,
        demandas=payload.demandas,
        condiciones_entorno=payload.condiciones_entorno,
        fuente=payload.fuente,
        estado=EstadoPuesto.BORRADOR,
        version=1,
    )
    db.add(puesto)
    db.flush()

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="crear_puesto",
        entidad="puesto",
        entidad_id=puesto.id,
        detalle={"codigo": payload.codigo},
    )
    db.commit()
    db.refresh(puesto)

    return PuestoItem(
        id=puesto.id,
        codigo=puesto.codigo,
        nombre=puesto.nombre,
        demandas=puesto.demandas,
        condiciones_entorno=puesto.condiciones_entorno,
        fuente=puesto.fuente,
        estado=_enum_str(puesto.estado),
        version=puesto.version,
    )


def listar_ajustes(
    db: Session,
    dimension: Optional[str] = None,
    limitacion: Optional[str] = None,
) -> list[AjusteRazonableItem]:
    """Lista ajustes razonables JAN filtrables por dimensión y limitación (RF-31)."""
    stmt = select(AjusteRazonable).where(AjusteRazonable.activo.is_(True))
    if dimension:
        stmt = stmt.where(AjusteRazonable.dimension == dimension)
    if limitacion:
        stmt = stmt.where(AjusteRazonable.limitacion == limitacion)
    ajustes = db.scalars(stmt).all()
    return [
        AjusteRazonableItem(
            id=a.id,
            dimension=a.dimension,
            limitacion=a.limitacion,
            descripcion=a.descripcion,
            costo_estimado=a.costo_estimado,
            referencia=a.referencia,
            activo=a.activo,
        )
        for a in ajustes
    ]
