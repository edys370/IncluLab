"""Servicio de editor de contenido versionado (RF-42)."""

from __future__ import annotations

from uuid import UUID

from sqlmodel import Session, select

from app.core.errors import InclulabError
from app.models.contenido import ContenidoVersion
from app.models.enums import TipoContenidoVersion
from app.models.usuario import Usuario
from app.schemas.contenido import ContenidoVersionCreateRequest, ContenidoVersionItem
from app.services.auditoria_helper import registrar_auditoria


def _enum_str(val: object) -> str:
    return val.value if hasattr(val, "value") else str(val)


def _to_item(cv: ContenidoVersion) -> ContenidoVersionItem:
    return ContenidoVersionItem(
        id=cv.id,
        tipo=_enum_str(cv.tipo),
        version=cv.version,
        datos=cv.datos,
        created_at=cv.created_at,
        activo=cv.activo,
    )


def listar_contenido(
    db: Session,
    tipo: TipoContenidoVersion | str | None = None,
) -> list[ContenidoVersionItem]:
    """Lista versiones de contenido con filtro opcional por tipo."""
    stmt = select(ContenidoVersion)
    if tipo is not None:
        tipo_val = tipo.value if isinstance(tipo, TipoContenidoVersion) else str(tipo)
        stmt = stmt.where(ContenidoVersion.tipo == tipo_val)
    stmt = stmt.order_by(ContenidoVersion.tipo, ContenidoVersion.version.desc())
    items = db.scalars(stmt).all()
    return [_to_item(cv) for cv in items]


def crear_contenido(
    db: Session,
    payload: ContenidoVersionCreateRequest,
    usuario: Usuario,
) -> ContenidoVersionItem:
    """Crea una nueva versión incremental de contenido y registra auditoría."""
    tipo_val = payload.tipo.value
    ultima = db.scalars(
        select(ContenidoVersion)
        .where(ContenidoVersion.tipo == tipo_val)
        .order_by(ContenidoVersion.version.desc())
    ).first()
    nueva_version = (ultima.version + 1) if ultima else 1

    if payload.activo:
        anteriores = db.scalars(
            select(ContenidoVersion).where(
                ContenidoVersion.tipo == tipo_val,
                ContenidoVersion.activo.is_(True),
            )
        ).all()
        for ant in anteriores:
            ant.activo = False
            db.add(ant)

    nuevo = ContenidoVersion(
        tipo=payload.tipo,
        version=nueva_version,
        datos=payload.datos,
        activo=payload.activo,
    )
    db.add(nuevo)
    db.flush()

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="crear_contenido_version",
        entidad="contenido_version",
        entidad_id=nuevo.id,
        detalle={"tipo": tipo_val, "version": nueva_version},
    )
    db.commit()
    db.refresh(nuevo)
    return _to_item(nuevo)


def activar_contenido(
    db: Session,
    contenido_id: UUID,
    usuario: Usuario,
) -> ContenidoVersionItem:
    """Activa una versión de contenido y desactiva las anteriores del mismo tipo."""
    objetivo = db.get(ContenidoVersion, contenido_id)
    if objetivo is None:
        raise InclulabError(
            "contenido_no_encontrado",
            "Versión de contenido no encontrada",
            404,
        )

    tipo_val = _enum_str(objetivo.tipo)
    mismo_tipo = db.scalars(
        select(ContenidoVersion).where(ContenidoVersion.tipo == tipo_val)
    ).all()
    for item in mismo_tipo:
        item.activo = item.id == objetivo.id
        db.add(item)

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="activar_contenido_version",
        entidad="contenido_version",
        entidad_id=objetivo.id,
        detalle={"tipo": tipo_val, "version": objetivo.version},
    )
    db.commit()
    db.refresh(objetivo)
    return _to_item(objetivo)
