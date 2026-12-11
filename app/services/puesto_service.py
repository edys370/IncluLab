"""Servicio de catálogo de puestos y biblioteca de ajustes razonables (RF-29..RF-31)."""

from __future__ import annotations

from uuid import UUID

from sqlmodel import Session, select

from app.core.errors import InclulabError
from app.models.enums import EstadoPuesto
from app.models.puesto import AjusteRazonable, Puesto
from app.models.usuario import Usuario
from app.schemas.puesto import (
    AjusteCreateRequest,
    AjusteRazonableItem,
    OnetImportItem,
    OnetImportRequest,
    OnetImportResponse,
    PuestoCreateRequest,
    PuestoItem,
    PuestoPatchRequest,
)
from app.services.auditoria_helper import registrar_auditoria


def _enum_str(val) -> str:
    return val.value if hasattr(val, "value") else str(val)


def listar_puestos(
    db: Session,
    estado: str | None = None,
    dimension: str | None = None,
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
    dimension: str | None = None,
    limitacion: str | None = None,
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


def _puesto_to_item(p: Puesto) -> PuestoItem:
    return PuestoItem(
        id=p.id,
        codigo=p.codigo,
        nombre=p.nombre,
        demandas=p.demandas,
        condiciones_entorno=p.condiciones_entorno,
        fuente=p.fuente,
        estado=_enum_str(p.estado),
        version=p.version,
    )


def actualizar_puesto(
    db: Session,
    puesto_id: UUID,
    payload: PuestoPatchRequest,
    usuario: Usuario,
) -> PuestoItem:
    """Actualiza estado (activo/borrador) o demandas de un puesto (RF-29, RF-30)."""
    puesto = db.get(Puesto, puesto_id)
    if puesto is None:
        raise InclulabError("puesto_no_encontrado", "Puesto no encontrado", 404)

    cambios: dict[str, object] = {}
    if payload.nombre is not None:
        puesto.nombre = payload.nombre
        cambios["nombre"] = payload.nombre
    if payload.demandas is not None:
        puesto.demandas = payload.demandas
        cambios["demandas"] = True
    if payload.condiciones_entorno is not None:
        puesto.condiciones_entorno = payload.condiciones_entorno
        cambios["condiciones_entorno"] = True
    if payload.fuente is not None:
        puesto.fuente = payload.fuente
        cambios["fuente"] = payload.fuente
    if payload.estado is not None:
        try:
            nuevo_estado = EstadoPuesto(payload.estado)
        except ValueError as exc:
            raise InclulabError(
                "estado_puesto_invalido",
                f"Estado de puesto inválido: '{payload.estado}'",
                400,
            ) from exc
        puesto.estado = nuevo_estado
        cambios["estado"] = nuevo_estado.value

    puesto.version += 1
    db.add(puesto)

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="actualizar_puesto",
        entidad="puesto",
        entidad_id=puesto.id,
        detalle=cambios,
    )
    db.commit()
    db.refresh(puesto)
    return _puesto_to_item(puesto)


def crear_ajuste(
    db: Session,
    payload: AjusteCreateRequest,
    usuario: Usuario,
) -> AjusteRazonableItem:
    """Crea un nuevo ajuste razonable en la biblioteca JAN (RF-31)."""
    ajuste = AjusteRazonable(
        dimension=payload.dimension,
        limitacion=payload.limitacion,
        descripcion=payload.descripcion,
        costo_estimado=payload.costo_estimado,
        referencia=payload.referencia,
        activo=payload.activo,
    )
    db.add(ajuste)
    db.flush()

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="crear_ajuste",
        entidad="ajuste_razonable",
        entidad_id=ajuste.id,
        detalle={"dimension": payload.dimension, "limitacion": payload.limitacion},
    )
    db.commit()
    db.refresh(ajuste)
    return AjusteRazonableItem(
        id=ajuste.id,
        dimension=ajuste.dimension,
        limitacion=ajuste.limitacion,
        descripcion=ajuste.descripcion,
        costo_estimado=ajuste.costo_estimado,
        referencia=ajuste.referencia,
        activo=ajuste.activo,
    )


_ONET_DIM_MAP: dict[str, str] = {
    "active listening": "comunicacion",
    "speaking": "comunicacion",
    "oral expression": "comunicacion",
    "oral comprehension": "comunicacion",
    "reading comprehension": "atencion",
    "selective attention": "atencion",
    "time sharing": "atencion",
    "memorization": "memoria",
    "finger dexterity": "movilidad",
    "manual dexterity": "movilidad",
    "arm-hand steadiness": "movilidad",
}


def _mapear_onet_a_demandas(item: OnetImportItem) -> dict[str, float | int]:
    """Traduce skills y abilities O*NET a demandas funcionales normalizadas."""
    demandas: dict[str, float | int] = {}
    for fuente in (item.skills, item.abilities):
        for clave, valor in fuente.items():
            if not isinstance(valor, (int, float)):
                continue
            clave_norm = clave.strip().lower()
            dim = _ONET_DIM_MAP.get(clave_norm, clave_norm.replace(" ", "_"))
            actual = demandas.get(dim)
            val_num = round(float(valor), 2)
            demandas[dim] = max(float(actual), val_num) if actual is not None else val_num
    return demandas


def importar_onet(
    db: Session,
    payload: OnetImportRequest,
    usuario: Usuario,
) -> OnetImportResponse:
    """Importa ocupaciones O*NET como puestos en estado borrador (RF-30)."""
    creados: list[PuestoItem] = []
    for item in payload.items:
        existente = db.scalars(
            select(Puesto).where(Puesto.codigo == item.onet_code)
        ).first()
        if existente is not None:
            continue

        demandas = _mapear_onet_a_demandas(item)
        puesto = Puesto(
            codigo=item.onet_code,
            nombre=item.title,
            demandas=demandas,
            condiciones_entorno=item.work_context or None,
            fuente="O*NET",
            estado=EstadoPuesto.BORRADOR,
            version=1,
        )
        db.add(puesto)
        db.flush()

        registrar_auditoria(
            db,
            usuario_id=usuario.id,
            accion="importar_puesto_onet",
            entidad="puesto",
            entidad_id=puesto.id,
            detalle={"onet_code": item.onet_code, "title": item.title},
        )
        creados.append(_puesto_to_item(puesto))

    db.commit()
    return OnetImportResponse(importados=len(creados), puestos=creados)
