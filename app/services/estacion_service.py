"""Servicio de estaciones Jetson, escenarios, parada de emergencia y mediciones (RF-19..RF-25, RF-43)."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlmodel import Session, select

from app.core.errors import InclulabError
from app.models.caso import Caso
from app.models.enums import EstadoEjecucion, EstadoEstacion
from app.models.estacion import Escenario, EstacionEjecucion, EstacionJetson
from app.models.usuario import Usuario
from app.schemas.estacion import (
    EscenarioAsignarRequest,
    EscenarioAsignarResponse,
    EscenarioCreateRequest,
    EscenarioItem,
    EscenarioUpdateRequest,
    EstacionHeartbeatResponse,
    EstacionItem,
    EstacionRegistroRequest,
    EstacionRegistroResponse,
    MedicionesRequest,
    MedicionesResponse,
    ParadaResponse,
)
from app.services.auditoria_helper import registrar_auditoria


def _utcnow() -> datetime:
    return datetime.now(UTC)


def listar_escenarios(db: Session) -> list[EscenarioItem]:
    """Lista los escenarios activos disponibles para asignar a estaciones Jetson."""
    escenarios = db.scalars(
        select(Escenario).where(Escenario.activo.is_(True)).order_by(Escenario.nombre)
    ).all()
    return [
        EscenarioItem(
            escenario_id=e.id,
            nombre=e.nombre,
            duracion_seg=e.duracion_seg,
            instrucciones=e.instrucciones,
            activo=e.activo,
        )
        for e in escenarios
    ]


def crear_escenario(
    db: Session,
    payload: EscenarioCreateRequest,
    usuario: Usuario,
) -> EscenarioItem:
    """Crea un escenario de estación física en el catálogo (RF-19)."""
    escenario = Escenario(
        nombre=payload.nombre,
        instrucciones=payload.instrucciones,
        duracion_seg=payload.duracion_seg,
        mediciones=payload.mediciones,
        reglas_seguridad=payload.reglas_seguridad,
        version=1,
        activo=payload.activo,
    )
    db.add(escenario)
    db.flush()

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="crear_escenario",
        entidad="escenario",
        entidad_id=escenario.id,
        detalle={"nombre": payload.nombre},
    )
    db.commit()
    db.refresh(escenario)
    return EscenarioItem(
        escenario_id=escenario.id,
        nombre=escenario.nombre,
        duracion_seg=escenario.duracion_seg,
        instrucciones=escenario.instrucciones,
        activo=escenario.activo,
    )


def actualizar_escenario(
    db: Session,
    escenario_id: UUID,
    payload: EscenarioUpdateRequest,
    usuario: Usuario,
) -> EscenarioItem:
    """Actualiza un escenario existente o su estado activo/inactivo (RF-19)."""
    escenario = db.get(Escenario, escenario_id)
    if escenario is None:
        raise InclulabError("escenario_no_encontrado", "Escenario no encontrado", 404)

    cambios: dict[str, object] = {}
    if payload.nombre is not None:
        escenario.nombre = payload.nombre
        cambios["nombre"] = payload.nombre
    if payload.instrucciones is not None:
        escenario.instrucciones = payload.instrucciones
        cambios["instrucciones"] = True
    if payload.duracion_seg is not None:
        escenario.duracion_seg = payload.duracion_seg
        cambios["duracion_seg"] = payload.duracion_seg
    if payload.mediciones is not None:
        escenario.mediciones = payload.mediciones
        cambios["mediciones"] = True
    if payload.reglas_seguridad is not None:
        escenario.reglas_seguridad = payload.reglas_seguridad
        cambios["reglas_seguridad"] = True
    if payload.activo is not None:
        escenario.activo = payload.activo
        cambios["activo"] = payload.activo

    escenario.version += 1
    db.add(escenario)

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="actualizar_escenario",
        entidad="escenario",
        entidad_id=escenario.id,
        detalle=cambios,
    )
    db.commit()
    db.refresh(escenario)
    return EscenarioItem(
        escenario_id=escenario.id,
        nombre=escenario.nombre,
        duracion_seg=escenario.duracion_seg,
        instrucciones=escenario.instrucciones,
        activo=escenario.activo,
    )


def _enum_str(val) -> str:
    return val.value if hasattr(val, "value") else str(val)


def registrar_estacion(
    db: Session, payload: EstacionRegistroRequest
) -> EstacionRegistroResponse:
    """Registra o actualiza una estación Jetson vía HTTPS (RF-20)."""
    now = _utcnow()
    existente = db.scalars(
        select(EstacionJetson).where(EstacionJetson.nombre == payload.nombre)
    ).first()
    if existente is not None:
        existente.ip = payload.ip
        existente.estado = EstadoEstacion.ONLINE
        existente.ultimo_heartbeat = now
        existente.version_agente = payload.version_agente
        db.add(existente)
        db.commit()
        db.refresh(existente)
        return EstacionRegistroResponse(
            estacion_id=existente.id,
            estado=EstadoEstacion.ONLINE.value,
            registrado_en=now,
        )

    estacion = EstacionJetson(
        nombre=payload.nombre,
        ip=payload.ip,
        estado=EstadoEstacion.ONLINE,
        ultimo_heartbeat=now,
        version_agente=payload.version_agente,
    )
    db.add(estacion)
    db.commit()
    db.refresh(estacion)

    return EstacionRegistroResponse(
        estacion_id=estacion.id,
        estado=EstadoEstacion.ONLINE.value,
        registrado_en=now,
    )


def registrar_heartbeat(db: Session, estacion_id: UUID) -> EstacionHeartbeatResponse:
    """Actualiza el último heartbeat de la estación (RF-43)."""
    estacion = db.get(EstacionJetson, estacion_id)
    if estacion is None:
        raise InclulabError("estacion_no_encontrada", "Estación no encontrada", 404)

    now = _utcnow()
    estacion.estado = EstadoEstacion.ONLINE
    estacion.ultimo_heartbeat = now
    db.add(estacion)
    db.commit()

    return EstacionHeartbeatResponse(
        estacion_id=estacion.id,
        estado=EstadoEstacion.ONLINE.value,
        ultimo_heartbeat=now,
    )


def listar_estaciones(db: Session) -> list[EstacionItem]:
    """Lista todas las estaciones registradas con su estado."""
    estaciones = db.scalars(select(EstacionJetson)).all()
    return [
        EstacionItem(
            id=e.id,
            nombre=e.nombre,
            ip=e.ip,
            estado=_enum_str(e.estado),
            ultimo_heartbeat=e.ultimo_heartbeat,
            version_agente=e.version_agente,
        )
        for e in estaciones
    ]


def asignar_escenario(
    db: Session,
    estacion_id: UUID,
    payload: EscenarioAsignarRequest,
    usuario: Usuario,
) -> EscenarioAsignarResponse:
    """Asigna un escenario a una estación e inicia su ejecución (<5s RF-20)."""
    estacion = db.get(EstacionJetson, estacion_id)
    if estacion is None:
        raise InclulabError("estacion_no_encontrada", "Estación no encontrada", 404)
    caso = db.get(Caso, payload.caso_id)
    if caso is None:
        raise InclulabError("caso_no_encontrado", "Caso no encontrado", 404)
    escenario = db.get(Escenario, payload.escenario_id)
    if escenario is None:
        raise InclulabError("escenario_no_encontrado", "Escenario no encontrado", 404)

    ejecucion = EstacionEjecucion(
        caso_id=payload.caso_id,
        escenario_id=payload.escenario_id,
        estacion_id=estacion_id,
        estado=EstadoEjecucion.INICIADA,
        consentimiento_video=payload.consentimiento_video,
    )
    db.add(ejecucion)
    db.flush()

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="asignar_escenario",
        entidad="estacion_ejecucion",
        entidad_id=ejecucion.id,
        detalle={
            "estacion_id": str(estacion_id),
            "escenario_id": str(payload.escenario_id),
            "caso_id": str(payload.caso_id),
        },
    )
    db.commit()

    return EscenarioAsignarResponse(
        ejecucion_id=ejecucion.id,
        estado=EstadoEjecucion.INICIADA.value,
    )


def parada_emergencia(
    db: Session,
    estacion_id: UUID,
    usuario: Usuario,
) -> ParadaResponse:
    """Detiene inmediatamente la ejecución activa en la estación (<1s RF-25)."""
    estacion = db.get(EstacionJetson, estacion_id)
    if estacion is None:
        raise InclulabError("estacion_no_encontrada", "Estación no encontrada", 404)

    now = _utcnow()
    ejecucion = db.scalars(
        select(EstacionEjecucion)
        .where(
            EstacionEjecucion.estacion_id == estacion_id,
            EstacionEjecucion.estado.in_(
                [EstadoEjecucion.INICIADA, EstadoEjecucion.EN_CURSO]
            ),
        )
        .order_by(EstacionEjecucion.iniciada_en.desc())
    ).first()

    ejecucion_id = None
    if ejecucion is not None:
        ejecucion.estado = EstadoEjecucion.DETENIDA
        ejecucion.terminada_en = now
        ejecucion_id = ejecucion.id
        db.add(ejecucion)

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="parada_emergencia",
        entidad="estacion_jetson",
        entidad_id=estacion_id,
        detalle={"ejecucion_id": str(ejecucion_id) if ejecucion_id else None},
    )
    db.commit()

    return ParadaResponse(
        ejecucion_id=ejecucion_id,
        estado=EstadoEjecucion.DETENIDA.value,
        timestamp=now,
    )


def guardar_mediciones(
    db: Session,
    estacion_id: UUID,
    payload: MedicionesRequest,
    usuario: Usuario,
) -> MedicionesResponse:
    """Guarda mediciones MediaPipe+OpenCV o registro manual (RF-21, RF-24, RNF-15)."""
    ejecucion = db.get(EstacionEjecucion, payload.ejecucion_id)
    if ejecucion is None or ejecucion.estacion_id != estacion_id:
        raise InclulabError("ejecucion_no_encontrada", "Ejecución no encontrada", 404)

    now = _utcnow()
    ejecucion.mediciones = payload.mediciones
    if payload.video_path and ejecucion.consentimiento_video:
        ejecucion.video_path = payload.video_path
    ejecucion.estado = EstadoEjecucion.COMPLETADA
    ejecucion.terminada_en = now
    db.add(ejecucion)

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="guardar_mediciones",
        entidad="estacion_ejecucion",
        entidad_id=ejecucion.id,
    )
    db.commit()

    return MedicionesResponse(guardado=True)
