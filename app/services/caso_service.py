"""Servicio de casos, máquina de estados, consentimiento y reasignación (RF-01..RF-05)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlmodel import Session, func, select

from app.core.errors import InclulabError
from app.models.caso import Caso, CasoHistorial, Consentimiento
from app.models.entrevista import Entrevista, EntrevistaTurno
from app.models.enums import (
    AceptadoPor,
    EstadoCaso,
    RolUsuario,
    TipoDocumentoConsentimiento,
)
from app.models.ficha import FactorEntorno, FichaFuncional, InteresLaboral
from app.models.usuario import Usuario
from app.schemas.caso import (
    CasoCreate,
    CasoCreateResponse,
    CasoDetalleResponse,
    CasoEstadoPatch,
    CasoEstadoResponse,
    CasoHistorialItem,
    CasoItem,
    CasoListResponse,
    CasoReasignarRequest,
    CasoReasignarResponse,
    EspecialistaDisponibleItem,
)
from app.schemas.consentimiento import (
    ConsentimientoCreate,
    ConsentimientoCreateResponse,
    ConsentimientoRevocarResponse,
)
from app.services.auditoria_helper import registrar_auditoria

TRANSICIONES_VALIDAS: dict[str, set[str]] = {
    EstadoCaso.REGISTRADO.value: {
        EstadoCaso.CON_CONSENTIMIENTO.value,
        EstadoCaso.REVOCADO.value,
    },
    EstadoCaso.CON_CONSENTIMIENTO.value: {
        EstadoCaso.EN_EVALUACION.value,
        EstadoCaso.REVOCADO.value,
    },
    EstadoCaso.EN_EVALUACION.value: {
        EstadoCaso.PERFIL_APROBADO.value,
        EstadoCaso.REVOCADO.value,
    },
    EstadoCaso.PERFIL_APROBADO.value: {
        EstadoCaso.INFORME_APROBADO.value,
        EstadoCaso.REVOCADO.value,
    },
    EstadoCaso.INFORME_APROBADO.value: {
        EstadoCaso.ENTREGA.value,
        EstadoCaso.REVOCADO.value,
    },
    EstadoCaso.ENTREGA.value: {EstadoCaso.REVOCADO.value},
    EstadoCaso.REVOCADO.value: set(),
}


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _enum_str(val) -> str:
    return val.value if hasattr(val, "value") else str(val)


def _get_caso_or_404(db: Session, caso_id: UUID) -> Caso:
    caso = db.get(Caso, caso_id)
    if caso is None:
        raise InclulabError("caso_no_encontrado", "Caso no encontrado", 404)
    return caso


def listar_casos(
    db: Session,
    usuario: Usuario,
    estado: str | None = None,
    especialista_id: UUID | None = None,
    page: int = 1,
    size: int = 20,
) -> CasoListResponse:
    """Lista casos paginados con filtros opcionales."""
    stmt = select(Caso)
    count_stmt = select(func.count()).select_from(Caso)
    if estado:
        stmt = stmt.where(Caso.estado == estado)
        count_stmt = count_stmt.where(Caso.estado == estado)
    if especialista_id:
        stmt = stmt.where(Caso.especialista_id == especialista_id)
        count_stmt = count_stmt.where(Caso.especialista_id == especialista_id)

    total = int(db.scalar(count_stmt))
    casos = db.scalars(
        stmt.order_by(Caso.updated_at.desc()).offset((page - 1) * size).limit(size)
    ).all()

    items = [
        CasoItem(
            id=c.id,
            codigo_seudonimo=c.codigo_seudonimo,
            estado=_enum_str(c.estado),
            especialista_id=c.especialista_id,
            actualizado_en=c.updated_at,
        )
        for c in casos
    ]
    return CasoListResponse(items=items, total=total)


def crear_caso(db: Session, payload: CasoCreate, usuario: Usuario) -> CasoCreateResponse:
    """Crea un caso seudonimizado sin persistir PII directa (RF-02)."""
    codigo = f"CASO-{uuid4().hex[:8].upper()}"
    caso = Caso(
        codigo_seudonimo=codigo,
        estado=EstadoCaso.REGISTRADO,
        especialista_id=usuario.id,
    )
    db.add(caso)
    db.flush()

    historial = CasoHistorial(
        caso_id=caso.id,
        estado_origen=None,
        estado_destino=EstadoCaso.REGISTRADO,
        usuario_id=usuario.id,
        detalle={"accion": "creacion_seudonimizada"},
    )
    db.add(historial)
    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="crear_caso",
        entidad="caso",
        entidad_id=caso.id,
        detalle={"codigo_seudonimo": codigo},
    )
    db.commit()
    db.refresh(caso)

    return CasoCreateResponse(
        id=caso.id,
        codigo_seudonimo=caso.codigo_seudonimo,
        estado=_enum_str(caso.estado),
    )


def obtener_caso(db: Session, caso_id: UUID, usuario: Usuario) -> CasoDetalleResponse:
    """Retorna el detalle de un caso y su último movimiento en historial."""
    caso = _get_caso_or_404(db, caso_id)
    ultimo = db.scalars(
        select(CasoHistorial)
        .where(CasoHistorial.caso_id == caso_id)
        .order_by(CasoHistorial.timestamp.desc())
    ).first()

    ultimo_item = (
        CasoHistorialItem(
            id=ultimo.id,
            estado_origen=_enum_str(ultimo.estado_origen) if ultimo.estado_origen else None,
            estado_destino=_enum_str(ultimo.estado_destino),
            usuario_id=ultimo.usuario_id,
            timestamp=ultimo.timestamp,
            detalle=ultimo.detalle,
        )
        if ultimo
        else None
    )
    return CasoDetalleResponse(
        id=caso.id,
        codigo_seudonimo=caso.codigo_seudonimo,
        estado=_enum_str(caso.estado),
        especialista_id=caso.especialista_id,
        created_at=caso.created_at,
        updated_at=caso.updated_at,
        ultimo_historial=ultimo_item,
    )


def cambiar_estado(
    db: Session, caso_id: UUID, payload: CasoEstadoPatch, usuario: Usuario
) -> CasoEstadoResponse:
    """Valida y ejecuta una transición en la máquina de estados del caso."""
    caso = _get_caso_or_404(db, caso_id)
    origen = _enum_str(caso.estado)
    destino = payload.estado_destino

    permitidos = TRANSICIONES_VALIDAS.get(origen, set())
    if destino not in permitidos:
        raise InclulabError(
            "transicion_no_valida",
            f"No se puede transicionar de '{origen}' a '{destino}'",
            409,
        )

    now = _utcnow()
    caso.estado = EstadoCaso(destino)
    caso.updated_at = now
    db.add(caso)

    historial = CasoHistorial(
        caso_id=caso.id,
        estado_origen=EstadoCaso(origen),
        estado_destino=EstadoCaso(destino),
        usuario_id=usuario.id,
        timestamp=now,
        detalle={"motivo": payload.motivo} if payload.motivo else None,
    )
    db.add(historial)
    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="cambiar_estado",
        entidad="caso",
        entidad_id=caso.id,
        detalle={"origen": origen, "destino": destino, "motivo": payload.motivo},
    )
    db.commit()

    return CasoEstadoResponse(
        caso_id=caso.id,
        estado_origen=origen,
        estado_destino=destino,
        timestamp=now,
    )


def registrar_consentimiento(
    db: Session, caso_id: UUID, payload: ConsentimientoCreate, usuario: Usuario
) -> ConsentimientoCreateResponse:
    """Registra consentimiento informado para un caso (409 si ya existe)."""
    caso = _get_caso_or_404(db, caso_id)
    existente = db.scalars(
        select(Consentimiento).where(Consentimiento.caso_id == caso_id)
    ).first()
    if existente is not None:
        raise InclulabError(
            "consentimiento_ya_existe",
            "El caso ya tiene un consentimiento registrado",
            409,
        )

    now = _utcnow()
    tipo_doc = (
        TipoDocumentoConsentimiento(payload.tipo_documento)
        if payload.tipo_documento
        else None
    )
    consentimiento = Consentimiento(
        caso_id=caso.id,
        version=payload.version,
        alcance=payload.alcance,
        aceptado_por=AceptadoPor(payload.aceptado_por),
        aceptado_en=now,
        tipo_documento=tipo_doc,
    )
    db.add(consentimiento)

    if _enum_str(caso.estado) == EstadoCaso.REGISTRADO.value:
        caso.estado = EstadoCaso.CON_CONSENTIMIENTO
        caso.updated_at = now
        db.add(caso)
        db.add(
            CasoHistorial(
                caso_id=caso.id,
                estado_origen=EstadoCaso.REGISTRADO,
                estado_destino=EstadoCaso.CON_CONSENTIMIENTO,
                usuario_id=usuario.id,
                timestamp=now,
                detalle={"consentimiento_version": payload.version},
            )
        )

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="registrar_consentimiento",
        entidad="consentimiento",
        entidad_id=consentimiento.id,
        detalle={"caso_id": str(caso.id), "aceptado_por": payload.aceptado_por},
    )
    db.commit()
    db.refresh(consentimiento)

    return ConsentimientoCreateResponse(
        consentimiento_id=consentimiento.id,
        aceptado_en=consentimiento.aceptado_en,
    )


def revocar_consentimiento(
    db: Session, caso_id: UUID, usuario: Usuario
) -> ConsentimientoRevocarResponse:
    """Revoca el consentimiento del caso y bloquea su uso pasando a Revocado (RF-04)."""
    caso = _get_caso_or_404(db, caso_id)
    consentimiento = db.scalars(
        select(Consentimiento).where(Consentimiento.caso_id == caso_id)
    ).first()
    if consentimiento is None:
        raise InclulabError(
            "consentimiento_no_encontrado",
            "No existe consentimiento registrado para este caso",
            404,
        )

    now = _utcnow()
    origen = _enum_str(caso.estado)
    consentimiento.revocado_en = now
    caso.estado = EstadoCaso.REVOCADO
    caso.updated_at = now
    db.add(consentimiento)
    db.add(caso)
    db.add(
        CasoHistorial(
            caso_id=caso.id,
            estado_origen=EstadoCaso(origen),
            estado_destino=EstadoCaso.REVOCADO,
            usuario_id=usuario.id,
            timestamp=now,
            detalle={"accion": "revocacion_consentimiento"},
        )
    )
    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="revocar_consentimiento",
        entidad="caso",
        entidad_id=caso.id,
        detalle={"marcado_eliminacion": True, "caso_id": str(caso.id)},
    )
    db.commit()

    return ConsentimientoRevocarResponse(
        caso_id=caso.id,
        estado=EstadoCaso.REVOCADO.value,
        revocado_en=now,
    )


def reasignar_caso(
    db: Session, caso_id: UUID, payload: CasoReasignarRequest, usuario: Usuario
) -> CasoReasignarResponse:
    """Reasigna un caso a otro especialista dejando registro de auditoría (RF-05)."""
    caso = _get_caso_or_404(db, caso_id)
    nuevo_esp = db.get(Usuario, payload.nuevo_especialista_id)
    if nuevo_esp is None or not nuevo_esp.activo:
        raise InclulabError(
            "especialista_no_encontrado",
            "El especialista destino no existe o está inactivo",
            404,
        )

    now = _utcnow()
    anterior = caso.especialista_id
    caso.especialista_id = nuevo_esp.id
    caso.updated_at = now
    db.add(caso)
    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="reasignar_caso",
        entidad="caso",
        entidad_id=caso.id,
        detalle={
            "anterior_especialista_id": str(anterior) if anterior else None,
            "nuevo_especialista_id": str(nuevo_esp.id),
            "motivo": payload.motivo,
        },
    )
    db.commit()

    return CasoReasignarResponse(
        caso_id=caso.id,
        especialista_id=nuevo_esp.id,
        auditado_en=now,
    )


def listar_especialistas_activos(db: Session) -> list[EspecialistaDisponibleItem]:
    """Retorna especialistas activos para asignación/reasignación de casos (RF-05)."""
    especialistas = db.scalars(
        select(Usuario)
        .where(Usuario.rol == RolUsuario.ESPECIALISTA, Usuario.activo.is_(True))
        .order_by(Usuario.email.asc())
    ).all()
    return [EspecialistaDisponibleItem(id=u.id, email=u.email) for u in especialistas]


def purgar_casos_revocados(db: Session, dias_gracia: int = 0) -> int:
    """Limpia entrevistas, turnos y fichas de casos con consentimiento revocado (RF-04)."""
    casos_revocados = db.scalars(
        select(Caso).where(Caso.estado == EstadoCaso.REVOCADO)
    ).all()
    corte = _utcnow() - timedelta(days=dias_gracia) if dias_gracia > 0 else None
    purgados = 0

    for caso in casos_revocados:
        if corte is not None:
            cons = db.scalars(
                select(Consentimiento).where(Consentimiento.caso_id == caso.id)
            ).first()
            ref_ts = cons.revocado_en if cons and cons.revocado_en else caso.updated_at
            if ref_ts.tzinfo is None:
                ref_ts = ref_ts.replace(tzinfo=UTC)
            if ref_ts > corte:
                continue

        entrevistas = db.scalars(
            select(Entrevista).where(Entrevista.caso_id == caso.id)
        ).all()
        fichas = db.scalars(
            select(FichaFuncional).where(FichaFuncional.caso_id == caso.id)
        ).all()

        if not entrevistas and not fichas:
            continue

        for ent in entrevistas:
            turnos = db.scalars(
                select(EntrevistaTurno).where(EntrevistaTurno.entrevista_id == ent.id)
            ).all()
            for t in turnos:
                db.delete(t)
            db.flush()
            db.delete(ent)

        for ficha in fichas:
            factores = db.scalars(
                select(FactorEntorno).where(FactorEntorno.ficha_id == ficha.id)
            ).all()
            for factor in factores:
                db.delete(factor)
            intereses = db.scalars(
                select(InteresLaboral).where(InteresLaboral.ficha_id == ficha.id)
            ).all()
            for interes in intereses:
                db.delete(interes)
            db.flush()
            db.delete(ficha)

        db.flush()
        purgados += 1

    if purgados > 0:
        db.commit()

    return purgados
