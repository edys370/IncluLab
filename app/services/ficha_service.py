"""Servicio de ficha funcional CIF, versionado y búsqueda en español (RF-06..RF-11)."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlmodel import Session, select

from app.core.errors import InclulabError
from app.models.caso import Caso
from app.models.contenido import ContenidoVersion
from app.models.enums import (
    TipoContenidoVersion,
    TipoFactorEntorno,
    TipoInteresLaboral,
)
from app.models.ficha import FactorEntorno, FichaFuncional, InteresLaboral
from app.models.usuario import Usuario
from app.schemas.ficha import (
    CifBuscarItem,
    CifCodigoCreateRequest,
    FactorEntornoSchema,
    FichaResponse,
    FichaUpdateRequest,
    FichaVersionItem,
    InteresLaboralSchema,
)
from app.services.auditoria_helper import registrar_auditoria

# Catálogo base CIF en español (vocabulario Ecuador/OMS) para búsqueda rápida RF-07
CATALOGO_CIF: list[dict[str, str]] = [
    {"codigo": "d450", "descripcion": "Caminar", "dominio": "movilidad"},
    {"codigo": "d440", "descripcion": "Uso fino de la mano", "dominio": "movilidad"},
    {"codigo": "d445", "descripcion": "Uso de la mano y el brazo", "dominio": "movilidad"},
    {"codigo": "d410", "descripcion": "Cambiar las posturas corporales básicas", "dominio": "movilidad"},
    {"codigo": "d415", "descripcion": "Mantener la posición del cuerpo", "dominio": "movilidad"},
    {"codigo": "d160", "descripcion": "Centrar la atención", "dominio": "aprendizaje_atencion"},
    {"codigo": "d175", "descripcion": "Resolver problemas", "dominio": "aprendizaje_atencion"},
    {"codigo": "d210", "descripcion": "Llevar a cabo una única tarea", "dominio": "tareas_demandas"},
    {"codigo": "d220", "descripcion": "Llevar a cabo múltiples tareas", "dominio": "tareas_demandas"},
    {"codigo": "d240", "descripcion": "Manejo del estrés y otras demandas psicológicas", "dominio": "tareas_demandas"},
    {"codigo": "d310", "descripcion": "Comunicación - recepción de mensajes hablados", "dominio": "comunicacion"},
    {"codigo": "d330", "descripcion": "Hablar", "dominio": "comunicacion"},
    {"codigo": "d350", "descripcion": "Conversación", "dominio": "comunicacion"},
    {"codigo": "d710", "descripcion": "Interacciones interpersonales básicas", "dominio": "relaciones"},
    {"codigo": "b140", "descripcion": "Funciones de la atención", "dominio": "funciones_mentales"},
    {"codigo": "b144", "descripcion": "Funciones de la memoria", "dominio": "funciones_mentales"},
    {"codigo": "e115", "descripcion": "Productos y tecnología para uso personal en la vida diaria", "dominio": "entorno"},
    {"codigo": "e250", "descripcion": "Sonido y ruido ambiental", "dominio": "entorno"},
]


def _enum_str(val) -> str:
    return val.value if hasattr(val, "value") else str(val)


def _validar_calificadores_cif(datos: dict) -> None:
    cif_codes = datos.get("cif_codes") or datos.get("codigos_cif") or {}
    if isinstance(cif_codes, dict):
        for code, val in cif_codes.items():
            if not isinstance(val, int) or val < 0 or val > 4:
                raise InclulabError(
                    "calificador_invalido",
                    f"El calificador CIF para '{code}' debe estar entre 0 y 4",
                    400,
                )


def _to_ficha_response(db: Session, ficha: FichaFuncional) -> FichaResponse:
    factores = db.scalars(
        select(FactorEntorno).where(FactorEntorno.ficha_id == ficha.id)
    ).all()
    intereses = db.scalars(
        select(InteresLaboral).where(InteresLaboral.ficha_id == ficha.id)
    ).all()
    return FichaResponse(
        ficha_id=ficha.id,
        caso_id=ficha.caso_id,
        version=ficha.version,
        datos=ficha.datos,
        factores_entorno=[
            FactorEntornoSchema(
                codigo=f.codigo,
                tipo=_enum_str(f.tipo),
                descripcion=f.descripcion,
            )
            for f in factores
        ],
        intereses=[
            InteresLaboralSchema(
                tipo=_enum_str(i.tipo),
                contenido=i.contenido,
                transcript=i.transcript,
            )
            for i in intereses
        ],
        created_by=ficha.created_by,
        created_at=ficha.created_at,
    )


def obtener_ficha(db: Session, caso_id: UUID, usuario: Usuario) -> FichaResponse:
    """Retorna la versión más reciente de la ficha CIF de un caso."""
    ficha = db.scalars(
        select(FichaFuncional)
        .where(FichaFuncional.caso_id == caso_id)
        .order_by(FichaFuncional.version.desc())
    ).first()
    if ficha is None:
        raise InclulabError("ficha_no_encontrada", "Ficha funcional no encontrada", 404)
    return _to_ficha_response(db, ficha)


def actualizar_ficha(
    db: Session, caso_id: UUID, payload: FichaUpdateRequest, usuario: Usuario
) -> FichaResponse:
    """Crea una nueva versión de la ficha funcional CIF (versionado inmutable RF-10)."""
    caso = db.get(Caso, caso_id)
    if caso is None:
        raise InclulabError("caso_no_encontrado", "Caso no encontrado", 404)

    _validar_calificadores_cif(payload.datos)

    ultima = db.scalars(
        select(FichaFuncional)
        .where(FichaFuncional.caso_id == caso_id)
        .order_by(FichaFuncional.version.desc())
    ).first()
    nueva_version = (ultima.version + 1) if ultima else 1

    now = datetime.now(UTC)
    ficha = FichaFuncional(
        caso_id=caso_id,
        version=nueva_version,
        datos=payload.datos,
        created_by=usuario.id,
        created_at=now,
        updated_at=now,
    )
    db.add(ficha)
    db.flush()

    for f in payload.factores_entorno:
        db.add(
            FactorEntorno(
                ficha_id=ficha.id,
                codigo=f.codigo,
                tipo=TipoFactorEntorno(f.tipo),
                descripcion=f.descripcion,
            )
        )
    for i in payload.intereses:
        db.add(
            InteresLaboral(
                ficha_id=ficha.id,
                tipo=TipoInteresLaboral(i.tipo),
                contenido=i.contenido,
                transcript=i.transcript,
                timestamp=now,
            )
        )

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="actualizar_ficha",
        entidad="ficha_funcional",
        entidad_id=ficha.id,
        detalle={"caso_id": str(caso_id), "version": nueva_version},
    )
    db.commit()
    db.refresh(ficha)

    return _to_ficha_response(db, ficha)


def listar_versiones(
    db: Session, caso_id: UUID, usuario: Usuario
) -> list[FichaVersionItem]:
    """Lista todas las versiones históricas de la ficha de un caso."""
    versiones = db.scalars(
        select(FichaFuncional)
        .where(FichaFuncional.caso_id == caso_id)
        .order_by(FichaFuncional.version.desc())
    ).all()
    return [
        FichaVersionItem(
            ficha_id=v.id,
            version=v.version,
            created_by=v.created_by,
            created_at=v.created_at,
            datos=v.datos,
        )
        for v in versiones
    ]


def obtener_esquema_cif(db: Session) -> list[CifBuscarItem]:
    """Retorna el catálogo CIF activo combinando CATALOGO_CIF base y códigos dinámicos (RF-11)."""
    catalogo = [CifBuscarItem(**item) for item in CATALOGO_CIF]
    version_activa = db.scalars(
        select(ContenidoVersion)
        .where(
            ContenidoVersion.tipo == TipoContenidoVersion.ESQUEMA_FICHA.value,
            ContenidoVersion.activo.is_(True),
        )
        .order_by(ContenidoVersion.version.desc())
    ).first()
    if version_activa is not None:
        codigos_extra = (version_activa.datos or {}).get("codigos") or []
        existentes = {c.codigo for c in catalogo}
        for raw in codigos_extra:
            if isinstance(raw, dict) and raw.get("codigo") not in existentes:
                catalogo.append(
                    CifBuscarItem(
                        codigo=str(raw["codigo"]),
                        descripcion=str(raw.get("descripcion", "")),
                        dominio=str(raw.get("dominio", "general")),
                    )
                )
                existentes.add(str(raw["codigo"]))
    return catalogo


def agregar_codigo_cif(
    db: Session, payload: CifCodigoCreateRequest, usuario: Usuario
) -> CifBuscarItem:
    """Agrega un código CIF al esquema dinámico versionado sin tocar código fuente (RF-11)."""
    codigo_norm = payload.codigo.strip()
    catalogo_actual = obtener_esquema_cif(db)
    if any(item.codigo.lower() == codigo_norm.lower() for item in catalogo_actual):
        raise InclulabError(
            "cif_duplicado",
            f"El código CIF '{codigo_norm}' ya existe en el catálogo",
            409,
        )

    ultima = db.scalars(
        select(ContenidoVersion)
        .where(ContenidoVersion.tipo == TipoContenidoVersion.ESQUEMA_FICHA.value)
        .order_by(ContenidoVersion.version.desc())
    ).first()
    nueva_version = (ultima.version + 1) if ultima else 1

    codigos_previos: list[dict[str, str]] = []
    if ultima is not None:
        raw_prev = (ultima.datos or {}).get("codigos") or []
        codigos_previos = [dict(c) for c in raw_prev if isinstance(c, dict)]

    nuevo_item = {
        "codigo": codigo_norm,
        "descripcion": payload.descripcion.strip(),
        "dominio": payload.dominio.strip(),
    }
    codigos_previos.append(nuevo_item)

    anteriores = db.scalars(
        select(ContenidoVersion).where(
            ContenidoVersion.tipo == TipoContenidoVersion.ESQUEMA_FICHA.value,
            ContenidoVersion.activo.is_(True),
        )
    ).all()
    for ant in anteriores:
        ant.activo = False
        db.add(ant)

    nueva_cfg = ContenidoVersion(
        tipo=TipoContenidoVersion.ESQUEMA_FICHA,
        version=nueva_version,
        datos={"codigos": codigos_previos},
        activo=True,
    )
    db.add(nueva_cfg)
    db.flush()

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="agregar_codigo_cif",
        entidad="contenido_version",
        entidad_id=nueva_cfg.id,
        detalle={"codigo": codigo_norm, "version": nueva_version},
    )
    db.commit()

    return CifBuscarItem(**nuevo_item)


def buscar_cif(db: Session, query: str) -> list[CifBuscarItem]:
    """Busca códigos CIF en español por código, descripción o dominio."""
    q = query.strip().lower()
    if not q:
        return []
    catalogo = obtener_esquema_cif(db)
    return [
        item
        for item in catalogo
        if q in item.codigo.lower()
        or q in item.descripcion.lower()
        or q in item.dominio.lower()
    ]
